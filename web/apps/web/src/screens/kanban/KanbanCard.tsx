import { forwardRef, type HTMLAttributes, type KeyboardEvent } from "react";
import { useDraggable } from "@dnd-kit/core";
import { AlertTriangle, CalendarDays, Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { CapacityBar } from "../../components/CapacityBar";
import { StatusPill } from "../../components/StatusPill";
import { cn } from "../../lib/cn";
import { day, num } from "../../lib/format";
import { attentionReasons, shortRef, type BoardOrder } from "./board";

type FaceProps = { order: BoardOrder; pending?: boolean; overlay?: boolean } & HTMLAttributes<HTMLDivElement>;

/** The visual card. Shared by the in-column card and the drag overlay. No prices or payouts here. */
export const CardFace = forwardRef<HTMLDivElement, FaceProps>(function CardFace({ order: o, pending, overlay, className, ...rest }, ref) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const reasons = attentionReasons(o, t);
  const sourcing = ["REQUESTED", "SOURCING", "QUOTED"].includes(o.state) ? o.gap_qty : 0;
  return (
    <div
      ref={ref}
      className={cn(
        "group relative rounded-md border border-line bg-surface p-3 text-left shadow-sm transition-[box-shadow,transform,opacity] duration-150 ease-out",
        !overlay && "cursor-grab hover:-translate-y-px hover:shadow-md motion-reduce:hover:translate-y-0",
        overlay && "rotate-1 scale-[1.02] cursor-grabbing shadow-lg motion-reduce:rotate-0 motion-reduce:scale-100",
        pending && "opacity-60",
        className,
      )}
      {...rest}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-xs text-ink-muted">{shortRef(o.order_id)}</span>
        {pending ? (
          <span className="inline-flex items-center gap-1 text-xs text-ink-muted">
            <Loader2 aria-hidden className="size-3.5 animate-spin motion-reduce:animate-none" />
            {t("kanban.card.saving")}
          </span>
        ) : (
          <StatusPill state={o.state} />
        )}
      </div>
      <p className="mt-2 text-sm font-semibold text-ink">{o.design_name ?? o.design_class}</p>
      <p className="mt-0.5 text-xs text-ink-muted">
        <data value={o.qty} className="tabular-nums text-data">
          {num(o.qty, lang)}
        </data>{" "}
        {t("kanban.card.pieces")}
      </p>
      <div className="mt-3">
        <CapacityBar total={o.qty} firm={o.firm_qty} sourcing={sourcing} caption={false} />
        <p className="mt-1.5 text-xs text-ink-muted tabular-nums">
          {t("kanban.card.firm")} <span className="text-data">{num(o.firm_qty, lang)}</span>
          {o.gap_qty > 0 && (
            <>
              {" · "}
              <span className="text-data">{num(o.gap_qty, lang)}</span>{" "}
              {sourcing > 0 ? t("kanban.card.sourcing") : t("kanban.card.unsourced")}
            </>
          )}
        </p>
      </div>
      <p className="mt-2 flex items-center gap-1.5 text-xs text-ink-muted">
        <CalendarDays aria-hidden className="size-3.5" />
        {t("kanban.card.due")}{" "}
        <time dateTime={o.deadline} className="tabular-nums text-data">
          {day(o.deadline, lang)}
        </time>
      </p>
      {reasons.length > 0 && (
        <div className="mt-2 flex items-start gap-1.5 rounded-sm bg-warn-soft px-2 py-1.5 text-xs text-warn-ink">
          <AlertTriangle aria-hidden className="mt-px size-3.5 shrink-0 text-warn" />
          <span>
            <span className="sr-only">{t("kanban.attention")}: </span>
            {reasons.join(" · ")}
          </span>
        </div>
      )}
    </div>
  );
});

/** Draggable card. Click or Enter opens the drawer; Space lifts it for a keyboard move. */
export function KanbanCard({ order, pending, onOpen }: { order: BoardOrder; pending: boolean; onOpen: (id: string) => void }) {
  const { t } = useTranslation();
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({ id: order.order_id, data: { order }, disabled: pending });
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      onOpen(order.order_id);
      return;
    }
    listeners?.onKeyDown?.(e);
  };
  return (
    <li className="list-none">
      <span id={`hint-${order.order_id}`} className="sr-only">
        {t("kanban.card.hint")}
      </span>
      <CardFace
        ref={setNodeRef}
        id={`card-${order.order_id}`}
        order={order}
        pending={pending}
        {...attributes}
        {...listeners}
        onKeyDown={onKeyDown}
        onClick={() => onOpen(order.order_id)}
        aria-describedby={`${attributes["aria-describedby"] ?? ""} hint-${order.order_id}`.trim()}
        aria-busy={pending || undefined}
        className={cn(isDragging && "border-2 border-dashed border-line-strong bg-surface-sunken shadow-none [&>*]:invisible")}
      />
    </li>
  );
}
