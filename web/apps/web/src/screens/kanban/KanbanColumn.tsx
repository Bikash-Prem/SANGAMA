import type { ReactNode } from "react";
import { useDroppable } from "@dnd-kit/core";
import { AlertTriangle, Ban } from "lucide-react";
import { useTranslation } from "react-i18next";
import { cn } from "../../lib/cn";
import type { ColumnId } from "./board";

/** One board column. `drop` is set only while a card is being dragged. */
export function KanbanColumn({
  id,
  count,
  attention,
  drop,
  children,
}: {
  id: ColumnId;
  count: number;
  attention: number;
  drop: null | { ok: true } | { ok: false; reason: string } | "origin";
  children: ReactNode;
}) {
  const { t } = useTranslation();
  const { setNodeRef, isOver } = useDroppable({ id });
  const headingId = `col-${id}`;
  const allowed = drop && drop !== "origin" && drop.ok;
  const refused = drop && drop !== "origin" && !drop.ok ? drop.reason : null;
  return (
    <section
      ref={setNodeRef}
      id={`colwrap-${id}`}
      aria-labelledby={headingId}
      className={cn(
        "flex w-[280px] shrink-0 snap-start flex-col rounded-lg bg-surface-sunken p-3 xl:w-auto xl:min-w-[248px] xl:flex-1 xl:shrink transition-[background-color,outline-color] duration-150",
        allowed && "bg-brand-soft outline-2 -outline-offset-2 outline-dashed outline-brand/50",
        allowed && isOver && "outline-brand",
        refused && "cursor-not-allowed",
      )}
    >
      <header className="flex min-h-8 items-center gap-2 px-1">
        <h2 id={headingId} className={cn("text-sm font-semibold", refused ? "text-ink-disabled" : "text-ink")}>
          {t(`kanban.columns.${id}`)}
        </h2>
        <data value={count} className="rounded-full bg-surface px-2 text-xs font-semibold tabular-nums text-data">
          {count}
        </data>
        {attention > 0 && (
          <span className="ml-auto inline-flex items-center gap-1 text-xs font-semibold text-warn-ink">
            <AlertTriangle aria-hidden className="size-3.5 text-warn" />
            <data value={attention} className="tabular-nums">
              {attention}
            </data>
            <span className="sr-only">{t("kanban.attention")}</span>
          </span>
        )}
      </header>
      {refused && (
        <p className={cn("mx-1 mt-2 flex items-start gap-1.5 text-xs", isOver ? "text-ink" : "text-ink-muted")}>
          <Ban aria-hidden className="mt-px size-3.5 shrink-0" />
          {refused}
        </p>
      )}
      <ul className="mt-3 flex min-h-32 flex-1 flex-col gap-2">{children}</ul>
    </section>
  );
}

export function EmptyColumn() {
  const { t } = useTranslation();
  return (
    <li className="list-none rounded-md border border-dashed border-line px-3 py-6 text-center text-xs text-ink-muted">
      {t("kanban.emptyColumn")}
    </li>
  );
}
