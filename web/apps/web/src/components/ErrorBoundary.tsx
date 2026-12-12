import { Component, type ReactNode } from "react";
import { useLocation } from "react-router-dom";
import i18n from "../i18n";
import { ErrorState } from "./EmptyState";

/** A page's code did not download (offline, or replaced by a deploy). Browsers word this differently. */
const LOAD_FAILED = /dynamically imported module|module script failed|unable to preload/i;

/** Last line of defence: a render error shows a designed error state instead of a blank page. */
export class ErrorBoundary extends Component<{ children: ReactNode; resetKey?: string }, { error: Error | null }> {
  override state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  /** Going to another page (including Back) leaves the broken one behind. */
  override componentDidUpdate(prev: { resetKey?: string }) {
    if (this.state.error && prev.resetKey !== this.props.resetKey) this.setState({ error: null });
  }
  override render() {
    const { error } = this.state;
    if (!error) return this.props.children;
    const shown = LOAD_FAILED.test(error.message) ? new Error(i18n.t("common.pageLoadFailed")) : error;
    return (
      <main id="main" tabIndex={-1} className="py-16">
        <h1 className="sr-only">{i18n.t("common.pageProblem")}</h1>
        <ErrorState error={shown} onRetry={() => location.reload()} title={i18n.t("common.pageProblem")} />
      </main>
    );
  }
}

export function RoutedErrorBoundary({ children }: { children: ReactNode }) {
  return <ErrorBoundary resetKey={useLocation().pathname}>{children}</ErrorBoundary>;
}
