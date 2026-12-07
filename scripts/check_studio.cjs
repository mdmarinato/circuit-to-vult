const assert = require("node:assert/strict");
const fs = require("node:fs");
const { chromium } = require("playwright");

const { url, spice } = JSON.parse(fs.readFileSync(0, "utf8"));
const rate = 48000;
const fixture = fs.readFileSync("examples/vector_rc.pdf");

function replacePdfToken(pdf, before, after) {
  const original = pdf.toString("latin1");
  assert.equal(original.split(before).length, 2);
  assert.equal(before.length, after.length);
  return Buffer.from(original.replace(before, after), "latin1");
}

function response(impulse, frequency) {
  let real = 0;
  let imaginary = 0;
  for (const [index, sample] of impulse.entries()) {
    const angle = 2 * Math.PI * frequency * index / rate;
    real += sample * Math.cos(angle);
    imaginary -= sample * Math.sin(angle);
  }
  return [20 * Math.log10(Math.hypot(real, imaginary)),
    180 * Math.atan2(imaginary, real) / Math.PI];
}

async function studioResponse(page, netlist, kernel) {
  return page.evaluate(({ netlist, kernel, rate }) => {
    fs = rate;
    parse(netlist);
    build();
    const graph = C.map(c => [c.n, nodes[c.a], nodes[c.b], c.v]);
    const impulse = Array.from({ length: 4096 }, (_, index) => step(Number(index === 0)));
    if (!kernel) return { graph, impulse };
    const compiled = {};
    new Function(kernel).call(compiled);
    const state = compiled.Circuit_filter_sample_init();
    const vult = impulse.map((_, index) => compiled.Circuit_filter_sample(state, Number(index === 0), 1));
    return { graph, impulse, vult };
  }, { netlist, kernel, rate });
}

async function main() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(url + "/studio");
    let maxError = 0;
    const cases = [
      [fixture, 10000, 100e-9, "10k", "100n"],
      [replacePdfToken(fixture, "<31306b>", "<32306b>"), 20000, 100e-9, "20k", "100n"],
      [replacePdfToken(fixture, "<3130306e>", "<3230306e>"), 10000, 200e-9, "10k", "200n"],
    ];
    for (const [pdf, r, c, rText, cText] of cases) {
      const uploaded = page.waitForResponse(res => res.url() === url + "/circuit-graph");
      await page.locator("#file").setInputFiles({ name: "rc.pdf", mimeType: "application/pdf", buffer: pdf });
      const result = await uploaded;
      assert.equal(result.status(), 200);
      const { netlist: fromPdf, graph: drawingGraph } = await result.json();
      await page.waitForFunction(text => document.querySelector("#net").value === text, fromPdf);
      const compiled = await page.request.post(url + "/analyze", { data: pdf });
      assert.equal(compiled.status(), 200);
      const { kernel, graph: compilerGraph } = await compiled.json();
      assert.deepEqual(drawingGraph, compilerGraph);
      const pdfModel = await studioResponse(page, fromPdf, kernel);
      const textModel = await studioResponse(page, `R1 in out ${rText}\nC1 out 0 ${cText}`);
      assert.deepEqual(pdfModel.graph, textModel.graph);
      const textUpload = page.waitForResponse(res => res.url() === url + "/circuit-graph");
      await page.locator("#file").setInputFiles({
        name: "rc.cir", mimeType: "text/plain",
        buffer: Buffer.from(`R1 in out ${rText}\nC1 out 0 ${cText}`),
      });
      const textGraphResponse = await textUpload;
      assert.equal(textGraphResponse.status(), 200);
      await page.waitForFunction(() => document.querySelector("#graph-sources").textContent.includes("Netlist line 2"));
      const { graph: textGraph } = await textGraphResponse.json();
      const topology = graph => graph.components.map(({ id, kind, pins, value }) =>
        [id, kind, pins.map(pin => pin.node), value]);
      assert.deepEqual(topology(drawingGraph), topology(textGraph));
      assert.ok(drawingGraph.components.every(part => part.origin.page === 1
        && part.pins.every(pin => pin.point.length === 2)));
      assert.deepEqual(textGraph.components.map(part => part.origin.line), [1, 2]);
      assert.deepEqual(pdfModel.impulse, textModel.impulse);
      const error = Math.max(...pdfModel.impulse.map((sample, index) => Math.abs(sample - pdfModel.vult[index])));
      assert.ok(error < 1e-8, String(error));
      maxError = Math.max(maxError, error);
      const cutoff = rate / Math.PI * Math.atan(1 / (2 * rate * r * c));
      const [gain] = response(pdfModel.impulse, cutoff);
      assert.ok(Math.abs(gain + 3.0103) < 0.001, String(gain));
      console.log(`RC ${rText}/${cText}: ${cutoff.toFixed(4)} Hz at ${gain.toFixed(4)} dB`);
    }
    console.log(`Maximum Studio–Vult impulse error: ${maxError.toExponential(3)}`);

    await page.locator("#file").setInputFiles("examples/monotron_DELAY_sch.pdf");
    await page.locator("#audit-panel").waitFor();
    assert.equal(await page.locator("#audit-terminals li").count(), 6);
    await page.locator("#audit-simulate").click();
    const netlist = await page.locator("#net").inputValue();
    assert.match(netlist, /R71 in series 4.7k\nC21 series out 3300p\nR73 in out 5.6k/);
    let maxGain = 0, maxPhase = 0;
    const measured = {};
    for (const [capacitance, reference] of Object.entries(spice)) {
      const { impulse } = await studioResponse(page, netlist.replace("3300p", capacitance));
      measured[capacitance] = reference.map(([frequency, gain, phase]) => {
        const actual = response(impulse, frequency);
        maxGain = Math.max(maxGain, Math.abs(actual[0] - gain));
        maxPhase = Math.max(maxPhase, Math.abs(actual[1] - phase));
        return actual;
      });
    }
    assert.ok(maxGain < 0.1 && maxPhase < 1, `${maxGain} dB, ${maxPhase}°`);
    assert.ok(measured["3300p"].some(([gain, phase], i) =>
      Math.abs(gain - measured["6600p"][i][0]) > 0.1 && Math.abs(phase - measured["6600p"][i][1]) > 1));
    console.log(`Korg branch: maximum ngspice error ${maxGain.toExponential(3)} dB, ${maxPhase.toExponential(3)}°`);
    await page.locator("#audit-open").check();
    await page.waitForFunction(() => [...document.querySelectorAll("#audit-terminals li")]
      .filter(row => row.textContent.endsWith("· open")).length === 2);
    assert.ok(await page.locator("#audit-simulate").isHidden());
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
