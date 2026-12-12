import { useTranslation } from "react-i18next";
import { cn } from "../lib/cn";
import { day, time } from "../lib/format";

export type TimelineItem = { at: string; text: string; event?: string; actor?: string };

function family(ev = ""): string {
  if (/QUOTE|GUARD|REFUSED|APPROVED/.test(ev)) return "bg-data";
  if (/MAKER|CHECKIN|WITHDRAW|MANDATE/.test(ev)) return "bg-brand";
  if (/LAPSE|REPLAN|MISSED|REWORK/.test(ev)) return "bg-warn";
  return "bg-ink-muted";
}

export function Timeline({
  items,
  className,
  newestFirst = true,
  label = "Order history",
}: {
  items: TimelineItem[];
  className?: string;
  newestFirst?: boolean;
  label?: string;
}) {
  const { i18n } = useTranslation();
  const list = newestFirst ? [...items].reverse() : items;
  if (!list.length) return <p className={cn("text-sm text-ink-muted", className)}>No events yet.</p>;
  return (
    <ol aria-label={label} className={cn("relative space-y-4 border-l border-line pl-5", className)}>
      {list.map((it, i) => (
        <li key={`${it.at}-${i}`} className="relative">
          <span aria-hidden className={cn("absolute top-1.5 -left-[25px] size-2 rounded-full ring-4 ring-surface", family(it.event))} />
          <time dateTime={it.at} className="block text-xs tabular-nums text-ink-muted">
            {day(it.at, i18n.language)} · {time(it.at, i18n.language)}
          </time>
          <p className="text-sm text-ink">{it.text}</p>
          {it.actor && <p className="text-xs text-ink-muted">{it.actor}</p>}
        </li>
      ))}
    </ol>
  );
}
