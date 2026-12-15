import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import type { BoardSummary } from "../../api/schemas";
import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  pointerWithin,
  rectIntersection,
  useSensor,
  useSensors,
  type Announcements,
  type CollisionDetection,
  type DragEndEvent,
  type DragStartEvent,
  type KeyboardCoordinateGetter,
} from "@dnd-kit/core";
import { AlertTriangle, TimerOff } from "lucide-react";
import { useTranslation } from "react-i18next";
import * as E from "../../api/endpoints";
import { ApiError } from "../../api/errors";
import { useLive } from "../../api/live";
import { notify } from "../../api/query";
import { newKey } from "../../api/useAction";
import { AppShell } from "../../components/AppShell";
import { ErrorState } from "../../components/EmptyState";
import { LiveIndicator } from "../../components/LiveIndicator";
import { Loading, Skeleton } from "../../components/Skeleton";
import { Stat } from "../../components/Stat";
import { cn } from "../../lib/cn";
import { COLUMNS, columnOf, fetchBoard, needsAttention, shortRef, transition, type BoardOrder, type ColumnId } from "./board";
import { CardFace, KanbanCard } from "./KanbanCard";
import { EmptyColumn, KanbanColumn } from "./KanbanColumn";

// The order drawer (forms, selects, popovers) loads on first open, not with the board.
const OrderDrawer = lazy(() => import("./OrderDrawer").then((m) => ({ default: m.OrderDrawer })));

const BOARD_KEYS = [["board"], ["board-summary"], ["board-order"]];

/** Arrow Left/Right jump the lifted card to the neighbouring column; Up/Down do nothing. */
const columnJump: KeyboardCoordinateGetter = (event, { currentCoordinates, context }) => {
  const dir = event.code === "ArrowRight" ? 1 : event.code === "ArrowLeft" ? -1 : 0;
  if (event.code === "ArrowUp" || event.code === "ArrowDown") {
    event.preventDefault();
    return currentCoordinates;
  }
  if (!dir) return undefined;
  event.preventDefault();
  const rect = context.collisionRect;
  if (!rect) return currentCoordinates;
  const cx = rect.left + rect.width / 2;
  let best: { d: number; centre: number } | null = null;
  for (const c of context.droppableContainers.getEnabled()) {
    const r = context.droppableRects.get(c.id);
    if (!r) continue;
    const centre = r.left + r.width / 2;
    const d = (centre - cx) * dir;
    if (d > 4 && (!best || d < best.d)) best = { d, centre };
  }
  if (!best) return currentCoordinates;
  return { x: currentCoordinates.x + (best.centre - cx), y: currentCoordinates.y };
};

const collision: CollisionDetection = (args) => {
  const p = pointerWithin(args);
  return p.length ? p : rectIntersection(args);
};

export default function KanbanScreen() {
  const { t } = useTranslation();
  const { orderId } = useParams();
  // Mount the drawer once an order was first opened, then keep it mounted so it can animate closed.
  const [drawerWanted, setDrawerWanted] = useState(!!orderId);
  useEffect(() => {
    if (orderId) setDrawerWanted(true);
  }, [orderId]);
  const navigate = useNavigate();
  const qc = useQueryClient();

  const board = useQuery({ queryKey: ["board"], queryFn: ({ signal }) => fetchBoard(signal) });
  const summary = useQuery({ queryKey: ["board-summary"], queryFn: ({ signal }) => E.getBoardSummary(signal) });
  const live = useLive({ sse: "/v1/stream/board", ws: "/v1/ws/board", invalidate: BOARD_KEYS });

  const [attentionOnly, setAttentionOnly] = useState(false);
  const [showLapsed, setShowLapsed] = useState(false);
  const [pending, setPending] = useState<Record<string, ColumnId>>({});
  const [active, setActive] = useState<BoardOrder | null>(null);

  const orders = useMemo(() => board.data ?? [], [board.data]);
  const visible = orders.filter((o) => o.state !== "LAPSED");
  const attentionCount = visible.filter(needsAttention).length;
  const lapsedCount = orders.length - visible.length;

  // Return focus to the card that opened the drawer once it closes.
  const lastOpened = useRef<string | undefined>(orderId);
  useEffect(() => {
    if (orderId) {
      lastOpened.current = orderId;
      return;
    }
    const id = lastOpened.current;
    if (!id) return;
    const h = window.setTimeout(() => document.getElementById(`card-${id}`)?.focus(), 50);
    return () => window.clearTimeout(h);
  }, [orderId]);

  const open = useCallback((id: string) => navigate(`/coordinator/orders/${encodeURIComponent(id)}`), [navigate]);
  const close = useCallback(() => navigate("/coordinator"), [navigate]);

  /** Shared by drag and the drawer's "Move to…" Select. One idempotency key per move. */
  const move = useCallback(
    async (o: BoardOrder, to: ColumnId): Promise<boolean> => {
      const tr = transition(o, to, t);
      if (!tr.ok) {
        notify({ tone: "warn", text: tr.reason });
        return false;
      }
      const key = newKey();
      setPending((p) => ({ ...p, [o.order_id]: to }));
      try {
        for (let attempt = 0; ; attempt++) {
          try {
            await tr.run(key);
            break;
          } catch (e) {
            if (e instanceof ApiError && e.retryableMutation && attempt < 2) continue;
            throw e;
          }
        }
        await Promise.all(BOARD_KEYS.map((k) => qc.invalidateQueries({ queryKey: k })));
        notify({ tone: "success", text: t("kanban.move.done", { ref: shortRef(o.order_id), column: t(`kanban.columns.${to}`) }) });
        return true;
      } catch (e) {
        const msg = e instanceof Error ? e.message : String(e);
        notify({ tone: "danger", text: t("kanban.move.failed", { message: msg }) });
        void qc.invalidateQueries({ queryKey: ["board"] });
        return false;
      } finally {
        setPending((p) => {
          const n = { ...p };
          delete n[o.order_id];
          return n;
        });
      }
    },
    [qc, t],
  );

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor, {
      coordinateGetter: columnJump,
      keyboardCodes: { start: ["Space"], cancel: ["Escape"], end: ["Space", "Enter"] },
    }),
  );

  const byId = (id: string | number) => orders.find((o) => o.order_id === String(id));
  const colName = (id: string | number | undefined) => (id ? t(`kanban.columns.${id}`) : "");
  const announcements: Announcements = {
    onDragStart: ({ active: a }) => {
      const o = byId(a.id);
      return o ? t("kanban.a11y.start", { ref: shortRef(o.order_id), column: colName(columnOf(o.state)) }) : undefined;
    },
    onDragOver: ({ active: a, over }) => {
      const o = byId(a.id);
      if (!o || !over) return undefined;
      const tr = transition(o, over.id as ColumnId, t);
      return tr.ok
        ? t("kanban.a11y.overOk", { column: colName(over.id) })
        : t("kanban.a11y.overNo", { column: colName(over.id), reason: tr.reason });
    },
    onDragEnd: ({ active: a, over }) => {
      const o = byId(a.id);
      if (!o) return undefined;
      if (!over) return t("kanban.a11y.cancel", { ref: shortRef(o.order_id) });
      const tr = transition(o, over.id as ColumnId, t);
      return tr.ok
        ? t("kanban.a11y.dropOk", { ref: shortRef(o.order_id), column: colName(over.id) })
        : t("kanban.a11y.dropNo", { reason: tr.reason });
    },
    onDragCancel: ({ active: a }) => {
      const o = byId(a.id);
      return o ? t("kanban.a11y.cancel", { ref: shortRef(o.order_id) }) : undefined;
    },
  };

  const onDragStart = (e: DragStartEvent) => setActive(byId(e.active.id) ?? null);
  const onDragEnd = (e: DragEndEvent) => {
    setActive(null);
    const o = byId(e.active.id);
    if (!o || !e.over) return;
    const to = e.over.id as ColumnId;
    if (to === columnOf(o.state)) return;
    void move(o, to);
  };

  const columns = COLUMNS.filter((c) => c.id !== "lapsed" || showLapsed);
  const shown = (showLapsed ? orders : visible).filter((o) => !attentionOnly || needsAttention(o));

  // On a narrow screen the board scrolls sideways; open on the first column that has a card (once).
  const openedOnFilled = useRef(false);
  useEffect(() => {
    if (openedOnFilled.current || shown.length === 0 || window.innerWidth >= 1280) return;
    openedOnFilled.current = true;
    const first = COLUMNS.find((c) => shown.some((o) => (pending[o.order_id] ?? columnOf(o.state)) === c.id));
    if (first && first.id !== COLUMNS[0]?.id) {
      document.getElementById(`colwrap-${first.id}`)?.scrollIntoView({ behavior: "auto", inline: "start", block: "nearest" });
    }
  }, [shown, pending]);

  return (
    <AppShell
      wide
      nav={[
        { to: "/coordinator", label: t("kanban.nav"), end: true },
        { to: "/coordinator/shop", label: t("kanban.shopNav") },
        { to: "/sell", label: t("kanban.productsNav") },
        { to: "/coordinator/sellers", label: t("kanban.sellersNav") },
        { to: "/coordinator/reviews", label: t("kanban.reviewsNav") },
      ]}
      right={<LiveIndicator status={live} />}
    >
      <div className="w-full">
        <header className="flex flex-wrap items-end justify-between gap-6">
          <div>
            <p className="text-sm text-ink-muted">{t("kanban.eyebrow")}</p>
            <h1 className="mt-1 font-display text-h1 font-semibold text-brand">{t("kanban.title")}</h1>
          </div>
        </header>

        <SummaryRow summary={summary} />

        <div className="lathe-divider mt-8" aria-hidden />

        <div role="group" aria-label={t("kanban.filters")} className="mt-6 flex flex-wrap items-center gap-3">
          {(attentionCount > 0 || attentionOnly) && (
            <button
              type="button"
              aria-pressed={attentionOnly}
              onClick={() => setAttentionOnly((v) => !v)}
              disabled={board.isPending}
              className={cn(
                "inline-flex h-11 items-center gap-2 rounded-full border px-4 text-sm font-semibold transition-colors duration-150",
                attentionOnly ? "border-warn-ink bg-warn-ink text-on-brand" : "border-warn bg-warn-soft text-warn-ink hover:bg-surface",
              )}
            >
              <AlertTriangle aria-hidden className={cn("size-4", attentionOnly ? "text-on-brand" : "text-warn")} />
              {t("kanban.needsAttention")}
              <data value={attentionCount} className="tabular-nums">
                {attentionCount}
              </data>
            </button>
          )}
          {(lapsedCount > 0 || showLapsed) && (
            <button
              type="button"
              aria-pressed={showLapsed}
              onClick={() => setShowLapsed((v) => !v)}
              disabled={board.isPending}
              className={cn(
                "inline-flex h-11 items-center gap-2 rounded-full border px-4 text-sm font-semibold transition-colors duration-150",
                showLapsed ? "border-ink bg-ink text-bg" : "border-line-strong bg-surface text-ink-muted hover:text-ink",
              )}
            >
              <TimerOff aria-hidden className="size-4" />
              {t("kanban.showLapsed")}
              <data value={lapsedCount} className="tabular-nums">
                {lapsedCount}
              </data>
            </button>
          )}
          {attentionOnly && (
            <p role="status" className="text-sm text-ink-muted">
              {t("kanban.filteredNote", { count: attentionCount })}
            </p>
          )}
        </div>

        <div className="mt-6">
          {board.isPending ? (
            <BoardSkeleton />
          ) : board.isError ? (
            <ErrorState error={board.error} onRetry={() => void board.refetch()} title={t("kanban.errorTitle")} />
          ) : (
            <DndContext
              sensors={sensors}
              collisionDetection={collision}
              onDragStart={onDragStart}
              onDragEnd={onDragEnd}
              onDragCancel={() => setActive(null)}
              accessibility={{ announcements, screenReaderInstructions: { draggable: t("kanban.a11y.instructions") } }}
            >
              <nav aria-label={t("kanban.jump")} className="-mx-4 mb-3 flex gap-2 overflow-x-auto px-4 sm:-mx-6 sm:px-6 xl:hidden">
                {columns.map((c) => {
                  const n = shown.filter((o) => (pending[o.order_id] ?? columnOf(o.state)) === c.id).length;
                  return (
                    <button
                      key={c.id}
                      type="button"
                      onClick={() =>
                        document
                          .getElementById(`colwrap-${c.id}`)
                          ?.scrollIntoView({ behavior: "smooth", inline: "start", block: "nearest" })
                      }
                      className={cn(
                        "inline-flex h-11 shrink-0 items-center gap-2 rounded-full border border-line-strong bg-surface px-4 text-sm font-semibold text-ink",
                        n === 0 && "text-ink-muted",
                      )}
                    >
                      {t(`kanban.columns.${c.id}`)}
                      <data value={n} className="tabular-nums text-data">
                        {n}
                      </data>
                    </button>
                  );
                })}
              </nav>
              <div
                role="region"
                aria-label={t("kanban.boardRegion")}
                // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- scrollable region must be keyboard reachable
                tabIndex={0}
                className="-mx-4 snap-x snap-mandatory scroll-px-4 overflow-x-auto px-4 pb-4 sm:-mx-6 sm:px-6 xl:snap-none"
              >
                <div className="flex gap-4">
                  {columns.map((c) => {
                    const cards = shown.filter((o) => (pending[o.order_id] ?? columnOf(o.state)) === c.id);
                    const drop = !active ? null : columnOf(active.state) === c.id ? ("origin" as const) : transition(active, c.id, t);
                    return (
                      <KanbanColumn
                        key={c.id}
                        id={c.id}
                        count={cards.length}
                        attention={cards.filter(needsAttention).length}
                        drop={drop && drop !== "origin" ? (drop.ok ? { ok: true } : { ok: false, reason: drop.reason }) : drop}
                      >
                        {cards.length === 0 ? (
                          <EmptyColumn />
                        ) : (
                          cards.map((o) => <KanbanCard key={o.order_id} order={o} pending={!!pending[o.order_id]} onOpen={open} />)
                        )}
                      </KanbanColumn>
                    );
                  })}
                </div>
              </div>
              <DragOverlay dropAnimation={{ duration: 150, easing: "cubic-bezier(.2,.8,.2,1)" }}>
                {active ? <CardFace order={active} overlay /> : null}
              </DragOverlay>
            </DndContext>
          )}
        </div>
      </div>
      {drawerWanted && (
        <Suspense fallback={null}>
          <OrderDrawer orderId={orderId} onClose={close} move={move} moving={!!(orderId && pending[orderId])} />
        </Suspense>
      )}
    </AppShell>
  );
}

function SummaryRow({ summary }: { summary: UseQueryResult<BoardSummary> }) {
  const { t } = useTranslation();
  if (summary.isPending) {
    return (
      <Loading label={t("kanban.loadingSummary")} className="mt-8 grid grid-cols-2 gap-6 md:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="w-24" />
            <Skeleton shape="stat" />
          </div>
        ))}
      </Loading>
    );
  }
  if (summary.isError) {
    return (
      <p role="alert" className="mt-8 flex flex-wrap items-center gap-3 text-sm text-danger">
        {t("kanban.summaryError")}
        <button
          type="button"
          onClick={() => void summary.refetch()}
          className="inline-flex h-11 items-center font-semibold text-brand underline-offset-4 hover:underline"
        >
          {t("common.retry")}
        </button>
      </p>
    );
  }
  const s = summary.data;
  return (
    <dl className="mt-8 grid grid-cols-2 gap-6 md:grid-cols-4">
      <Stat
        label={t("kanban.stats.open")}
        value={Object.entries(s.by_state).reduce((n, [st, c]) => (st === "SETTLED" || st === "LAPSED" ? n : n + c), 0)}
        unit={t("kanban.stats.openUnit")}
      />
      <Stat label={t("kanban.stats.toSource")} value={s.pieces_to_source} unit={t("kanban.stats.toSourceUnit")} />
      <Stat label={t("kanban.stats.approvals")} value={s.maker_approvals_pending} unit={t("kanban.stats.approvalsUnit")} />
      <Stat label={t("kanban.stats.quality")} value={s.quality_queue} unit={t("kanban.stats.qualityUnit")} />
    </dl>
  );
}

function BoardSkeleton() {
  const { t } = useTranslation();
  return (
    <Loading label={t("kanban.loading")} className="flex gap-4 overflow-hidden">
      {[3, 2, 2, 1, 1].map((n, i) => (
        <div key={i} className="w-[296px] shrink-0 xl:w-auto xl:flex-1 rounded-lg bg-surface-sunken p-3">
          <Skeleton className="h-4 w-28" />
          <div className="mt-3 space-y-2">
            {Array.from({ length: n }, (_, j) => (
              <div key={j} className="rounded-md border border-line bg-surface p-3">
                <div className="flex justify-between">
                  <Skeleton className="h-3 w-16" />
                  <Skeleton className="h-5 w-20 rounded-full" />
                </div>
                <Skeleton className="mt-3 h-4 w-4/5" />
                <Skeleton shape="bar" className="mt-3" />
                <Skeleton className="mt-3 h-3 w-1/2" />
              </div>
            ))}
          </div>
        </div>
      ))}
    </Loading>
  );
}
