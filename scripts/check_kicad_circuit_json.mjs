// Optional native KiCad check using tscircuit/kicad-to-circuit-json.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const prefix = process.argv[2];
if (!prefix) throw new Error("Pass the directory containing the optional npm installation.");
const require = createRequire(resolve(prefix, "package.json"));
const { KicadToCircuitJsonConverter } = await import(
  pathToFileURL(require.resolve("kicad-to-circuit-json"))
);

// Coordinates emitted for a shared endpoint can differ by floating-point roundoff.
const pointKey = ({ x, y }) => [x, y].map(value => Math.round(value * 1e6)).join(",");

function traceNativeRC(filename, source) {
  const converter = new KicadToCircuitJsonConverter();
  converter.addFile(filename, source);
  converter.runUntilFinished();
  assert.deepEqual(converter.getWarnings(), []);
  const items = converter.getOutput();
  const byType = type => items.filter(item => item.type === type);
  const adjacent = new Map();
  for (const trace of byType("schematic_trace")) {
    for (const { from, to } of trace.edges) {
      const a = pointKey(from), b = pointKey(to);
      if (!adjacent.has(a)) adjacent.set(a, new Set());
      if (!adjacent.has(b)) adjacent.set(b, new Set());
      adjacent.get(a).add(b);
      adjacent.get(b).add(a);
    }
  }

  const netNames = new Set(byType("source_net").map(net => net.name));
  const labels = byType("schematic_text").filter(text => netNames.has(text.text));
  const nodeByPoint = new Map();
  for (const label of labels) {
    const start = pointKey(label.position);
    const pending = [start];
    while (pending.length) {
      const point = pending.pop();
      if (nodeByPoint.has(point)) {
        assert.equal(nodeByPoint.get(point), label.text, "Conflicting net names");
        continue;
      }
      nodeByPoint.set(point, label.text);
      pending.push(...(adjacent.get(point) ?? []));
    }
  }

  const sourcePorts = new Map(byType("source_port").map(port => [port.source_port_id, port]));
  const parts = new Map(byType("source_component").map(part => [part.source_component_id, part]));
  return byType("schematic_port").map(port => {
    const sourcePort = sourcePorts.get(port.source_port_id);
    const part = parts.get(sourcePort.source_component_id);
    return [part.ftype, part.manufacturer_part_number, sourcePort.pin_number,
      nodeByPoint.get(pointKey(port.center)) ?? null];
  }).sort();
}

const low = "simple_resistor", cap = "simple_capacitor";
const fixtures = {
  rc: [[low, "10k", 1, "IN"], [low, "10k", 2, "OUT"],
    [cap, "100n", 1, "OUT"], [cap, "100n", 2, "GND"]],
  high_pass: [[low, "10k", 1, "OUT"], [low, "10k", 2, "GND"],
    [cap, "100n", 1, "IN"], [cap, "100n", 2, "OUT"]],
};
for (const [name, expected] of Object.entries(fixtures)) {
  const filename = name + ".kicad_sch";
  const source = readFileSync(new URL("../fixtures/kicad/" + filename, import.meta.url), "utf8");
  assert.deepEqual(traceNativeRC(filename, source), expected.sort());
  console.log(name + ": all four pins match the KiCad XML reference");
  if (name === "high_pass") {
    const opened = source.replace("(xy 144.78 97.79) (xy 144.78 104.14)",
      "(xy 144.78 99.06) (xy 144.78 104.14)");
    assert.notEqual(opened, source);
    const expectedOpen = expected.map(([kind, value, pin, node]) =>
      [kind, value, pin, node === "GND" ? null : node]);
    assert.deepEqual(traceNativeRC(filename, opened), expectedOpen.sort());
    console.log("high_pass open pin: R1.2 remains disconnected");
  }
}
