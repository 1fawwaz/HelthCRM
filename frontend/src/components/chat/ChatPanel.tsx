/**
 * ChatPanel — right side of the split screen.
 *
 * Features:
 *  - message list with user/assistant bubbles,
 *  - typewriter "streaming" animation for new assistant replies,
 *  - animated typing indicator while the agent is working,
 *  - tool-call trace chips (which LangGraph tool ran),
 *  - AI confidence badge,
 *  - Enter-to-send, Shift+Enter for newline.
 */
import { useEffect, useRef, useState, type KeyboardEvent } from 'react';
import { useAppDispatch, useAppSelector } from '../../hooks/redux';
import { sendChatMessage, resetConversation } from '../../redux/slices/chatSlice';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import type { ChatMessage } from '../../types';

/** Typewriter effect for assistant messages flagged isTyping. */
function TypewriterText({ text }: { text: string }) {
  const [shown, setShown] = useState(0);

  useEffect(() => {
    setShown(0);
    if (!text) return;
    const interval = setInterval(() => {
      setShown((n) => {
        if (n >= text.length) {
          clearInterval(interval);
          return n;
        }
        return n + 3; // 3 chars per tick ≈ smooth streaming feel
      });
    }, 18);
    return () => clearInterval(interval);
  }, [text]);

  return <>{text.slice(0, shown)}</>;
}

function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 rounded-2xl rounded-bl-sm bg-slate-100 px-4 py-3 w-fit">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="h-2 w-2 animate-typing-dot rounded-full bg-slate-400"
          style={{ animationDelay: `${i * 0.2}s` }}
        />
      ))}
    </div>
  );
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user';
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} animate-fade-in-up`}>
      <div className={`max-w-[85%] ${isUser ? 'order-1' : ''}`}>
        <div
          className={`whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
            isUser
              ? 'rounded-br-sm bg-brand-600 text-white'
              : 'rounded-bl-sm bg-slate-100 text-slate-800'
          }`}
        >
          {message.isTyping ? <TypewriterText text={message.content} /> : message.content}
        </div>
        {!isUser && (message.toolsUsed?.length || message.confidence != null) && (
          <div className="mt-1.5 flex flex-wrap items-center gap-1.5 px-1">
            {message.toolsUsed?.map((t) => (
              <Badge key={t.tool_name} color="blue">
                🛠 {t.tool_name}
              </Badge>
            ))}
            {message.confidence != null && (
              <Badge color={message.confidence >= 0.8 ? 'green' : message.confidence >= 0.5 ? 'yellow' : 'red'}>
                Confidence {(message.confidence * 100).toFixed(0)}%
              </Badge>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

const SUGGESTIONS = [
  'Met Dr. Sharma today, discussed Cardiozen XR, left 5 samples, very positive. Follow up in 2 weeks.',
  "What did we discuss with Dr. Sharma last time?",
  'Give me sales insights for Dr. Anjali Sharma.',
];

export function ChatPanel() {
  const dispatch = useAppDispatch();
  const { messages, sending } = useAppSelector((s) => s.chat);
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages, sending]);

  const send = () => {
    const trimmed = input.trim();
    if (!trimmed || sending) return;
    setInput('');
    void dispatch(sendChatMessage(trimmed));
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
            AI
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900">AI Assistant</h2>
            <p className="text-xs text-slate-500">
              Powered by LangGraph · Groq gemma2-9b-it
            </p>
          </div>
        </div>
        <Button variant="ghost" onClick={() => dispatch(resetConversation())} title="New conversation">
          ⟳ New chat
        </Button>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto px-5 py-4">
        {messages.map((m) => (
          <MessageBubble key={m.id} message={m} />
        ))}
        {sending && <TypingIndicator />}
      </div>

      {/* Suggestions (only while conversation is fresh) */}
      {messages.length <= 1 && (
        <div className="flex flex-wrap gap-2 px-5 pb-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => setInput(s)}
              className="rounded-full border border-brand-200 bg-brand-50 px-3 py-1.5 text-left text-xs
                text-brand-700 hover:bg-brand-100 transition-colors"
            >
              {s.length > 64 ? `${s.slice(0, 64)}…` : s}
            </button>
          ))}
        </div>
      )}

      {/* Composer */}
      <div className="border-t border-slate-100 p-4">
        <div className="flex items-end gap-2">
          <textarea
            aria-label="Message the AI assistant"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            rows={2}
            placeholder='Describe an interaction, e.g. "Met Dr. Lee, discussed GlucoBalance…"'
            className="input-base resize-none"
            disabled={sending}
          />
          <Button onClick={send} loading={sending} disabled={!input.trim()}>
            Send
          </Button>
        </div>
        <p className="mt-1.5 text-[11px] text-slate-400">
          Enter to send · Shift+Enter for a new line · AI fills the form automatically
        </p>
      </div>
    </div>
  );
}
