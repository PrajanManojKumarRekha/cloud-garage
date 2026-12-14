// Some Node versions ship a built-in localStorage/sessionStorage that shadows the test DOM's
// and has no working getItem. Install a simple in-memory one so specs behave the same everywhere.
function createMemoryStorage(): Storage {
  const store = new Map<string, string>();
  return {
    get length() {
      return store.size;
    },
    clear: () => store.clear(),
    getItem: (key: string) => store.get(key) ?? null,
    key: (index: number) => [...store.keys()][index] ?? null,
    removeItem: (key: string) => {
      store.delete(key);
    },
    setItem: (key: string, value: string) => {
      store.set(key, String(value));
    },
  };
}

for (const name of ['localStorage', 'sessionStorage'] as const) {
  let working = false;
  try {
    working = typeof (globalThis as any)[name]?.getItem === 'function';
  } catch {
    working = false;
  }
  if (!working) {
    const storage = createMemoryStorage();
    for (const target of [globalThis, (globalThis as any).window].filter(Boolean)) {
      Object.defineProperty(target, name, { value: storage, configurable: true, writable: true });
    }
  }
}
