import { describe, expect, it, vi } from "vitest";
import { appUpdate } from "./appUpdate";

describe("appUpdate", () => {
  it("offers a waiting version and applies it only when asked", () => {
    const apply = vi.fn();
    const heard = vi.fn();
    const stop = appUpdate.subscribe(heard);
    appUpdate.offer(apply);
    expect(appUpdate.get()).toBe(true);
    expect(apply).not.toHaveBeenCalled();
    appUpdate.apply();
    expect(apply).toHaveBeenCalledOnce();
    appUpdate.later();
    expect(appUpdate.get()).toBe(false);
    expect(heard).toHaveBeenCalledTimes(2);
    stop();
  });
});
