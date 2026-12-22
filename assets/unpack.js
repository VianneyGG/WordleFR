// Reads the tables of data.js: base 85, deflate, then the columns of wordlefr/table.py.
const DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~";

function fromBase85(text) {
  const padding = (5 - text.length % 5) % 5, value = new Map([...DIGITS].map((c, i) => [c, i]));
  const bytes = new Uint8Array((text.length + padding) / 5 * 4), view = new DataView(bytes.buffer);
  text += "~".repeat(padding);
  for (let i = 0; i < text.length; i += 5) {
    let n = 0;
    for (let k = i; k < i + 5; k++) n = n * 85 + value.get(text[k]);
    view.setUint32(i / 5 * 4, n);
  }
  return bytes.subarray(0, bytes.length - padding);
}

async function unpack(text) {
  const stream = new Blob([fromBase85(text)]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
  const bytes = new Uint8Array(await new Response(stream).arrayBuffer()), start = bytes.indexOf(10) + 1;
  const { rows, columns } = JSON.parse(new TextDecoder().decode(bytes.subarray(0, start))), table = {};
  let at = start;
  for (const [name, { letters, width, steps, scale }] of columns) {
    let sum = 0;
    table[name] = Array.from({ length: rows }, (_, i) => {
      if (letters) return Array.from({ length: letters }, (_, k) => String.fromCharCode(bytes[at + k * rows + i])).join("").trimEnd();
      let v = 0;
      for (let k = width - 1; k >= 0; k--) v = v * 256 + bytes[at + k * rows + i];
      v = v % 2 ? -(v + 1) / 2 : v / 2;
      return (sum = steps ? sum + v : v) / scale;
    });
    at += rows * (letters || width);
  }
  return table;
}

if (typeof module !== "undefined") module.exports = { unpack };
