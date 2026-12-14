import { describe, expect, it } from "vitest";
import { costPrice, workDays } from "./price";

describe("costPrice", () => {
  it("adds materials to the day's pay shared over the pieces made that day", () => {
    expect(costPrice(40, 5, 500)).toBe(140);
    expect(costPrice(0, 3, 500)).toBe(167); // rounds up: never below cost
  });
  it("refuses impossible inputs instead of guessing", () => {
    expect(costPrice(40, 0, 500)).toBeNull();
    expect(costPrice(Number.NaN, 5, 500)).toBeNull();
    expect(costPrice(-1, 5, 500)).toBeNull();
  });
});

describe("workDays", () => {
  it("rounds up partial days", () => {
    expect(workDays(50, 6)).toBe(9);
    expect(workDays(0, 6)).toBeNull();
  });
});
