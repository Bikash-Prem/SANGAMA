import * as T from "@radix-ui/react-tooltip";
import type { ReactNode } from "react";

/** Radix tooltip, loaded on demand by ./Tooltip so it stays out of the first-load bundle. */
export default function TooltipImpl({
  content,
  children,
  side,
}: {
  content: ReactNode;
  children: ReactNode;
  side: "top" | "bottom" | "left" | "right";
}) {
  return (
    <T.Provider delayDuration={400}>
      <T.Root>
        <T.Trigger asChild>{children}</T.Trigger>
        <T.Portal>
          <T.Content
            side={side}
            sideOffset={6}
            className="z-50 max-w-[280px] rounded-sm bg-ink px-3 py-2 text-sm text-bg shadow-md data-[state=delayed-open]:animate-in"
          >
            {content}
            <T.Arrow className="fill-ink" />
          </T.Content>
        </T.Portal>
      </T.Root>
    </T.Provider>
  );
}
