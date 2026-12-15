import { Navigate, Route, Routes } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { AppShell, type NavItem } from "../../components/AppShell";
import { Audit } from "./Audit";
import { Clusters } from "./Clusters";
import { Crafts } from "./Crafts";
import { Fees } from "./Fees";
import { Privacy } from "./Privacy";

export default function Admin() {
  const { t } = useTranslation();
  const nav: NavItem[] = [
    { to: "/admin", label: t("admin.nav.clusters"), end: true },
    { to: "/admin/crafts", label: t("admin.nav.crafts") },
    { to: "/admin/fees", label: t("admin.nav.fees") },
    { to: "/admin/privacy", label: t("admin.nav.privacy") },
    { to: "/sell", label: t("admin.nav.products") },
    { to: "/admin/sellers", label: t("admin.nav.sellers") },
    { to: "/admin/audit", label: t("admin.nav.audit") },
  ];
  return (
    <AppShell nav={nav}>
      <Routes>
        <Route index element={<Clusters />} />
        <Route path="crafts" element={<Crafts />} />
        <Route path="fees" element={<Fees />} />
        <Route path="privacy" element={<Privacy />} />
        <Route path="audit" element={<Audit />} />
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Routes>
    </AppShell>
  );
}
