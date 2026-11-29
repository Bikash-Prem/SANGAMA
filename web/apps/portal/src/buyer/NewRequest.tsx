import { Button, ErrorState, Field, Loading, Stepper, api, day, useI18n } from "@sangama/ds";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { messageOf, traceOf, useAsync } from "../hooks";

function inDays(n: number): string {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
}

export function NewRequest() {
  const { t, lang } = useI18n();
  const nav = useNavigate();
  const catalog = useAsync(() => api("GET", "/v1/catalog"));
  const [step, setStep] = useState(0);
  const [design, setDesign] = useState<string>("");
  const [qty, setQty] = useState("300");
  const [date, setDate] = useState(inDays(30));
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const key = useMemo(() => crypto.randomUUID(), []); // same key on retry: one order, never two

  const designs: any[] = catalog.data?.designs ?? [];
  const chosen = designs.find((d) => d.design_class === design);
  const qtyN = Number(qty);
  const qtyErr = qty && (!Number.isInteger(qtyN) || qtyN < 1 || qtyN > 100000) ? "1 to 100,000 pieces" : undefined;
  const dateErr = date && date < inDays(7) ? "Choose a date at least 7 days from today" : undefined;

  const send = async () => {
    setBusy(true);
    setErr(null);
    try {
      const o = await api("POST", "/v1/orders", { body: { design_class: design, qty: qtyN, deadline: date }, idempotencyKey: key });
      nav(`/buyer/orders/${o.order_id}`);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="flex max-w-2xl flex-col gap-6">
      <h1>{t("wizard.title")}</h1>
      <Stepper label={t("wizard.steps")} current={step} steps={[t("wizard.design"), t("wizard.qty"), t("wizard.review")]} />
      {catalog.loading ? <Loading label={t("loading")} /> : null}
      {catalog.error ? <ErrorState title={t("error.load")} detail={messageOf(catalog.error)} onRetry={catalog.reload} /> : null}

      {step === 0 && catalog.data ? (
        <fieldset className="m-0 flex flex-col gap-3 border-0 p-0">
          <legend className="mb-2 font-semibold">{t("wizard.design")}</legend>
          {designs.map((d) => (
            <label
              key={d.design_class}
              className={`flex min-h-12 cursor-pointer items-center gap-3 rounded-[var(--radius-control)] px-3 py-2 ring-2 ring-inset ${design === d.design_class ? "ring-rust bg-cream-deep" : "ring-navy/25"}`}
            >
              <input
                type="radio"
                name="design"
                value={d.design_class}
                checked={design === d.design_class}
                onChange={() => setDesign(d.design_class)}
                className="h-5 w-5 accent-[#A13E26]"
              />
              <span className="flex flex-col">
                <span className="font-semibold">{d.name}</span>
                <span className="text-sm text-navy-soft">
                  {d.labels.length ? d.labels.map((l: any) => l.label).join(", ") : t("wizard.labels.none")}
                </span>
              </span>
            </label>
          ))}
          <div>
            <Button disabled={!design} onClick={() => setStep(1)}>
              {t("wizard.next")}
            </Button>
          </div>
        </fieldset>
      ) : null}

      {step === 1 ? (
        <div className="flex flex-col gap-4">
          <Field
            label={t("wizard.qty.label")}
            hint={t("wizard.qty.hint")}
            inputMode="numeric"
            value={qty}
            error={qtyErr}
            onChange={(e) => setQty(e.target.value.replace(/\D/g, ""))}
          />
          <Field
            label={t("wizard.date.label")}
            hint={t("wizard.date.hint")}
            type="date"
            value={date}
            min={inDays(7)}
            error={dateErr}
            onChange={(e) => setDate(e.target.value)}
          />
          <div className="flex gap-3">
            <Button variant="secondary" onClick={() => setStep(0)}>
              {t("wizard.back")}
            </Button>
            <Button disabled={!!qtyErr || !!dateErr || !qty} onClick={() => setStep(2)}>
              {t("wizard.next")}
            </Button>
          </div>
        </div>
      ) : null}

      {step === 2 ? (
        <div className="flex flex-col gap-4">
          <p className="m-0 max-w-prose text-lg">
            {t("wizard.review.body", { qty: qtyN, design: chosen?.name ?? design, date: day(date, lang) })}
          </p>
          {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}
          <div className="flex gap-3">
            <Button variant="secondary" onClick={() => setStep(1)}>
              {t("wizard.back")}
            </Button>
            <Button busy={busy} onClick={send}>
              {t("wizard.send")}
            </Button>
          </div>
        </div>
      ) : null}
    </section>
  );
}
