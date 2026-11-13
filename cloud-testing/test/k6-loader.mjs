const stub = new URL('./k6-metrics-stub.js', import.meta.url).href;

export async function resolve(specifier, context, nextResolve) {
  if (specifier === 'k6/metrics') {
    return { url: stub, shortCircuit: true };
  }
  return nextResolve(specifier, context);
}
