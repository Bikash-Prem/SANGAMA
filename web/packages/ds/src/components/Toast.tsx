import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import { Icon } from "./Icon";

type Toast = { id: number; text: string; tone: "good" | "bad" };
const Ctx = createContext<(text: string, tone?: "good" | "bad") => void>(() => {});

/** Confirms what changed after an action ("Quote accepted"). Errors stay inline where they happened. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((text: string, tone: "good" | "bad" = "good") => {
    const id = Date.now() + Math.random();
    setItems((x) => [...x, { id, text, tone }]);
    setTimeout(() => setItems((x) => x.filter((t) => t.id !== id)), 4500);
  }, []);
  return (
    <Ctx.Provider value={push}>
      {children}
      <div aria-live="polite" role="status" className="pointer-events-none fixed right-4 bottom-4 z-50 flex flex-col gap-2">
        {items.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-center gap-2 rounded-[var(--radius-control)] px-4 py-3 font-semibold shadow-lg ${t.tone === "good" ? "bg-navy text-cream" : "bg-rust text-cream"}`}
          >
            <Icon name={t.tone === "good" ? "check" : "alert"} size={18} />
            {t.text}
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}

export const useToast = () => useContext(Ctx);
