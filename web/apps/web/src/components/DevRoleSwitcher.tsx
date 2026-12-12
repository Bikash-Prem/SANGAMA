import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { DEV_ACTORS, DEV_AUTH_ENABLED, DevAuthProvider, ROLES, homeFor, session, useSession, type Role } from "../auth/session";
import * as Sel from "@radix-ui/react-select";
import { ChevronsUpDown, Check } from "lucide-react";

/** Development only (VITE_ENABLE_DEV_AUTH=true). The API refuses dev headers in production. */
export function DevRoleSwitcher() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const provider = useSession((s) => s.provider);
  if (!DEV_AUTH_ENABLED || (provider && provider.kind !== "dev")) return null;
  return (
    <Sel.Root
      value={provider?.role ?? ""}
      onValueChange={(r) => {
        session.getState().signIn(new DevAuthProvider(r as Role, DEV_ACTORS[r as Role]));
        nav(homeFor(r as Role));
      }}
    >
      <Sel.Trigger
        aria-label={t("common.devRole")}
        className="inline-flex h-11 items-center gap-2 rounded-md border border-dashed border-line-strong px-3 text-sm text-ink hover:bg-surface-sunken"
      >
        <span className="text-xs text-ink-muted">{t("common.devRole")}</span>
        <Sel.Value placeholder="—" />
        <ChevronsUpDown aria-hidden className="size-4 text-ink-muted" />
      </Sel.Trigger>
      <Sel.Portal>
        <Sel.Content position="popper" sideOffset={4} className="z-50 rounded-md border border-line bg-surface-raised p-1 shadow-md">
          <Sel.Viewport>
            {ROLES.map((r) => (
              <Sel.Item
                key={r}
                value={r}
                className="flex h-10 cursor-pointer items-center justify-between gap-6 rounded-sm px-3 text-sm text-ink outline-none data-[highlighted]:bg-surface-sunken data-[state=checked]:bg-brand-soft"
              >
                <Sel.ItemText>{t(`common.role.${r}`)}</Sel.ItemText>
                <Sel.ItemIndicator>
                  <Check aria-hidden className="size-4 text-brand" />
                </Sel.ItemIndicator>
              </Sel.Item>
            ))}
          </Sel.Viewport>
          <p className="max-w-[220px] px-3 pt-2 pb-1 text-xs text-ink-muted">{t("common.devRoleHint")}</p>
        </Sel.Content>
      </Sel.Portal>
    </Sel.Root>
  );
}
