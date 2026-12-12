import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Info, TriangleAlert, X } from "lucide-react";
import { onNotice, type Notice } from "../api/query";
import { cn } from "../lib/cn";

type Item = Notice & { id: string };
const ICON = { info: Info, success: CheckCircle2, warn: TriangleAlert, danger: AlertCircle };
const BAR = { info: "before:bg-data", success: "before:bg-live-ink", warn: "before:bg-warn", danger: "before:bg-danger" };

/** Bottom-right stack, max 3. Info/success dismiss after 5 s; warnings and errors stay. */
export function Toaster() {
  const [items, setItems] = useState<Item[]>([]);
  useEffect(
    () =>
      onNotice((n) => {
        const id = n.id ?? crypto.randomUUID();
        setItems((xs) => [...xs.filter((x) => x.id !== id), { ...n, id }].slice(-3));
        if (n.tone === "info" || n.tone === "success") setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), 5000);
      }),
    [],
  );
  return (
    <div
      data-native-safe="bottom"
      className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex flex-col items-end gap-2 sm:left-auto sm:w-[380px]"
    >
      {items.map((n) => {
        const I = ICON[n.tone];
        return (
          <div
            key={n.id}
            role={n.tone === "danger" ? "alert" : "status"}
            className={cn(
              "pointer-events-auto relative flex w-full items-start gap-3 overflow-hidden rounded-md bg-surface-raised py-3 pr-2 pl-5 text-sm text-ink shadow-lg before:absolute before:inset-y-0 before:left-0 before:w-1",
              BAR[n.tone],
            )}
          >
            <I aria-hidden className="mt-0.5 size-4 shrink-0" />
            <p className="flex-1">{n.text}</p>
            <button
              type="button"
              aria-label="Dismiss"
              className="-my-1 grid size-8 place-items-center rounded-sm hover:bg-surface-sunken"
              onClick={() => setItems((xs) => xs.filter((x) => x.id !== n.id))}
            >
              <X aria-hidden className="size-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
