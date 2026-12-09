// Render four seconds from the Vult compiler output supplied by the server.
const fs = require('node:fs');

const model = { abs: Math.abs, real: Number };
new Function(fs.readFileSync(0, 'utf8')).call(model);
const state = model.Bmc011_wave_animator_process_init();
const rate = 48000;
const samples = rate * 4;
const wav = Buffer.alloc(44 + samples * 2);
wav.write('RIFF');
wav.writeUInt32LE(wav.length - 8, 4);
wav.write('WAVEfmt ', 8);
wav.writeUInt32LE(16, 16);
wav.writeUInt16LE(1, 20);
wav.writeUInt16LE(1, 22);
wav.writeUInt32LE(rate, 24);
wav.writeUInt32LE(rate * 2, 28);
wav.writeUInt16LE(2, 32);
wav.writeUInt16LE(16, 34);
wav.write('data', 36);
wav.writeUInt32LE(samples * 2, 40);
for (let i = 0; i < samples; i++) {
  const input = 3 * Math.sin(2 * Math.PI * 110 * i / rate);
  const output = model.Bmc011_wave_animator_process(state, input);
  wav.writeInt16LE(Math.round(output * 32767 / 11), 44 + 2 * i);
}
process.stdout.write(wav);
