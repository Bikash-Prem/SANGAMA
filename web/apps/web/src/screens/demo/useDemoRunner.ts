import { useCallback, useEffect, useRef, useState } from "react";
import { demoReset, demoStep } from "../../api/endpoints";
import { ApiError } from "../../api/errors";
import { newKey } from "../../api/useAction";
import { DEMO_STEPS, type DemoStep, type DemoStepResult } from "../../api/schemas";

export type StepStatus = "pending" | "running" | "done" | "failed";
export type StepState = { status: StepStatus; result?: DemoStepResult; error?: ApiError };
export type Seeded = { makers?: number; mandates?: number; buyer_login?: string };

const freshSteps = (): Record<DemoStep, StepState> =>
  Object.fromEntries(DEMO_STEPS.map((s) => [s, { status: "pending" }])) as Record<DemoStep, StepState>;
const freshKeys = (): Record<DemoStep, string> => Object.fromEntries(DEMO_STEPS.map((s) => [s, newKey()])) as Record<DemoStep, string>;

function asApiError(e: unknown): ApiError {
  return e instanceof ApiError ? e : new ApiError("other", 0, null, (e as Error)?.message ?? String(e));
}

/** Mutations retry only when the request may not have reached the server; the same key every time. */
async function withRetry<T>(fn: () => Promise<T>, attempts = 3): Promise<T> {
  for (let i = 0; ; i++) {
    try {
      return await fn();
    } catch (e) {
      const err = asApiError(e);
      if (err.retryableMutation && i + 1 < attempts) {
        await new Promise((r) => setTimeout(r, 300 * 2 ** i));
        continue;
      }
      throw err;
    }
  }
}

/**
 * Drives the scenario. Each step owns one Idempotency-Key, created at reset and reused on every
 * retry of that step, so a retried step can never run twice on the server. Run all stops at the
 * first failure, or after the current step when Stop is pressed.
 */
export function useDemoRunner(announce: (text: string) => void, label: (s: DemoStep) => string) {
  const [steps, setSteps] = useState(freshSteps);
  const [seeded, setSeeded] = useState<Seeded | null>(null);
  const [resetting, setResetting] = useState(false);
  const [resetError, setResetError] = useState<ApiError | null>(null);
  const [running, setRunning] = useState(false);
  const [stopping, setStopping] = useState(false);
  const keys = useRef(freshKeys());
  const resetKey = useRef(newKey());
  const stepsRef = useRef(steps);
  stepsRef.current = steps;
  const busy = useRef(false);
  const stopReq = useRef(false);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  const patch = (s: DemoStep, v: StepState) => {
    stepsRef.current = { ...stepsRef.current, [s]: v };
    if (alive.current) setSteps(stepsRef.current);
  };

  const doReset = useCallback(async (): Promise<boolean> => {
    setResetting(true);
    setResetError(null);
    announce("Resetting the demo world.");
    try {
      const r = await withRetry(() => demoReset(resetKey.current));
      resetKey.current = newKey();
      keys.current = freshKeys();
      stepsRef.current = freshSteps();
      if (!alive.current) return false;
      setSteps(stepsRef.current);
      setSeeded(r.seeded as Seeded);
      announce("Demo world reset. All 10 steps are pending.");
      return true;
    } catch (e) {
      if (alive.current) setResetError(asApiError(e));
      announce("Reset failed.");
      return false;
    } finally {
      if (alive.current) setResetting(false);
    }
  }, [announce]);

  const runOne = useCallback(
    async (s: DemoStep): Promise<boolean> => {
      const n = DEMO_STEPS.indexOf(s) + 1;
      patch(s, { status: "running" });
      announce(`Step ${n} of 10, ${label(s)}: running.`);
      try {
        const r = await withRetry(() => demoStep(s, keys.current[s]));
        patch(s, { status: "done", result: r });
        announce(`Step ${n} of 10, ${label(s)}: done.`);
        return true;
      } catch (e) {
        const err = asApiError(e);
        patch(s, { status: "failed", error: err });
        announce(`Step ${n} of 10, ${label(s)}: failed. ${err.message}`);
        return false;
      }
    },
    [announce, label],
  );

  const nextPending = () => DEMO_STEPS.find((s) => stepsRef.current[s].status !== "done");

  /** The page does not know what earlier visits left behind, so the first run resets first. */
  const ensureFresh = async () => (seeded ? true : doReset());

  const guard = async (fn: () => Promise<void>) => {
    if (busy.current) return;
    busy.current = true;
    setRunning(true);
    try {
      await fn();
    } finally {
      busy.current = false;
      stopReq.current = false;
      if (alive.current) {
        setRunning(false);
        setStopping(false);
      }
    }
  };

  const runStep = () =>
    guard(async () => {
      if (!(await ensureFresh())) return;
      const s = nextPending();
      if (s) await runOne(s);
    });

  const runAll = () =>
    guard(async () => {
      if (!(await ensureFresh())) return;
      for (let s = nextPending(); s; s = nextPending()) {
        if (stopReq.current) {
          announce("Stopped. Run step or Run all continues from here.");
          return;
        }
        if (!(await runOne(s))) return;
      }
      announce("All 10 steps are done.");
    });

  const retry = (s: DemoStep) => guard(async () => void (await runOne(s)));
  const reset = () => guard(async () => void (await doReset()));
  const stop = () => {
    if (!busy.current) return;
    stopReq.current = true;
    setStopping(true);
    announce("Stopping after the current step.");
  };

  return { steps, seeded, resetting, resetError, running, stopping, runStep, runAll, retry, reset, stop, nextPending: nextPending() };
}
