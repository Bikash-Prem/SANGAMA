import { useQuery } from "@tanstack/react-query";
import { Bell as BellIcon } from "lucide-react";
import { Link } from "react-router-dom";
import { getNotifications } from "./api";

/** Header bell with the unread count. Loaded lazily so no screen pays for it before it is shown. */
export default function Bell({ label }: { label: string }) {
  const q = useQuery({ queryKey: ["notifications"], queryFn: ({ signal }) => getNotifications(signal), refetchInterval: 60_000 });
  const n = q.data?.unread ?? 0;
  return (
    <Link
      to="/notifications"
      aria-label={n ? `${label} (${n})` : label}
      className="relative grid size-11 place-items-center rounded-md text-ink hover:bg-surface-sunken"
    >
      <BellIcon aria-hidden className="size-5" />
      {n > 0 && (
        <span
          aria-hidden
          className="absolute right-1 top-1 grid min-w-5 place-items-center rounded-full bg-danger px-1 text-[11px] font-semibold text-on-danger"
        >
          {n > 9 ? "9+" : n}
        </span>
      )}
    </Link>
  );
}
