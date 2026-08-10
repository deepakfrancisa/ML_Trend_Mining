"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import api, { apiErrorMessage } from "@/lib/api";
import { useApiData } from "@/lib/useApiData";
import { PageHeader } from "@/components/ModulePage";
import { useToast } from "@/components/Toast";
import { DEFAULT_QUESTION_GROUPS } from "@/lib/defaultQuestions";
import { ChatMessage } from "@/lib/types";

export default function AssistantPage() {
  const { id } = useParams();
  const { data: history } = useApiData<ChatMessage[]>(`/api/assistant/chat/?analysis_id=${id}`);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const { show } = useToast();
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (history) setMessages(history);
  }, [history]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send(text: string) {
    if (!text.trim() || sending) return;
    setSending(true);
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: Date.now(), role: "user", content: text, is_dataset_derived: false, created_at: new Date().toISOString() },
    ]);
    try {
      const resp = await api.post<ChatMessage>("/api/assistant/chat/", { analysis_id: Number(id), message: text });
      setMessages((prev) => [...prev, resp.data]);
    } catch (err) {
      show(apiErrorMessage(err, "The AI assistant is unavailable."), "error");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col">
      <PageHeader
        title="AI Research Assistant"
        subtitle="Ask questions about your analysis. Grounded in your dataset's computed results — not raw paper text."
      />

      <div className="flex flex-1 gap-6 overflow-hidden">
        <div className="hidden w-64 shrink-0 overflow-y-auto lg:block">
          {DEFAULT_QUESTION_GROUPS.map((group) => (
            <div key={group.category} className="mb-4">
              <p className="mb-1 text-xs font-semibold uppercase text-slate-400">{group.category}</p>
              <div className="space-y-1">
                {group.questions.map((q) => (
                  <button
                    key={q}
                    onClick={() => send(q)}
                    className="block w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-left text-xs text-slate-600 hover:border-brand-400 hover:text-brand-800"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>

        <div className="card flex flex-1 flex-col overflow-hidden">
          <div className="flex-1 space-y-3 overflow-y-auto p-4">
            {messages.length === 0 && (
              <p className="text-sm text-slate-400">
                Ask a question, or pick one from the suggestions on the left to get started.
              </p>
            )}
            {messages.map((m) => (
              <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[80%] whitespace-pre-wrap rounded-lg px-3 py-2 text-sm ${
                    m.role === "user" ? "bg-brand-800 text-white" : "bg-slate-100 text-slate-800"
                  }`}
                >
                  {m.content}
                </div>
              </div>
            ))}
            {sending && <p className="text-xs text-slate-400">Thinking...</p>}
            <div ref={bottomRef} />
          </div>
          <form
            className="flex gap-2 border-t border-slate-200 p-3"
            onSubmit={(e) => {
              e.preventDefault();
              send(input);
            }}
          >
            <input
              className="input"
              placeholder="Ask about your analysis..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={sending}
            />
            <button className="btn-primary shrink-0" disabled={sending || !input.trim()}>
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
