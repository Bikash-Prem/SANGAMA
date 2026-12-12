import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { getMe } from "../api/endpoints";
import { useSession } from "../auth/session";
import { cn } from "../lib/cn";

/** "name or login · role" of the signed-in person, as the server knows them. */
export function CurrentUser({ className }: { className?: string }) {
  const { t } = useTranslation();
  const provider = useSession((s) => s.provider);
  const me = useQuery({ queryKey: ["me", provider?.actorId], queryFn: ({ signal }) => getMe(signal), enabled: !!provider });
  if (!provider) return null;
  const role = t(`common.role.${provider.role}`);
  return (
    <span data-testid="current-user" className={cn("block max-w-[16rem] truncate text-sm text-ink-muted", className)}>
      {me.data?.display ? `${me.data.display} · ${role}` : role}
    </span>
  );
}
