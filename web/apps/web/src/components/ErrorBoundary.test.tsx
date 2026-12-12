import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ErrorBoundary } from "./ErrorBoundary";

function Broken({ message }: { message: string }): never {
  throw new Error(message);
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("ErrorBoundary", () => {
  it("explains a failed page download in plain words", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    render(
      <ErrorBoundary>
        <Broken message="Failed to fetch dynamically imported module: https://x/assets/signin.js" />
      </ErrorBoundary>,
    );
    expect(screen.getByRole("alert").textContent).toContain("could not be downloaded");
    expect(screen.getByRole("alert").textContent).not.toContain("assets/signin.js");
  });

  it("clears the error when the person moves to another page", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const { rerender } = render(
      <ErrorBoundary resetKey="/a">
        <Broken message="boom" />
      </ErrorBoundary>,
    );
    expect(screen.getByRole("alert")).toBeTruthy();
    rerender(
      <ErrorBoundary resetKey="/b">
        <p>next page</p>
      </ErrorBoundary>,
    );
    expect(screen.getByText("next page")).toBeTruthy();
  });
});
