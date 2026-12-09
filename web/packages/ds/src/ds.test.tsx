import { fireEvent, render, screen } from "@testing-library/react";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";
import { Button, CapacityBand, contrast, Field, NumberPad, OnTimeChance, rupees, Stepper, StatusPill } from "./index";

async function noViolations(container: HTMLElement) {
  // color-contrast needs real layout; it is checked numerically in the contrast test and in Playwright.
  const r = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([]);
}

describe("contrast of the brand palette (WCAG AA)", () => {
  it.each([
    ["navy on cream", "#2B2A7E", "#FFF4EF", 4.5],
    ["rust on cream", "#A13E26", "#FFF4EF", 4.5],
    ["cream on rust", "#FFF4EF", "#A13E26", 4.5],
    ["navy on mint", "#2B2A7E", "#47FFAA", 4.5],
    ["navy on orange (large text only)", "#2B2A7E", "#F4702A", 3.0],
    ["cream on navy", "#FFF4EF", "#2B2A7E", 4.5],
  ])("%s", (_n, fg, bg, min) => {
    expect(contrast(fg, bg)).toBeGreaterThanOrEqual(min);
  });
  it("navy on orange is below AA for small text, so small labels never sit on orange", () => {
    expect(contrast("#2B2A7E", "#F4702A")).toBeLessThan(4.5);
  });
  it("mint and orange are too light for text on cream (so they are fills only)", () => {
    expect(contrast("#47FFAA", "#FFF4EF")).toBeLessThan(3);
    expect(contrast("#F4702A", "#FFF4EF")).toBeLessThan(3);
  });
});

describe("components", () => {
  it("CapacityBand states the numbers in text, not only colour", async () => {
    const { container } = render(
      <CapacityBand
        total={300}
        summary="Firm 240 of 300. 60 still being sourced."
        segments={[1, 2, 3, 4].map((i) => ({ label: `M${i}`, qty: 60 }))}
      />,
    );
    expect(screen.getByRole("img", { name: "Firm 240 of 300. 60 still being sourced." })).toBeInTheDocument();
    expect(screen.getByText("Firm 240 of 300. 60 still being sourced.")).toBeInTheDocument();
    await noViolations(container);
  });

  it("Button is busy-safe and accessible", async () => {
    const onClick = vi.fn();
    const { container } = render(
      <Button busy onClick={onClick}>
        Send request
      </Button>,
    );
    const b = screen.getByRole("button");
    expect(b).toBeDisabled();
    expect(b).toHaveAttribute("aria-busy", "true");
    await noViolations(container);
  });

  it("Field ties errors to the input", async () => {
    const { container } = render(<Field label="Deliver by" error="Pick a later date" />);
    const input = screen.getByLabelText("Deliver by");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input.getAttribute("aria-describedby")).toContain("err");
    await noViolations(container);
  });

  it("NumberPad builds and confirms a number", () => {
    const onConfirm = vi.fn();
    render(<NumberPad label="How many" confirmLabel="OK" clearLabel="Clear" lang="en" onConfirm={onConfirm} />);
    ["6", "0"].forEach((d) => fireEvent.click(screen.getByRole("button", { name: d })));
    fireEvent.click(screen.getByRole("button", { name: "OK" }));
    expect(onConfirm).toHaveBeenCalledWith(60);
  });

  it("Stepper marks the current step", async () => {
    const { container } = render(<Stepper label="Steps" current={1} steps={["Design", "Quantity", "Review"]} />);
    expect(screen.getByText("Quantity").closest("li")).toHaveAttribute("aria-current", "step");
    await noViolations(container);
  });

  it("OnTimeChance shows words and the ASSUMED note", () => {
    render(<OnTimeChance p={0.82} words={(p) => `About ${p} in 100`} assumed="ASSUMED model" />);
    expect(screen.getByText("About 82 in 100")).toBeInTheDocument();
    expect(screen.getByText("ASSUMED model")).toBeInTheDocument();
  });

  it("StatusPill renders its words", () => {
    render(<StatusPill state="SOURCING">sourcing makers</StatusPill>);
    expect(screen.getByText("sourcing makers")).toBeInTheDocument();
  });

  it("formats paise as rupees with Indian grouping", () => {
    expect(rupees(6_630_000)).toBe("₹66,300");
    expect(rupees(12_345_678_00)).toBe("₹1,23,45,678");
  });
});
