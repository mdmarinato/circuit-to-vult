'use strict';

const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const reference = path.join(root, 'web/references');
const reportPath = path.join(reference, 'falstad-oscillator.json');
const rate = 48_000;
const phaseSteps = 256;
const mean = values => values.reduce((total, value) => total + value, 0) / values.length;
const rounded = value => Number(value.toFixed(6));

function summarize(trace, settleAfter) {
  const edges = [];
  for (let i = 1; i < trace.length; i++) {
    if (trace[i][0] >= settleAfter && trace[i - 1][1] < 2.5 && trace[i][1] >= 2.5) {
      edges.push(trace[i][0]);
    }
  }
  const periods = edges.slice(1).map((end, i) => end - edges[i]);
  assert(periods.length >= 8, 'Need at least eight steady-state cycles');
  const samples = Array.from({ length: phaseSteps }, (_, i) => {
    const voltages = periods.map((period, cycle) => {
      const target = edges[cycle] + i / phaseSteps * period;
      let low = 0, high = trace.length - 1;
      while (low < high) {
        const middle = Math.ceil((high + low) / 2);
        if (trace[middle][0] <= target) low = middle;
        else high = middle - 1;
      }
      // Use the actual simulated samples, including the step at each transition.
      return trace[low].slice(1);
    });
    return [0, 1].map(channel => rounded(mean(voltages.map(sample => sample[channel]))));
  });
  const steady = trace.filter(row => row[0] >= edges[0] && row[0] < edges.at(-1));
  return {
    cycles: periods.length,
    hertz: rounded(1 / mean(periods)),
    ranges: [1, 2].map(channel => {
      const values = steady.map(row => row[channel]);
      return [rounded(Math.min(...values)), rounded(Math.max(...values))];
    }),
    samples,
  };
}

async function captureFalstad() {
  const { chromium } = require('playwright');
  const code = fs.readFileSync(path.join(root, 'fixtures/falstad/relaxation-oscillator.ctz'), 'utf8').trim();
  const url = 'https://www.falstad.com/circuit/circuitjs.html?ctz=' + encodeURIComponent(code);
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || '/usr/bin/chromium',
  });
  try {
    const page = await browser.newPage();
    await page.addInitScript(() => {
      window.oncircuitjsloaded = api => {
        const trace = window.oscillatorTrace = [];
        let ports;
        api.ontimestep = () => {
          if (!ports) {
            const outputs = api.getElements().filter(item => item.getType() === 'AudioOutputElm');
            if (outputs.length !== 2) return;
            ports = outputs;
          }
          const time = api.getTime();
          if (time <= (trace.at(-1)?.[0] ?? -1)) return;
          trace.push([time, ...ports.map(port => port.getVoltage(0))]);
          if (time >= 0.65) api.setSimRunning(false);
        };
      };
    });
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30_000 });
    await page.waitForFunction(() => window.CircuitJS1?.getElements()
      .filter(item => item.getType() === 'AudioOutputElm').length === 2);
    await page.evaluate(() => window.CircuitJS1.setSimRunning(true));
    await page.waitForFunction(() => window.oscillatorTrace?.at(-1)?.[0] >= 0.65, null, { timeout: 150_000 });
    const capture = await page.evaluate(() => ({
      trace: window.oscillatorTrace,
      timeStep: window.CircuitJS1.getMaxTimeStep(),
      build: [...document.scripts].find(script => script.type === 'module').src,
    }));
    return {
      source: url,
      build: capture.build,
      timeStep: capture.timeStep,
      ...summarize(capture.trace, 0.4),
    };
  } finally {
    await browser.close();
  }
}

function measureVult() {
  const model = path.join(reference, 'falstad_oscillator.vult');
  const compiled = execFileSync(path.join(root, 'node_modules/.bin/vultc'),
                                ['-jscode', '-samplerate', String(rate), model], { encoding: 'utf8' });
  const runtime = { exp: Math.exp, log: Math.log };
  vm.runInNewContext(compiled, runtime);
  const init = runtime.Falstad_oscillator_process_init;
  const process = runtime.Falstad_oscillator_process;
  const square = init(), buffered = init();
  const trace = Array.from({ length: rate }, (_, i) => [
    i / rate, process.call(runtime, square, 0), process.call(runtime, buffered, 1),
  ]);
  return { sampleRate: rate, ...summarize(trace, 0.4) };
}

async function main() {
  const capture = process.argv.includes('--capture');
  const recorded = capture ? null : JSON.parse(fs.readFileSync(reportPath, 'utf8'));
  const falstad = capture ? await captureFalstad() : recorded.falstad;
  const vult = measureVult();
  const rmse = [0, 1].map(channel => rounded(Math.sqrt(mean(vult.samples.map((sample, i) =>
    (sample[channel] - falstad.samples[i][channel]) ** 2)))));
  const frequencyErrorPercent = rounded(100 * Math.abs(vult.hertz / falstad.hertz - 1));
  assert(frequencyErrorPercent < 1, 'Frequency differs by 1% or more');
  assert(rmse[0] < 0.35 && rmse[1] < 0.1, 'Phase-aligned outputs exceed the voltage error tolerance');
  const report = { falstad, vult, frequencyErrorPercent, rmse };
  if (capture) fs.writeFileSync(reportPath, JSON.stringify(report) + '\n');
  else assert.deepEqual(report, recorded, 'The reference report needs updating');
  console.log(`CircuitJS ${falstad.hertz} Hz · Vult ${vult.hertz} Hz · phase-aligned RMSE ${rmse.join(' / ')} V`);
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
