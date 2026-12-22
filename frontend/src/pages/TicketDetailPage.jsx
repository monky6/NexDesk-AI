import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Lock,
  MessageSquare,
  Send,
  Trash2,
} from "lucide-react";
import Layout from "../components/Layout";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import api, { getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { formatDateTime, TICKET_PRIORITIES, TICKET_STATUSES } from "../utils/format";

export default function TicketDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { isAdmin } = useAuth();

  const [ticket, setTicket] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  // Comment state
  const [commentText, setCommentText] = useState("");
  const [isInternal, setIsInternal] = useState(false);
  const [postingComment, setPostingComment] = useState(false);

  // Admin update state
  const [statusValue, setStatusValue] = useState("Open");
  const [priorityValue, setPriorityValue] = useState("Medium");
  const [resolutionNote, setResolutionNote] = useState("");
  const [saving, setSaving] = useState(false);

  const loadTicket = useCallback(async () => {
    try {
      const res = await api.get(`/api/tickets/${id}`);
      setTicket(res.data);
      setStatusValue(res.data.status);
      setPriorityValue(res.data.priority);
      setResolutionNote(res.data.resolution_note || "");
      setError("");
    } catch (err) {
      setError(getErrorMessage(err, "Could not load ticket details."));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadTicket();
  }, [loadTicket]);

  const handleAdminSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSuccessMsg("");
    setError("");
    try {
      const res = await api.patch(`/api/tickets/${id}`, {
        status: statusValue,
        priority: priorityValue,
        resolution_note: resolutionNote || null,
      });
      setTicket(res.data);
      setSuccessMsg("Ticket updated successfully.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to update ticket."));
    } finally {
      setSaving(false);
    }
  };

  const handleCloseOwnTicket = async () => {
    try {
      const res = await api.patch(`/api/tickets/${id}`, { status: "Closed" });
      setTicket(res.data);
      setSuccessMsg("Ticket marked as closed.");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to close ticket."));
    }
  };

  const handleDelete = async () => {
    if (!window.confirm("Are you sure you want to permanently delete this ticket?")) return;
    try {
      await api.delete(`/api/tickets/${id}`);
      navigate(isAdmin ? "/admin" : "/tickets");
    } catch (err) {
      setError(getErrorMessage(err, "Could not delete ticket."));
    }
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!commentText.trim()) return;
    setPostingComment(true);
    setError("");
    try {
      await api.post(`/api/tickets/${id}/comments`, {
        content: commentText.trim(),
        is_internal: isAdmin ? isInternal : false,
      });
      setCommentText("");
      setIsInternal(false);
      await loadTicket();
    } catch (err) {
      setError(getErrorMessage(err, "Could not post comment."));
    } finally {
      setPostingComment(false);
    }
  };

  if (loading) {
    return (
      <Layout title="Ticket Details">
        <div className="h-64 animate-pulse rounded-2xl bg-slate-200/70" />
      </Layout>
    );
  }

  if (!ticket) {
    return (
      <Layout title="Ticket Not Found">
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-700">
          <p className="font-semibold">{error || "Ticket could not be found."}</p>
          <Link to="/tickets" className="mt-3 inline-flex items-center gap-1 text-sm font-semibold underline">
            <ArrowLeft className="h-4 w-4" /> Back to tickets
          </Link>
        </div>
      </Layout>
    );
  }

  return (
    <Layout
      title={`${ticket.ticket_number} · ${ticket.title}`}
      subtitle={`Opened by ${ticket.creator_name} (${ticket.creator_department}) on ${formatDateTime(ticket.created_at)}`}
    >
      <div className="mb-4 flex items-center justify-between">
        <Link
          to={isAdmin ? "/admin" : "/tickets"}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-indigo-600"
        >
          <ArrowLeft className="h-4 w-4" /> Back to list
        </Link>
        <div className="flex items-center gap-2">
          {!isAdmin && ticket.status !== "Closed" && (
            <button
              onClick={handleCloseOwnTicket}
              className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
            >
              <CheckCircle2 className="h-3.5 w-3.5" /> Mark Resolved / Close
            </button>
          )}
          <button
            onClick={handleDelete}
            className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
          >
            <Trash2 className="h-3.5 w-3.5" /> Delete
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}
      {successMsg && (
        <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          {successMsg}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Description + Comment Timeline */}
        <div className="space-y-6 lg:col-span-8">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
            <div className="mb-4 flex flex-wrap items-center gap-2.5">
              <StatusBadge status={ticket.status} />
              <PriorityBadge priority={ticket.priority} />
              <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">
                {ticket.category}
              </span>
            </div>
            <h2 className="text-lg font-bold text-slate-900">{ticket.title}</h2>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-slate-700">
              {ticket.description}
            </p>

            {ticket.resolution_note && (
              <div className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
                <p className="text-xs font-bold uppercase tracking-wide text-emerald-800">
                  Resolution Note
                </p>
                <p className="mt-1 text-sm text-emerald-900">{ticket.resolution_note}</p>
              </div>
            )}
          </div>

          {/* Comments */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
            <h3 className="mb-4 flex items-center gap-2 text-base font-bold text-slate-900">
              <MessageSquare className="h-5 w-5 text-indigo-600" />
              Activity &amp; Updates ({ticket.comments?.length || 0})
            </h3>

            <div className="space-y-4">
              {!ticket.comments?.length ? (
                <p className="text-sm text-slate-400">No comments yet. Add an update below.</p>
              ) : (
                ticket.comments.map((comment) => (
                  <div
                    key={comment.id}
                    className={`rounded-xl border p-4 ${
                      comment.is_internal
                        ? "border-amber-200 bg-amber-50/60"
                        : comment.author_role === "admin"
                        ? "border-indigo-100 bg-indigo-50/50"
                        : "border-slate-200 bg-slate-50/70"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-slate-900">
                          {comment.author_name}
                        </span>
                        <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-500 ring-1 ring-slate-200">
                          {comment.author_role === "admin" ? "IT Admin" : "Employee"}
                        </span>
                        {comment.is_internal && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                            <Lock className="h-2.5 w-2.5" /> Internal Note
                          </span>
                        )}
                      </div>
                      <span className="text-xs text-slate-400">{formatDateTime(comment.created_at)}</span>
                    </div>
                    <p className="mt-2 whitespace-pre-wrap text-sm text-slate-700">
                      {comment.content}
                    </p>
                  </div>
                ))
              )}
            </div>

            <form onSubmit={handleAddComment} className="mt-5 space-y-3 border-t border-slate-100 pt-5">
              <textarea
                rows={3}
                required
                value={commentText}
                onChange={(e) => setCommentText(e.target.value)}
                placeholder="Write a reply or troubleshooting update..."
                className="w-full resize-none rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
              />
              <div className="flex flex-wrap items-center justify-between gap-3">
                {isAdmin ? (
                  <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-600">
                    <input
                      type="checkbox"
                      checked={isInternal}
                      onChange={(e) => setIsInternal(e.target.checked)}
                      className="rounded border-slate-300 text-amber-600 focus:ring-amber-500"
                    />
                    Mark as internal IT note (hidden from employee)
                  </label>
                ) : (
                  <span />
                )}
                <button
                  type="submit"
                  disabled={postingComment || !commentText.trim()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  <Send className="h-4 w-4" />
                  {postingComment ? "Posting..." : "Post Comment"}
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* Right: Metadata & Admin Management Panel */}
        <div className="space-y-6 lg:col-span-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
            <h3 className="mb-3 text-xs font-bold uppercase tracking-wide text-slate-400">
              Ticket Metadata
            </h3>
            <dl className="space-y-3 text-sm">
              <div className="flex justify-between">
                <dt className="text-slate-500">Ticket ID</dt>
                <dd className="font-semibold text-indigo-600">{ticket.ticket_number}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Reporter</dt>
                <dd className="font-medium text-slate-900">{ticket.creator_name}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Email</dt>
                <dd className="truncate font-medium text-slate-700">{ticket.creator_email}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Department</dt>
                <dd className="font-medium text-slate-900">{ticket.creator_department}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Last Updated</dt>
                <dd className="text-slate-700">{formatDateTime(ticket.updated_at)}</dd>
              </div>
            </dl>
          </div>

          {isAdmin && (
            <form
              onSubmit={handleAdminSave}
              className="space-y-4 rounded-2xl border border-indigo-200 bg-indigo-50/40 p-5 shadow-card"
            >
              <h3 className="text-sm font-bold text-slate-900">Admin Ticket Controls</h3>

              <div>
                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Status
                </label>
                <select
                  value={statusValue}
                  onChange={(e) => setStatusValue(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {TICKET_STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Priority
                </label>
                <select
                  value={priorityValue}
                  onChange={(e) => setPriorityValue(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {TICKET_PRIORITIES.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Resolution Note
                </label>
                <textarea
                  rows={4}
                  value={resolutionNote}
                  onChange={(e) => setResolutionNote(e.target.value)}
                  placeholder="Summarize the fix provided..."
                  className="w-full resize-none rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                />
              </div>

              <button
                type="submit"
                disabled={saving}
                className="w-full rounded-xl bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                {saving ? "Saving Changes..." : "Update Ticket"}
              </button>
            </form>
          )}
        </div>
      </div>
    </Layout>
  );
}
