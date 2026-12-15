import "./strings";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Check, FlaskConical, Hammer, ShieldCheck } from "lucide-react";
import { useSession } from "../../auth/session";
import { AppShell } from "../../components/AppShell";
import { Card } from "../../components/Card";

function List({ items }: { items: string[] }) {
  return (
    <ul className="mt-3 space-y-2">
      {items.map((x) => (
        <li key={x} className="flex gap-3 text-ink">
          <Check aria-hidden className="mt-1 size-5 shrink-0 text-live-ink" />
          <span>{x}</span>
        </li>
      ))}
    </ul>
  );
}

/** Public: who can sell, how it works, what is simulated. Then sign in and apply. */
export default function Explainer() {
  const { t } = useTranslation();
  const signedIn = useSession((s) => s.provider);
  const list = (k: string) => t(k, { returnObjects: true }) as unknown as string[];
  const target = "/seller/apply";
  return (
    <AppShell>
      <div className="mx-auto max-w-3xl">
        <h1 className="font-display text-h1 font-semibold text-brand">{t("sell.explain.title")}</h1>
        <p className="mt-3 text-[18px] text-ink">{t("sell.explain.lede")}</p>
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <Card className="p-5">
            <h2 className="flex items-center gap-2 text-[20px] font-semibold text-ink">
              <Hammer aria-hidden className="size-6 text-brand" />
              {t("sell.explain.whoTitle")}
            </h2>
            <List items={list("sell.explain.who")} />
          </Card>
          <Card className="p-5">
            <h2 className="flex items-center gap-2 text-[20px] font-semibold text-ink">
              <ShieldCheck aria-hidden className="size-6 text-brand" />
              {t("sell.explain.howTitle")}
            </h2>
            <ol className="mt-3 space-y-2">
              {list("sell.explain.how").map((x, i) => (
                <li key={x} className="flex gap-3 text-ink">
                  <span aria-hidden className="grid size-6 shrink-0 place-items-center rounded-full bg-brand text-sm text-on-brand">
                    {i + 1}
                  </span>
                  <span>{x}</span>
                </li>
              ))}
            </ol>
          </Card>
        </div>
        <Card className="mt-4 bg-data-soft p-5">
          <h2 className="flex items-center gap-2 text-[20px] font-semibold text-ink">
            <FlaskConical aria-hidden className="size-6 text-data" />
            {t("sell.explain.simTitle")}
          </h2>
          <List items={list("sell.explain.sim")} />
        </Card>
        <div className="mt-8 flex flex-col items-start gap-2">
          <Link
            to={signedIn ? target : `/signin?next=${encodeURIComponent(target)}`}
            className="inline-flex min-h-16 items-center justify-center rounded-lg bg-brand px-8 text-[18px] font-semibold text-on-brand hover:bg-brand-hover"
          >
            {signedIn ? t("sell.explain.ctaIn") : t("sell.explain.cta")}
          </Link>
          <p className="text-sm text-ink-muted">{t("sell.explain.free")}</p>
        </div>
      </div>
    </AppShell>
  );
}
