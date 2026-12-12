import { afterEach, describe, expect, it, vi } from "vitest";
import { waking } from "./waking";

describe("waking notice", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("appears only while a request is slow", () => {
    vi.useFakeTimers();
    const fast = waking.track();
    fast();
    const done = waking.track();
    vi.advanceTimersByTime(3000);
    expect(waking.get()).toBe(false);
    vi.advanceTimersByTime(2000);
    expect(waking.get()).toBe(true);
    done();
    expect(waking.get()).toBe(false);
  });
});
