/** A newer version of the app has downloaded and waits until the person accepts it. */
let waiting: (() => void) | null = null;
const listeners = new Set<() => void>();
function set(next: (() => void) | null) {
  waiting = next;
  listeners.forEach((l) => l());
}

export const appUpdate = {
  get: () => waiting !== null,
  subscribe(l: () => void) {
    listeners.add(l);
    return () => {
      listeners.delete(l);
    };
  },
  offer: (apply: () => void) => set(apply),
  apply: () => waiting?.(),
  later: () => set(null),
};
