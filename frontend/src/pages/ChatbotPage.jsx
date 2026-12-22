import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Bot,
  MessageSquarePlus,
  Send,
  Sparkles,
  Ticket,
  Trash2,
  User,
} from "lucide-react";
import Layout from "../components/Layout";
import TicketModal from "../components/TicketModal";
import api, { getErrorMessage } from "../api/client";
import { formatDate, QUICK_IT_PROMPTS } from "../utils/format";

/** Lightweight safe formatter for **bold**, `code`, and line breaks without extra packages. */
function FormattedMessage({ text }) {
  const lines = text.split("\n");
  return (
    <div className="space-y-1.5 text-sm leading-relaxed">
      {lines.map((line, i) => {
        if (!line.trim()) return <div key={i} className="h-1" />;
        if (line.trim() === "---") return <hr key={i} className="my-2 border-slate-200" />;

        const parts = line.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
        return (
          <p key={i}>
            {parts.map((part, idx) => {
              if (part.startsWith("**") && part.endsWith("**")) {
                return (
                  <strong key={idx} className="font-semibold text-slate-900">
                    {part.slice(2, -2)}
                  </strong>
                );
              }
              if (part.startsWith("`") && part.endsWith("`")) {
                return (
                  <code
                    key={idx}
                    className="rounded bg-slate-200/70 px-1.5 py-0.5 font-mono text-xs text-slate-800"
                  >
                    {part.slice(1, -1)}
                  </code>
                );
              }
              return <span key={idx}>{part}</span>;
            })}
          </p>
        );
      })}
    </div>
  );
}

export default function ChatbotPage() {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [ticketModalOpen, setTicketModalOpen] = useState(false);
  const [escalationDraft, setEscalationDraft] = useState(null);
  const bottomRef = useRef(null);

  const loadSessions = async () => {
    try {
      const res = await api.get("/api/chat/sessions");
      setSessions(res.data);
    } catch {
      // Non-blocking error for sidebar refresh
    }
  };

  useEffect(() => {
    loadSessions();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const openSession = async (sessionId) => {
    setError("");
    try {
      const res = await api.get(`/api/chat/sessions/${sessionId}`);
      setActiveSessionId(res.data.id);
      setMessages(res.data.messages);
    } catch (err) {
      setError(getErrorMessage(err, "Unable to load chat session."));
    }
  };

  const startNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setInput("");
    setError("");
  };

  const deleteSession = async (e, sessionId) => {
    e.stopPropagation();
    try {
      await api.delete(`/api/chat/sessions/${sessionId}`);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSessionId === sessionId) {
        startNewChat();
      }
    } catch (err) {
      setError(getErrorMessage(err, "Could not delete chat session."));
    }
  };

  const handleSend = async (customText = null) => {
    const text = (customText ?? input).trim();
    if (!text || sending) return;

    setError("");
    setInput("");
    setSending(true);

    const optimisticMsg = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: text,
    };
    setMessages((prev) => [...prev, optimisticMsg]);

    try {
      const res = await api.post("/api/chat/message", {
        message: text,
        session_id: activeSessionId,
      });

      setActiveSessionId(res.data.session_id);
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticMsg.id),
        res.data.user_message,
        res.data.assistant_message,
      ]);
      loadSessions();
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticMsg.id));
      setInput(text);
      setError(getErrorMessage(err, "Failed to reach the AI assistant."));
    } finally {
      setSending(false);
    }
  };

  const openEscalationModal = (assistantMsg) => {
    const userSummary = messages
      .filter((m) => m.role === "user")
      .map((m) => `- ${m.content}`)
      .join("\n");

    setEscalationDraft({
      title: assistantMsg.suggested_title || "Escalated IT support request",
      category: assistantMsg.suggested_category || "Other",
      priority: assistantMsg.suggested_priority || "Medium",
      description: `Escalated from NexDesk AI chat session.\n\nUser issue summary:\n${userSummary}`,
      chat_session_id: activeSessionId,
    });
    setTicketModalOpen(true);
  };

  return (
    <Layout
      title="AI IT Helpdesk Assistant"
      subtitle="Describe your IT problem for instant troubleshooting — escalate to a ticket anytime"
    >
      <div className="grid h-[calc(100vh-145px)] min-h-[540px] grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Session History Sidebar */}
        <aside className="hidden flex-col rounded-2xl border border-slate-200 bg-white shadow-card lg:col-span-3 lg:flex">
          <div className="border-b border-slate-100 p-4">
            <button
              onClick={startNewChat}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3.5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
            >
              <MessageSquarePlus className="h-4 w-4" /> New Chat
            </button>
          </div>
          <div className="flex-1 space-y-1 overflow-y-auto p-3">
            {sessions.length === 0 ? (
              <p className="px-2 py-8 text-center text-xs text-slate-400">
                Your troubleshooting conversations will appear here.
              </p>
            ) : (
              sessions.map((s) => (
                <div
                  key={s.id}
                  onClick={() => openSession(s.id)}
                  className={`group flex cursor-pointer items-center justify-between rounded-xl px-3 py-2.5 text-sm transition ${
                    activeSessionId === s.id
                      ? "bg-indigo-50 text-indigo-800"
                      : "text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  <div className="min-w-0">
                    <p className="truncate font-medium">{s.title}</p>
                    <p className="text-[11px] text-slate-400">
                      {s.message_count} msgs · {formatDate(s.updated_at)}
                    </p>
                  </div>
                  <button
                    onClick={(e) => deleteSession(e, s.id)}
                    className="ml-2 hidden rounded-lg p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 group-hover:block"
                    title="Delete chat"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </aside>

        {/* Main Chat Panel */}
        <section className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card lg:col-span-9">
          {/* Chat Header */}
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                <Bot className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-bold text-slate-900">NexDesk AI Assistant</p>
                <p className="text-xs text-slate-500">
                  Wi-Fi · VPN · Laptop · Software · Printers · Email · Accounts
                </p>
              </div>
            </div>
            {activeSessionId && (
              <button
                onClick={() =>
                  openEscalationModal({
                    suggested_title: "IT Helpdesk Support Request",
                    suggested_category: "Other",
                    suggested_priority: "Medium",
                  })
                }
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700"
              >
                <Ticket className="h-3.5 w-3.5" /> Create Ticket
              </button>
            )}
          </div>

          {/* Messages */}
          <div className="flex-1 space-y-5 overflow-y-auto px-5 py-5">
            {messages.length === 0 ? (
              <div className="mx-auto flex h-full max-w-2xl flex-col items-center justify-center text-center">
                <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
                  <Sparkles className="h-7 w-7" />
                </div>
                <h3 className="text-xl font-bold text-slate-900">How can I help fix your IT issue?</h3>
                <p className="mt-1.5 text-sm text-slate-500">
                  Choose a common issue below or describe your problem in your own words.
                </p>
                <div className="mt-6 grid w-full grid-cols-1 gap-2.5 sm:grid-cols-2">
                  {QUICK_IT_PROMPTS.map((item) => (
                    <button
                      key={item.label}
                      onClick={() => handleSend(item.prompt)}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 text-left transition hover:border-indigo-300 hover:bg-indigo-50/60"
                    >
                      <p className="text-sm font-semibold text-slate-800">{item.label}</p>
                      <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">{item.prompt}</p>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => {
                const isUser = msg.role === "user";
                return (
                  <div key={msg.id} className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}>
                    {!isUser && (
                      <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white">
                        <Bot className="h-4 w-4" />
                      </div>
                    )}
                    <div className={`max-w-[82%] space-y-2 ${isUser ? "items-end" : "items-start"}`}>
                      <div
                        className={`rounded-2xl px-4 py-3 ${
                          isUser
                            ? "rounded-tr-sm bg-indigo-600 text-white"
                            : "rounded-tl-sm border border-slate-200 bg-slate-50 text-slate-700"
                        }`}
                      >
                        {isUser ? (
                          <p className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</p>
                        ) : (
                          <FormattedMessage text={msg.content} />
                        )}
                      </div>

                      {!isUser && msg.ai_mode && (
                        <div className="flex items-center gap-2 px-1">
                          <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                            <Sparkles className="h-2.5 w-2.5" />
                            {msg.ai_mode === "groq" ? "Groq Llama AI" : "Offline Helpdesk Guide"}
                          </span>
                          {msg.suggested_category && (
                            <span className="text-[11px] text-slate-400">
                              Category: {msg.suggested_category}
                            </span>
                          )}
                        </div>
                      )}

                      {!isUser && msg.should_escalate && (
                        <div className="flex flex-col items-start justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50/80 p-3.5 sm:flex-row sm:items-center">
                          <div className="flex items-start gap-2.5">
                            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                            <div>
                              <p className="text-xs font-bold text-amber-900">
                                Still need help from IT Support?
                              </p>
                              <p className="text-xs text-amber-800/80">
                                Escalate this chat with pre-filled details ({msg.suggested_category} ·{" "}
                                {msg.suggested_priority} priority).
                              </p>
                            </div>
                          </div>
                          <button
                            onClick={() => openEscalationModal(msg)}
                            className="shrink-0 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-amber-700"
                          >
                            Create Support Ticket
                          </button>
                        </div>
                      )}
                    </div>
                    {isUser && (
                      <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-700">
                        <User className="h-4 w-4" />
                      </div>
                    )}
                  </div>
                );
              })
            )}

            {sending && (
              <div className="flex items-center gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 text-white">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-500">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-400" />
                    <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-500 [animation-delay:120ms]" />
                    <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-600 [animation-delay:240ms]" />
                    Analyzing issue...
                  </span>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {error && (
            <div className="mx-5 mb-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs text-rose-700">
              {error}
            </div>
          )}

          {/* Composer */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="border-t border-slate-100 bg-slate-50/50 p-4"
          >
            <div className="flex items-center gap-2.5">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={sending}
                placeholder="Describe your IT issue (e.g., 'My VPN disconnects after MFA')..."
                className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:bg-slate-100"
              />
              <button
                type="submit"
                disabled={sending || !input.trim()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                <span className="hidden sm:inline">Send</span>
              </button>
            </div>
            <p className="mt-2 text-[11px] text-slate-400">
              Security reminder: Never share passwords, OTPs, or MFA codes with the chatbot.
            </p>
          </form>
        </section>
      </div>

      <TicketModal
        open={ticketModalOpen}
        onClose={() => setTicketModalOpen(false)}
        initialData={escalationDraft}
        onCreated={(created) => navigate(`/tickets/${created.id}`)}
      />
    </Layout>
  );
}
