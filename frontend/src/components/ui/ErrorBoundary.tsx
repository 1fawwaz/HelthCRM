/**
 * ErrorBoundary — catches render-time exceptions anywhere in the tree and
 * shows a professional fallback instead of a white screen.
 *
 * Errors are logged via console.error (surfaced by any log collector) and
 * are never swallowed: the full error + component stack is reported.
 */
import { Component, type ErrorInfo, type ReactNode } from 'react';

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  error: Error | null;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Deliberately loud: never swallow exceptions silently.
    console.error('[ErrorBoundary] Uncaught render error:', error, info.componentStack);
  }

  private handleRefresh = () => {
    window.location.reload();
  };

  private handleHome = () => {
    // Hard navigation intentionally resets both the router and Redux state,
    // since either may be implicated in the crash.
    window.location.assign('/');
  };

  render() {
    const { error } = this.state;
    if (!error) return this.props.children;

    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
        <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-red-50 text-2xl">
            ⚠
          </div>
          <h1 className="mt-4 text-lg font-bold text-slate-900">Something went wrong</h1>
          <p className="mt-2 text-sm text-slate-500">
            The application hit an unexpected error. Your saved data is safe on the server.
          </p>
          <pre className="mt-4 max-h-28 overflow-auto rounded-lg bg-slate-50 p-3 text-left text-xs text-red-700">
            {error.message}
          </pre>
          <div className="mt-6 flex justify-center gap-3">
            <button
              onClick={this.handleRefresh}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-700"
            >
              Refresh page
            </button>
            <button
              onClick={this.handleHome}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Return home
            </button>
          </div>
        </div>
      </div>
    );
  }
}
