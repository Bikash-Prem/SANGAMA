import { Compass } from "lucide-react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { EmptyState } from "../../components/EmptyState";
import { Wordmark } from "../../components/Wordmark";

export default function NotFound() {
  const { t } = useTranslation();
  return (
    <div className="min-h-dvh">
      <header className="mx-auto flex h-16 max-w-5xl items-center px-4 sm:px-6">
        <Wordmark />
      </header>
      <main id="main" tabIndex={-1} className="py-16">
        <EmptyState
          icon={<Compass aria-hidden />}
          title={<span className="font-display text-h2">{t("common.notFoundTitle")}</span>}
          body={t("common.notFoundBody")}
          action={
            <Link
              to="/"
              className="inline-flex h-11 items-center rounded-md bg-brand px-4 font-semibold text-on-brand hover:bg-brand-hover"
            >
              {t("common.home")}
            </Link>
          }
        />
      </main>
    </div>
  );
}
