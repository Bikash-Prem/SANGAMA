import { Button, Card, ErrorState, Field, Icon, Loading, PageHeader, Stepper, api, day, useI18n, useToast } from "@sangama/ds";
import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { messageOf, traceOf, useAsync } from "../hooks";

function inDays(n: number): string {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
}

export function NewRequest() {
  const { t, lang } = useI18n();
  const nav = useNavigate();
  const toast = useToast();
  const catalog = useAsync(() => api("GET", "/v1/catalog"));
  const [step, setStep] = useState(0);
  const [design, setDesign] = useState<string>("");
  const [qty, setQty] = useState("300");
  const [date, setDate] = useState(inDays(30));
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const key = useMemo(() => crypto.randomUUID(), []); // same key on retry: one order, never two

  const designs: any[] = catalog.data?.designs ?? [];
  const crafts: Record<string, any> = Object.fromEntries((catalog.data?.crafts ?? []).map((c: any) => [c.craft_id, c]));
  const chosen = designs.find((d) => d.design_class === design);
  const qtyN = Number(qty);
  const qtyErr = qty && (!Number.isInteger(qtyN) || qtyN < 1 || qtyN > 100000) ? "Enter 1 to 100,000 pieces" : undefined;
  const dateErr = date && date < inDays(7) ? "Choose a date at least 7 days from today" : undefined;

  const send = async () => {
    setBusy(true);
    setErr(null);
    try {
      const o = await api("POST", "/v1/orders", { body: { design_class: design, qty: qtyN, deadline: date }, idempotencyKey: key });
      toast("Request sent to the cluster");
      nav(`/buyer/orders/${o.order_id}`);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        eyebrow={
          <Link to="/buyer" className="inline-flex items-center gap-1 no-underline">
            <Icon name="back" size={16} />
            {t("orders.title")}
          </Link>
        }
        title={t("wizard.title")}
        subtitle="Three steps. Nothing is promised until makers have signed for every piece."
      />
      <Card className="max-w-4xl">
        <div className="border-b border-line px-6 py-5">
          <Stepper label={t("wizard.steps")} current={step} steps={[t("wizard.design"), t("wizard.qty"), t("wizard.review")]} />
        </div>
        <div className="px-6 py-6">
          {catalog.loading ? <Loading label={t("loading")} /> : null}
          {catalog.error ? <ErrorState title={t("error.load")} detail={messageOf(catalog.error)} onRetry={catalog.reload} /> : null}

          {step === 0 && catalog.data ? (
            <fieldset className="m-0 border-0 p-0">
              <legend className="mb-4 font-display text-xl font-bold">{t("wizard.design")}</legend>
              <div className="grid gap-4 sm:grid-cols-2">
                {designs.map((d) => {
                  const on = design === d.design_class;
                  return (
                    <label
                      key={d.design_class}
                      className={`flex cursor-pointer gap-4 rounded-[var(--radius-panel)] border-2 p-4 transition-colors ${on ? "border-rust bg-cream" : "border-line hover:border-navy/40"}`}
                    >
                      <input
                        type="radio"
                        name="design"
                        value={d.design_class}
                        checked={on}
                        onChange={() => setDesign(d.design_class)}
                        className="mt-1 h-5 w-5 accent-[#A13E26]"
                      />
                      <span className="flex flex-col gap-1">
                        <span className="font-display text-lg font-bold">{d.name}</span>
                        <span className="text-sm text-navy-soft">{crafts[d.craft_id]?.name ?? d.craft_id}</span>
                        <span className="text-sm">{crafts[d.craft_id]?.stages.map((s: [string, number]) => s[0]).join(" → ")}</span>
                        <span className="text-sm text-navy-soft">
                          {d.labels.length ? d.labels.map((l: any) => `${l.label} (verified)`).join(", ") : t("wizard.labels.none")}
                        </span>
                      </span>
                    </label>
                  );
                })}
              </div>
              <div className="mt-6 flex justify-end">
                <Button disabled={!design} onClick={() => setStep(1)}>
                  {t("wizard.next")}
                </Button>
              </div>
            </fieldset>
          ) : null}

          {step === 1 ? (
            <div className="flex flex-col gap-5">
              <div className="grid gap-5 sm:grid-cols-2">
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
              </div>
              <div className="flex justify-between gap-3">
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
            <div className="flex flex-col gap-5">
              <dl className="m-0 grid gap-4 rounded-[var(--radius-panel)] bg-cream p-5 sm:grid-cols-3">
                <div>
                  <dt className="text-sm text-navy-soft">Design</dt>
                  <dd className="m-0 font-semibold">{chosen?.name ?? design}</dd>
                </div>
                <div>
                  <dt className="text-sm text-navy-soft">Quantity</dt>
                  <dd className="m-0 font-semibold">{qtyN} pieces</dd>
                </div>
                <div>
                  <dt className="text-sm text-navy-soft">Needed by</dt>
                  <dd className="m-0 font-semibold">{day(date, lang)}</dd>
                </div>
              </dl>
              <div>
                <p className="m-0 font-semibold">What happens next</p>
                <ol className="m-0 mt-2 flex flex-col gap-1 pl-5 text-navy-soft">
                  <li>Your coordinator checks which makers have signed capacity for this design and date.</li>
                  <li>You see exactly how many pieces are firm. Missing pieces are shown, never hidden.</li>
                  <li>A quote appears here when every piece is covered. You approve it; nothing is charged before.</li>
                </ol>
              </div>
              {err ? <ErrorState title={messageOf(err)} traceId={traceOf(err)} /> : null}
              <div className="flex justify-between gap-3">
                <Button variant="secondary" onClick={() => setStep(1)}>
                  {t("wizard.back")}
                </Button>
                <Button busy={busy} onClick={send}>
                  {t("wizard.send")}
                </Button>
              </div>
            </div>
          ) : null}
        </div>
      </Card>
    </>
  );
}
