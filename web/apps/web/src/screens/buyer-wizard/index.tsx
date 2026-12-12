import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ArrowLeft, ArrowRight, Send } from "lucide-react";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { Button } from "../../components/Button";
import { WizardStepper } from "../../components/Stepper";
import { getCatalog, requestOrder, type NewOrder } from "../../api/endpoints";
import { useAction } from "../../api/useAction";
import { BUYER_ORDERS_KEY } from "./BuyerHome";
import { SourcingPanel } from "./SourcingPanel";
import { ProductStep, QuantityStep, ReviewStep, SpecsStep } from "./steps";
import { useBuyerNav, useOnline } from "./shared";

export const CATALOG_KEY = ["catalog"] as const;

const MAX_QTY = 100_000;
const FIELD_STEP: Record<string, number> = { design_class: 0, qty: 1, deadline: 1, sourcing_days: 2 };

function isoPlusDays(n: number): string {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

type Errors = Partial<Record<"design_class" | "qty" | "deadline" | "sourcing_days", string>>;

export default function BuyerWizard() {
  const { t } = useTranslation();
  const nav = useBuyerNav();
  const navigate = useNavigate();
  const online = useOnline();
  const catalog = useQuery({ queryKey: CATALOG_KEY, queryFn: ({ signal }) => getCatalog(signal), staleTime: 5 * 60_000 });

  const [step, setStep] = useState(0);
  const [designClass, setDesignClass] = useState("");
  const [qtyText, setQtyText] = useState("");
  const [deadline, setDeadline] = useState("");
  const [sourcingDays, setSourcingDays] = useState("7");
  const [errors, setErrors] = useState<Errors>({});
  const minDate = useMemo(() => isoPlusDays(7), []);

  // One idempotency key per wizard instance: useAction creates it on mount and reuses it on every retry.
  const send = useAction<NewOrder, Awaited<ReturnType<typeof requestOrder>>>({
    run: (body, key) => requestOrder(body, key),
    invalidate: [BUYER_ORDERS_KEY],
    onSuccess: (o) => navigate(`/buyer/orders/${encodeURIComponent(o.order_id)}`),
  });

  const design = catalog.data?.designs.find((d) => d.design_class === designClass) ?? null;
  const craft = design ? catalog.data?.crafts.find((c) => c.craft_id === design.craft_id) : undefined;
  const cluster = design ? catalog.data?.clusters.find((c) => c.cluster_id === design.cluster_id) : undefined;
  const qty = /^\d+$/.test(qtyText) ? Number(qtyText) : null;
  const validQty = qty != null && qty >= 1 && qty <= MAX_QTY ? qty : null;

  const steps = [
    t("buyer-wizard.steps.product"),
    t("buyer-wizard.steps.qty"),
    t("buyer-wizard.steps.specs"),
    t("buyer-wizard.steps.review"),
  ];
  const headings = [
    t("buyer-wizard.product.heading"),
    t("buyer-wizard.qty.heading"),
    t("buyer-wizard.specs.heading"),
    t("buyer-wizard.review.heading"),
  ];
  const intros = [
    t("buyer-wizard.product.intro"),
    t("buyer-wizard.qty.intro"),
    t("buyer-wizard.specs.intro"),
    t("buyer-wizard.review.intro"),
  ];

  // Focus the step heading whenever the step changes (not on first paint).
  const headingRef = useRef<HTMLHeadingElement>(null);
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    headingRef.current?.focus();
  }, [step]);

  // 422 from the server: show each field error on the step that owns the field.
  useEffect(() => {
    const err = send.error;
    if (!err || err.kind !== "validation") return;
    const fe = err.fieldErrors;
    const mapped: Errors = {};
    let target = 3;
    for (const [k, msg] of Object.entries(fe)) {
      const field = k.split(".")[0] as keyof Errors;
      if (field in FIELD_STEP) {
        mapped[field] = msg;
        target = Math.min(target, FIELD_STEP[field]);
      }
    }
    if (Object.keys(mapped).length) {
      setErrors(mapped);
      setStep(target);
    }
  }, [send.error]);

  function validate(s: number): Errors {
    const e: Errors = {};
    if (s === 0 && !design) e.design_class = t("buyer-wizard.product.required");
    if (s === 1) {
      if (validQty == null) e.qty = t("buyer-wizard.qty.error", { max: MAX_QTY.toLocaleString("en-IN") });
      if (!deadline) e.deadline = t("buyer-wizard.date.required");
      else if (deadline < minDate) e.deadline = t("buyer-wizard.date.tooEarly");
    }
    return e;
  }

  function next() {
    const e = validate(step);
    setErrors(e);
    if (Object.keys(e).length) return;
    if (step < 3) {
      setStep(step + 1);
      return;
    }
    if (!design || validQty == null || !online) return;
    send.reset();
    void send.run({ design_class: design.design_class, qty: validQty, deadline, sourcing_days: Number(sourcingDays) });
  }
  const nextRef = useRef(next);
  nextRef.current = next;

  function back() {
    setErrors({});
    if (step > 0) setStep(step - 1);
  }

  function goTo(s: number) {
    setErrors({});
    setStep(s);
  }

  // Enter advances from any field. Inputs commit on blur (DateField parses typed text there), so
  // blur first and advance on the next frame with the committed value.
  function onKeyDown(e: KeyboardEvent<HTMLFormElement>) {
    if (e.key !== "Enter" || e.shiftKey || e.nativeEvent.isComposing) return;
    const el = e.target as HTMLElement;
    if (el.tagName === "BUTTON" || el.tagName === "TEXTAREA" || el.getAttribute("role") === "combobox") return;
    e.preventDefault();
    if (el instanceof HTMLInputElement && el.type !== "radio") el.blur();
    requestAnimationFrame(() => nextRef.current());
  }

  const nonFieldError =
    send.error && !(send.error.kind === "validation" && Object.keys(send.error.fieldErrors).some((k) => k.split(".")[0] in FIELD_STEP));
  const handledElsewhere = send.error && ["auth", "forbidden", "conflict"].includes(send.error.kind);

  return (
    <AppShell nav={nav}>
      <div className="max-w-3xl pt-6">
        <p className="text-sm font-semibold text-ink-muted">{t("buyer-wizard.eyebrow")}</p>
        <h1 className="mt-1 font-display text-h1 font-semibold text-brand">{t("buyer-wizard.title")}</h1>
      </div>
      <WizardStepper steps={steps} current={step} className="mt-6 max-w-3xl" />
      <div aria-hidden className="lathe-divider mt-6 mb-8" />

      {!online && (
        <Banner variant="offline" className="mb-6">
          {t("buyer-wizard.offline")}
        </Banner>
      )}

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_360px] lg:items-start">
        {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions -- Enter advances; the form wraps real inputs */}
        <form
          noValidate
          onKeyDown={onKeyDown}
          onSubmit={(e) => {
            e.preventDefault();
            next();
          }}
          aria-labelledby="bw-step-heading"
        >
          <h2
            id="bw-step-heading"
            ref={headingRef}
            tabIndex={-1}
            className="font-display text-h2 font-semibold text-ink outline-none! shadow-none!"
          >
            {headings[step]}
          </h2>
          <p className="mt-2 mb-6 max-w-prose text-ink-muted">{intros[step]}</p>

          {step === 0 && (
            <ProductStep
              catalog={catalog.data}
              loading={catalog.isPending}
              error={catalog.isError ? catalog.error : null}
              onRetry={() => void catalog.refetch()}
              value={designClass}
              onChange={(v) => {
                setDesignClass(v);
                setErrors({});
              }}
              headingId="bw-step-heading"
              fieldError={errors.design_class}
            />
          )}
          {step === 1 && (
            <QuantityStep
              qty={qtyText}
              onQty={(v) => {
                setQtyText(v);
                if (errors.qty) setErrors((e) => ({ ...e, qty: undefined }));
              }}
              deadline={deadline}
              onDeadline={(v) => {
                setDeadline(v);
                if (errors.deadline) setErrors((e) => ({ ...e, deadline: undefined }));
              }}
              minDate={minDate}
              qtyError={errors.qty}
              dateError={errors.deadline}
            />
          )}
          {step === 2 && design && catalog.data && (
            <SpecsStep
              design={design}
              crafts={catalog.data.crafts}
              sourcingDays={sourcingDays}
              onSourcingDays={setSourcingDays}
              sourcingError={errors.sourcing_days}
            />
          )}
          {step === 3 && design && validQty != null && (
            <ReviewStep
              design={design}
              craftName={craft?.name ?? design.craft_id}
              clusterName={cluster?.name ?? design.cluster_id}
              qty={validQty}
              deadline={deadline}
              sourcingDays={Number(sourcingDays)}
              onEdit={goTo}
            />
          )}

          {step === 3 && nonFieldError && !handledElsewhere && send.error && (
            <Banner
              variant="retry"
              className="mt-6"
              action={
                <Button variant="secondary" size="sm" onClick={next} pending={send.pending}>
                  {t("common.retry")}
                </Button>
              }
            >
              <p>{t("buyer-wizard.review.sendError", { message: send.error.message.replace(/\.$/, "") })}</p>
              {send.error.traceId && <p className="mt-1 font-mono text-xs text-ink-muted">trace {send.error.traceId}</p>}
            </Banner>
          )}

          <div className="mt-8 flex flex-wrap items-center gap-3 border-t border-line pt-6">
            {step > 0 && (
              <Button
                variant="ghost"
                onClick={back}
                icon={<ArrowLeft aria-hidden className="size-4" />}
                disabledReason={send.pending ? t("buyer-wizard.review.sending") : null}
              >
                {t("common.back")}
              </Button>
            )}
            <div className="flex items-center gap-3 max-sm:w-full sm:ml-auto">
              {step < 3 && <span className="hidden text-xs text-ink-muted sm:inline">{t("buyer-wizard.enterHint")}</span>}
              {step < 3 ? (
                <Button
                  type="submit"
                  className="max-sm:min-h-12 max-sm:w-full"
                  trailingIcon={<ArrowRight aria-hidden className="size-4" />}
                  disabledReason={step === 0 && (catalog.isPending || catalog.isError) ? t("buyer-wizard.product.waitCatalog") : null}
                >
                  {t("common.next")}
                </Button>
              ) : (
                <Button
                  type="submit"
                  className="max-sm:min-h-12 max-sm:w-full"
                  icon={<Send aria-hidden className="size-4" />}
                  pending={send.pending}
                  pendingLabel={t("buyer-wizard.review.sending")}
                  disabledReason={online ? null : t("buyer-wizard.review.offlineReason")}
                >
                  {t("buyer-wizard.review.send")}
                </Button>
              )}
            </div>
          </div>
        </form>

        <aside aria-label={t("buyer-wizard.panel.title")} className="lg:sticky lg:top-24">
          <SourcingPanel design={design} clusterName={cluster?.name ?? null} qty={validQty} />
        </aside>
      </div>
    </AppShell>
  );
}
