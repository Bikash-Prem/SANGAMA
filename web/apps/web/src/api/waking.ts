/** True while some request has been waiting long enough that the free server is probably waking up. */
const SLOW_MS = 4000;
let slow = 0;
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

export const waking = {
  get: () => slow > 0,
  subscribe(l: () => void) {
    listeners.add(l);
    return () => {
      listeners.delete(l);
    };
  },
  /** Call when a request starts; call the returned function when it ends. */
  track() {
    let counted = false;
    const timer = setTimeout(() => {
      counted = true;
      slow += 1;
      emit();
    }, SLOW_MS);
    return () => {
      clearTimeout(timer);
      if (counted) {
        counted = false;
        slow -= 1;
        emit();
      }
    };
  },
};
