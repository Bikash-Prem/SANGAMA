import "./strings";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Users } from "lucide-react";
import { useAction } from "../../api/useAction";
import { AppShell } from "../../components/AppShell";
import { Button } from "../../components/Button";
import { EmptyState, ErrorState } from "../../components/EmptyState";
import { SegmentedControl } from "../../components/SegmentedControl";
import { CardSkeleton } from "../../components/Skeleton";
import { exportMaker, getAdminListings, getAdminMakers, reinstateMaker, suspendMaker, type Profile } from "./api";

const MAKERS = ["sell", "admin", "makers"];

function MakerRow({ p }: { p: Profile }) {
  const { t } = useTranslation();
  const [reason, setReason] = useState("");
  const [need, setNeed] = useState(false);
  const act = useAction({
    run: (kind: "suspend" | "reinstate", key: string) => (kind === "suspend" ? suspendMaker : reinstateMaker)(p.profile_id, reason, key),
    invalidate: [MAKERS, ["sell", "admin", "listings"]],
    onConflict: "show",
  });
  const download = async () => {
    const data = await exportMaker(p.profile_id);
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: `maker-${p.profile_id}.json` });
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <li className="rounded-lg border border-line bg-surface p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-semibold text-ink">
          {p.name || "—"} <span className="font-normal text-ink-muted">· {p.village}</span>
        </p>
        <span className="rounded-full bg-surface-sunken px-2.5 py-0.5 text-xs font-semibold text-ink">{p.status}</span>
      </div>
      <p className="text-xs text-ink-muted">
        {p.profile_id} · {p.cluster_id} · {p.phone_masked}
      </p>
      {(p.status === "VERIFIED" || p.status === "SUSPENDED") && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <input
            aria-label={t("sell.admin.reason")}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder={need ? t("sell.staff.needNote") : t("sell.admin.reason")}
            className="h-10 w-64 rounded-md border border-line-strong bg-surface px-3 text-sm"
          />
          <Button
            size="sm"
            variant={p.status === "VERIFIED" ? "danger" : "primary"}
            pending={act.pending}
            onClick={() =>
              reason.trim() ? (setNeed(false), void act.run(p.status === "VERIFIED" ? "suspend" : "reinstate")) : setNeed(true)
            }
          >
            {p.status === "VERIFIED" ? t("sell.admin.suspend") : t("sell.admin.reinstate")}
          </Button>
          <Button size="sm" variant="ghost" onClick={() => void download()}>
            {t("sell.admin.export")}
          </Button>
        </div>
      )}
      {act.error && (
        <p role="alert" className="mt-2 text-sm text-danger">
          {act.error.message}
        </p>
      )}
    </li>
  );
}

export default function AdminSellers() {
  const { t } = useTranslation();
  const [tab, setTab] = useState<"makers" | "listings">("makers");
  const makers = useQuery({ queryKey: MAKERS, queryFn: ({ signal }) => getAdminMakers(signal) });
  const listings = useQuery({ queryKey: ["sell", "admin", "listings"], queryFn: ({ signal }) => getAdminListings(signal) });
  const nav = [
    { to: "/admin", label: t("admin.nav.clusters"), end: true },
    { to: "/admin/privacy", label: t("admin.nav.privacy") },
    { to: "/admin/sellers", label: t("admin.nav.sellers") },
  ];
  const q = tab === "makers" ? makers : listings;
  return (
    <AppShell nav={nav}>
      <h1 className="font-display text-h1 font-semibold text-brand">{t("sell.admin.title")}</h1>
      <SegmentedControl
        className="mt-4"
        label={t("sell.admin.title")}
        value={tab}
        onChange={setTab}
        items={[
          { value: "makers", label: t("sell.admin.makers") },
          { value: "listings", label: t("sell.admin.listings") },
        ]}
      />
      <p className="mt-3 text-sm text-ink-muted">
        {t("sell.admin.privacyBody")}{" "}
        <Link to="/admin/privacy" className="font-semibold text-brand underline">
          {t("sell.admin.privacy")}
        </Link>
      </p>
      <div className="mt-5">
        {q.isPending ? (
          <CardSkeleton lines={4} />
        ) : q.isError ? (
          <ErrorState error={q.error} onRetry={() => void q.refetch()} title="" />
        ) : tab === "makers" ? (
          !makers.data?.items.length ? (
            <EmptyState icon={<Users aria-hidden />} title={t("sell.admin.none")} body="" />
          ) : (
            <ul className="space-y-3">
              {makers.data.items.map((p) => (
                <MakerRow key={p.profile_id} p={p} />
              ))}
            </ul>
          )
        ) : (
          <ul className="space-y-2">
            {listings.data?.items.map((l) => (
              <li
                key={l.listing_id}
                className="flex flex-wrap items-baseline justify-between gap-2 rounded-lg border border-line bg-surface p-3"
              >
                <span className="font-semibold text-ink">{l.title}</span>
                <span className="text-sm text-ink-muted">
                  {l.maker} · {l.cluster_id} · {l.qty ?? "—"} · {l.status}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </AppShell>
  );
}
