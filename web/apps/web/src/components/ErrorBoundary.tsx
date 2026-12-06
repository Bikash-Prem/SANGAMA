import { Component, type ReactNode } from "react";
import { ErrorState } from "./EmptyState";

/** Last line of defence: a render error shows a designed error state instead of a blank page. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  override state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  override render() {
    if (this.state.error)
      return (
        <main id="main" tabIndex={-1} className="py-16">
          <ErrorState error={this.state.error} onRetry={() => location.reload()} title="This page hit a problem" />
        </main>
      );
    return this.props.children;
  }
}
