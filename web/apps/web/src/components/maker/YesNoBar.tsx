import { Check, Loader2, X } from "lucide-react";
import { cn } from "../../lib/cn";

export function YesNoBar({
  label,
  onYes,
  onNo,
  pending,
  yes = "Yes",
  no = "No",
}: {
  label: string;
  onYes: () => void;
  onNo: () => void;
  pending?: "yes" | "no" | null;
  yes?: string;
  no?: string;
}) {
  const btn = "flex h-[72px] flex-1 items-center justify-center gap-3 rounded-md text-[20px] font-semibold [&_svg]:size-8";
  return (
    <div
      role="group"
      aria-label={label}
      className="fixed inset-x-0 bottom-0 z-30 flex gap-3 border-t border-line bg-surface p-3 pb-[calc(12px+env(safe-area-inset-bottom))] shadow-lg"
    >
      <button
        type="button"
        aria-busy={pending === "no" || undefined}
        aria-disabled={!!pending || undefined}
        onClick={() => !pending && onNo()}
        className={cn(btn, "border border-line-strong bg-surface text-ink")}
      >
        {pending === "no" ? <Loader2 aria-hidden className="animate-spin" /> : <X aria-hidden />}
        {no}
      </button>
      <button
        type="button"
        aria-busy={pending === "yes" || undefined}
        aria-disabled={!!pending || undefined}
        onClick={() => !pending && onYes()}
        className={cn(btn, "bg-brand text-on-brand")}
      >
        {pending === "yes" ? <Loader2 aria-hidden className="animate-spin" /> : <Check aria-hidden />}
        {yes}
      </button>
    </div>
  );
}
