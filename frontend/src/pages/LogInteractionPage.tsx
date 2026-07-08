/**
 * LogInteractionPage — the required split-screen: form left, AI chat right.
 * Stacks vertically on small screens.
 */
import { ChatPanel } from '../components/chat/ChatPanel';
import { InteractionForm } from '../components/interaction/InteractionForm';

export function LogInteractionPage() {
  return (
    <div className="grid h-full grid-rows-2 gap-4 p-4 lg:grid-cols-2 lg:grid-rows-1">
      <section className="min-h-0 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <InteractionForm />
      </section>
      <section className="min-h-0 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <ChatPanel />
      </section>
    </div>
  );
}
