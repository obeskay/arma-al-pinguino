// npm install --no-save --ignore-scripts pyodide@0.29.3
// node tests/worker.mjs
import { loadPyodide } from 'pyodide';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { runInNewContext } from 'node:vm';

const root = new URL('../', import.meta.url);
const received = [];
const timeout = setTimeout(() => process.exit(1), 60_000);
const { promise, resolve, reject } = Promise.withResolvers();
const self = {};
runInNewContext(await readFile(new URL('worker.js', root), 'utf8'), {
  self, Uint8Array, console,
  importScripts: url => assert.equal(url, 'https://cdn.jsdelivr.net/pyodide/v0.29.3/full/pyodide.js'),
  loadPyodide: ({packages}) => loadPyodide({packages}),
  fetch: async url => new Response(await readFile(new URL(url, root))),
  postMessage(result) {
    if (result.type === 'ready') resolve();
    else if (result.type === 'error' && !self.onmessage) reject(new Error(result.message));
    else received.push(structuredClone(result));
  }
});
await promise;

function test(n, pixels, expected, label) {
  const keys = new Set(['claude', 'chatgpt', 'deepseek']);
  const sorted = Array.from({length:n*n}, (_,i) => i);
  received.length = 0;
  self.onmessage({data:{pixels,n}});
  assert.equal(received.length, 3);
  for (const {id, order, ms, type} of received) {
    assert.equal(type, 'result');
    assert(keys.delete(id));
    assert(ms >= 0 && Number.isFinite(ms));
    assert.deepEqual(order.toSorted((a,b) => a-b), sorted);
    const count = order.filter((p,i) => expected[i] === p).length;
    console.log(label, id, count + '/' + expected.length, ms.toFixed(2) + ' ms');
    if (label === 'gradient') assert.deepEqual(order, expected);
  }
}

const gradient = new Uint8Array(4*96*96*3);
const permutation = [2,0,3,1];
for (const [k,id] of permutation.entries()) {
  for(let i=0; i<96*96; i++) {
    const j=(k*96*96+i)*3;
    gradient[j] = id%2*96 + i%96;
    gradient[j+1] = (id>>1)*96 + Math.floor(i/96);
  }
}
test(2, gradient, [1,3,0,2], 'gradient');
for (const file of process.argv.slice(2)) {
  const {n, raw, expected} = JSON.parse(await readFile(file, 'utf8'));
  test(n, new Uint8Array(Buffer.from(raw, 'base64')), expected, file);
}
received.length = 0;
self.onmessage({data:{pixels:new Uint8Array(2*2*96*96*3), n:2}});
assert.equal(received.length, 3);
assert.deepEqual(received.find(result => result.id === 'chatgpt'), {
  type: 'result', id: 'chatgpt', order: null, ms: null
});
for (const result of received.filter(result => result.id !== 'chatgpt')) {
  assert.equal(result.type, 'result');
  assert.equal(result.order.length, 4);
  assert.ok(Number.isFinite(result.ms));
}
console.log('Repeated state handled without blocking rivals');
test(2, gradient, [1,3,0,2], 'gradient');
clearTimeout(timeout);
