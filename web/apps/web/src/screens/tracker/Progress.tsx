import { useTranslation } from "react-i18next";
import type { BuyerOrder } from "../../api/schemas";
import type { TrackStep } from "../../components/Stepper";
import { num } from "../../lib/format";

/** Backend state -> four tracker steps (design/screens.md, order-state mapping). */
export function useSteps(order: BuyerOrder): TrackStep[] {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const qty = num(order.qty, lang);
  const finished = order.progress?.finished ?? 0;
  const L = {
    m: t("tracker.steps.mandates"),
    p: t("tracker.steps.production"),
    q: t("tracker.steps.quality"),
    d: t("tracker.steps.dispatch"),
  };
  const mandatesCurrent = t("tracker.steps.mandatesCurrent", { firm: num(order.firm_qty, lang), qty });
  const prodCurrent = t("tracker.steps.productionCurrent", { done: num(finished, lang), qty });
  switch (order.state) {
    case "REQUESTED":
    case "SOURCING":
    case "QUOTED":
      return [
        { label: L.m, status: "current", sub: mandatesCurrent },
        { label: L.p, status: "upcoming" },
        { label: L.q, status: "upcoming" },
        { label: L.d, status: "upcoming" },
      ];
    case "APPROVED":
      return [
        { label: L.m, status: "done", sub: t("tracker.steps.mandatesDone") },
        { label: L.p, status: "current", sub: t("tracker.steps.productionNext") },
        { label: L.q, status: "upcoming" },
        { label: L.d, status: "upcoming" },
      ];
    case "IN_PRODUCTION":
      return [
        { label: L.m, status: "done", sub: t("tracker.steps.mandatesDone") },
        { label: L.p, status: "current", sub: prodCurrent },
        { label: L.q, status: "upcoming" },
        { label: L.d, status: "upcoming" },
      ];
    case "RE_PLANNING":
      return [
        { label: L.m, status: "done", sub: t("tracker.steps.mandatesDone") },
        { label: L.p, status: "blocked", sub: t("tracker.steps.replanning") },
        { label: L.q, status: "upcoming" },
        { label: L.d, status: "upcoming" },
      ];
    case "QUALITY_CHECK":
      return [
        { label: L.m, status: "done", sub: t("tracker.steps.mandatesDone") },
        { label: L.p, status: "done", sub: t("tracker.steps.productionDone", { qty }) },
        { label: L.q, status: "current", sub: t("tracker.steps.qualityCurrent") },
        { label: L.d, status: "upcoming" },
      ];
    case "SETTLED":
      return [
        { label: L.m, status: "done", sub: t("tracker.steps.mandatesDone") },
        { label: L.p, status: "done", sub: t("tracker.steps.productionDone", { qty }) },
        { label: L.q, status: "done", sub: t("tracker.steps.qualityDone") },
        { label: L.d, status: "done", sub: t("tracker.steps.dispatchDone") },
      ];
    case "LAPSED":
    default:
      return [
        { label: L.m, status: "error", sub: t("tracker.steps.mandatesLapsed") },
        { label: L.p, status: "upcoming" },
        { label: L.q, status: "upcoming" },
        { label: L.d, status: "upcoming" },
      ];
  }
}

const STARTED = new Set(["IN_PRODUCTION", "RE_PLANNING", "QUALITY_CHECK", "SETTLED"]);

/** Thin per-stage bars from order.progress.stages; numbers tabular in data navy. */
export function StageProgress({ order }: { order: BuyerOrder }) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const stages = order.progress?.stages ?? [];
  const started = STARTED.has(order.state);
  return (
    <div>
      {!started && <p className="mb-4 text-sm text-ink-muted">{t("tracker.production.notStarted")}</p>}
      <ul className="space-y-4">
        {stages.map((s) => {
          const pct = s.of > 0 ? Math.min(100, (s.done / s.of) * 100) : 0;
          const name = s.stage.charAt(0).toUpperCase() + s.stage.slice(1);
          return (
            <li key={s.stage}>
              <div className="flex items-baseline justify-between gap-4 text-sm">
                <span className="text-ink">{name}</span>
                <span className="tabular-nums text-ink-muted">
                  <span className="font-semibold text-data">{num(s.done, lang)}</span> / {num(s.of, lang)}
                </span>
              </div>
              <div
                role="progressbar"
                aria-label={t("tracker.production.stageAria", { stage: name, done: s.done, of: s.of })}
                aria-valuemin={0}
                aria-valuemax={s.of}
                aria-valuenow={s.done}
                className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-surface-sunken"
              >
                <div className="h-full rounded-full bg-data transition-[width] duration-300 ease-out" style={{ width: `${pct}%` }} />
              </div>
            </li>
          );
        })}
      </ul>
      {order.progress && (
        <p className="mt-5 flex items-baseline justify-between border-t border-line pt-3 text-sm">
          <span className="text-ink-muted">{t("tracker.production.finished")}</span>
          <span className="tabular-nums">
            <span className="text-h3 font-semibold text-data">{num(order.progress.finished, lang)}</span>
            <span className="text-ink-muted"> / {num(order.qty, lang)}</span>
          </span>
        </p>
      )}
    </div>
  );
}
