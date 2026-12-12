import { Component, lazy, Suspense, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { EyeOff, Info, MapPin, RefreshCw } from "lucide-react";
import { getPublicClusters } from "../../api/endpoints";
import type { PublicCluster } from "../../api/schemas";
import { Button } from "../../components/Button";
import { Loading, Skeleton } from "../../components/Skeleton";
import { num } from "../../lib/format";

const ClusterMap = lazy(() => import("./ClusterMap"));

function hasWebgl(): boolean {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
}

/** Catches a failed chunk load or a MapLibre constructor crash; the list stays. */
class MapBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  override state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  override render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

function Note({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="flex items-start gap-2 rounded-md bg-surface-sunken px-4 py-3 text-sm text-ink-muted">
      <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
      {children}
    </p>
  );
}

export function ClusterSection() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: ["public-clusters"], queryFn: ({ signal }) => getPublicClusters(signal), refetchInterval: 30_000 });
  const [webgl] = useState(hasWebgl);
  const [mapFailed, setMapFailed] = useState(false);

  const list = (cs: PublicCluster[]) => (
    <ul className="divide-y divide-line rounded-lg border border-line bg-surface shadow-sm">
      {cs.map((c) => (
        <li key={c.id} className="flex items-start gap-3 p-4">
          <span
            className={
              c.active_mandates == null
                ? "mt-1.5 size-3 shrink-0 rounded-full border-2 border-brand bg-surface"
                : "mt-1.5 size-3 shrink-0 rounded-full bg-brand"
            }
            aria-hidden
          />
          <div className="min-w-0">
            <p className="font-semibold text-ink">{c.name}</p>
            <p className="text-sm text-ink-muted">{c.district}</p>
            {c.active_mandates == null ? (
              <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-muted">
                <EyeOff aria-hidden className="size-4" />
                {t("landing.map.hidden")}
              </p>
            ) : (
              <p className="mt-1 text-sm text-ink">
                <data className="font-semibold text-data" value={c.active_mandates}>
                  {num(c.active_mandates, i18n.language)}
                </data>{" "}
                {t("landing.map.active", { count: c.active_mandates })}
              </p>
            )}
          </div>
        </li>
      ))}
    </ul>
  );

  let mapSlot: ReactNode;
  let listSlot: ReactNode;
  if (q.isPending) {
    mapSlot = <Skeleton shape="block" className="h-[320px] w-full lg:h-full" />;
    listSlot = (
      <Loading label={t("landing.map.loadingList")} className="space-y-3 rounded-lg border border-line bg-surface p-4">
        {[0, 1].map((i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="w-3/5" />
            <Skeleton className="h-3 w-2/5" />
          </div>
        ))}
      </Loading>
    );
  } else if (q.isError) {
    mapSlot = null;
    listSlot = (
      <div role="alert" className="rounded-lg border border-line bg-surface p-6">
        <p className="text-danger">{t("landing.map.error")}</p>
        <Button
          className="mt-4"
          variant="secondary"
          icon={<RefreshCw aria-hidden className="size-4" />}
          pending={q.isFetching}
          pendingLabel={t("common.loading")}
          onClick={() => void q.refetch()}
        >
          {t("common.retry")}
        </Button>
      </div>
    );
  } else if (q.data.length === 0) {
    mapSlot = null;
    listSlot = (
      <div className="flex items-center gap-3 rounded-lg border border-line bg-surface p-6 text-ink-muted">
        <MapPin aria-hidden className="size-5 text-brand" />
        {t("landing.map.empty")}
      </div>
    );
  } else {
    const fallback = <Note>{t("landing.map.mapFailed")}</Note>;
    mapSlot = !webgl ? (
      <Note>{t("landing.map.noWebgl")}</Note>
    ) : mapFailed ? (
      fallback
    ) : (
      <MapBoundary fallback={fallback}>
        <Suspense
          fallback={
            <Loading label={t("landing.map.loadingMap")} className="h-full">
              <Skeleton shape="block" className="h-[320px] w-full lg:h-full" />
            </Loading>
          }
        >
          <div className="h-[320px] rounded-lg border border-line shadow-sm lg:h-full lg:min-h-[400px]">
            <ClusterMap clusters={q.data} label={t("landing.map.mapLabel")} onFail={() => setMapFailed(true)} />
          </div>
        </Suspense>
      </MapBoundary>
    );
    listSlot = list(q.data);
  }

  return (
    <div className={mapSlot ? "grid gap-6 lg:grid-cols-[1.6fr_1fr]" : "max-w-xl"}>
      {mapSlot && <div className="min-w-0">{mapSlot}</div>}
      <div>
        <h3 className="mb-3 text-sm font-semibold text-ink">{t("landing.map.listTitle")}</h3>
        {listSlot}
      </div>
    </div>
  );
}
