const cdn = 'https://cdn.jsdelivr.net/pyodide/v0.29.3/full/';
const ids = ['claude', 'chatgpt', 'deepseek'];

async function start() {
  importScripts(cdn + 'pyodide.js');
  const [py, ...sources] = await Promise.all([
    loadPyodide({ indexURL: cdn, packages: ['numpy'] }),
    ...ids.map(async id => {
      const response = await fetch('solvers/' + id + '.py');
      if (!response.ok) throw new Error(id + ': ' + response.status);
      return response.text();
    })
  ]);

  // Isolate each model's globals. No image, filenames or answer key in scope.
  py.runPython(`
import numpy as np
from time import perf_counter

def compile_solver(source):
    scope = {}
    exec(source, scope)
    return scope['solve']

def race(solve, data, n):
    tiles = np.frombuffer(data.to_py(), dtype=np.uint8).reshape(n*n,96,96,3)
    start = perf_counter()
    order = solve(tiles, n)
    ms = (perf_counter() - start) * 1000
    if sorted(order) != list(range(n*n)):
        raise ValueError('Invalid permutation')
    return order, ms
`);
  const compile = py.globals.get('compile_solver');
  const race = py.globals.get('race');
  const solvers = sources.map(source => compile(source));
  compile.destroy();

  function run(i, pixels, n) {
    const result = race(solvers[i], pixels, n);
    try {
      const [order, ms] = result.toJs();
      return { type: 'result', id: ids[i], order, ms };
    } finally {
      result.destroy();
    }
  }

  const sample = new Uint8Array(4 * 96 * 96 * 3);
  for (let i = 0; i < sample.length; i++) sample[i] = (i * 7) % 255;
  for (let i = 0; i < ids.length; i++) run(i, sample, 2);

  let first = 0;
  self.onmessage = ({ data }) => {
    try {
      const { pixels, n } = data;
      if (!Number.isInteger(n) || n < 2 || n > 10 ||
          !(pixels instanceof Uint8Array) || pixels.length !== n*n*96*96*3) {
        throw new Error('Invalid tiles');
      }
      // Rotate the first solver across rounds to distribute warm-cache effects.
      for (let i = 0; i < ids.length; i++) {
        const index = (i + first) % ids.length;
        try {
          postMessage(run(index, pixels, n));
        } catch (error) {
          if (!error.message.includes('Repeated tile assembly state')) console.error(error);
          postMessage({ type: 'result', id: ids[index], order: null, ms: null });
        }
      }
      first = (first + 1) % ids.length;
    } catch (error) {
      console.error(error);
      postMessage({ type: 'error', message: 'No pude armar esa mezcla. Prueba con otra foto.' });
    }
  };
  postMessage({ type: 'ready' });
}

start().catch(error => {
  console.error(error);
  postMessage({ type: 'error', message: 'No cargaron las maquinitas. Revisa tu conexión y vuelve a intentar.' });
});
