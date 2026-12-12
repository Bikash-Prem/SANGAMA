import * as D from "@radix-ui/react-dialog";
import type { ReactNode } from "react";
import { X } from "lucide-react";
import { cn } from "../lib/cn";

export function Drawer({
  open,
  onOpenChange,
  title,
  sub,
  children,
  footer,
  className,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
  title: ReactNode;
  sub?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
  className?: string;
}) {
  return (
    <D.Root open={open} onOpenChange={onOpenChange}>
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-40 bg-[rgb(30_27_46/.32)] data-[state=open]:animate-[fade-in_300ms_var(--ease-out)]" />
        <D.Content
          data-native-safe="top"
          className={cn(
            "fixed inset-y-0 right-0 z-50 flex w-full flex-col bg-surface-raised shadow-lg outline-none md:w-[480px] md:rounded-l-lg",
            "data-[state=open]:animate-[drawer-in_300ms_var(--ease-out)] motion-reduce:animate-none",
            className,
          )}
        >
          <header className="sticky top-0 flex items-start justify-between gap-4 border-b border-line px-6 py-4">
            <div className="min-w-0">
              <D.Title className="text-h2 font-display font-semibold text-ink">{title}</D.Title>
              {sub ? (
                <D.Description className="mt-1 text-sm text-ink-muted">{sub}</D.Description>
              ) : (
                <D.Description className="sr-only">Details</D.Description>
              )}
            </div>
            <D.Close aria-label="Close" className="grid size-11 shrink-0 place-items-center rounded-md text-ink hover:bg-surface-sunken">
              <X aria-hidden className="size-5" />
            </D.Close>
          </header>
          <div className="flex-1 overflow-y-auto px-6 py-5">{children}</div>
          {footer && <footer className="sticky bottom-0 border-t border-line bg-surface-raised px-6 py-4">{footer}</footer>}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}
