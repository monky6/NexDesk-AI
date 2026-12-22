import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Clock,
  MessageSquare,
  Plus,
  Ticket,
} from "lucide-react";
import Layout from "../components/Layout";
import StatsCard from "../components/StatsCard";
import EmptyState from "../components/EmptyState";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import TicketModal from "../components/TicketModal";
import api, { getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { formatDate } from "../utils/format";

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);

  const loadDashboard = async () => {
    try {
      const res = await api.get("/api/auth/dashboard");
      setData(res.data);
      setError("");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to load dashboard summary."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  return (
    <Layout
      title={`Welcome back, ${user?.full_name?.split(" ")[0] || "there"}`}
      subtitle="Track your IT support requests or start troubleshooting with NexDesk AI"
    >
      {/* Hero Action Banner */}
      <div className="mb-6 flex flex-col justify-between gap-4 rounded-2xl bg-gradient-to-r from-indigo-600 to-blue-600 p-6 text-white shadow-lg shadow-indigo-600/15 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold tracking-tight">Having a technical issue right now?</h2>
          <p className="mt-1 text-sm text-indigo-100">
            Ask the NexDesk AI assistant for instant troubleshooting before waiting in queue.
          </p>
        </div>
        <div className="flex shrink-0 flex-wrap gap-3">
          <Link
            to="/chat"
            className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-indigo-700 shadow-sm transition hover:bg-indigo-50"
          >
            <Bot className="h-4 w-4" /> Chat with AI
          </Link>
          <button
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white backdrop-blur transition hover:bg-white/20"
          >
            <Plus className="h-4 w-4" /> Raise Ticket
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-slate-200/70" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatsCard title="My Tickets" value={data?.total_tickets ?? 0} icon={Ticket} accent="indigo" />
            <StatsCard title="Open" value={data?.open_tickets ?? 0} icon={Clock} accent="blue" />
            <StatsCard title="In Progress" value={data?.in_progress_tickets ?? 0} icon={MessageSquare} accent="amber" />
            <StatsCard title="Resolved" value={data?.resolved_tickets ?? 0} icon={CheckCircle2} accent="emerald" />
          </div>

          <section className="mt-8">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Recent Tickets</h3>
              <Link
                to="/tickets"
                className="inline-flex items-center gap-1 text-sm font-semibold text-indigo-600 hover:text-indigo-700"
              >
                View all <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            {!data?.recent_tickets?.length ? (
              <EmptyState
                icon={Ticket}
                title="No tickets yet"
                description="Start a chat with our AI Assistant or create a ticket whenever you need IT help."
                action={
                  <Link
                    to="/chat"
                    className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
                  >
                    <Bot className="h-4 w-4" /> Open AI Assistant
                  </Link>
                }
              />
            ) : (
              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-slate-100 bg-slate-50/80 text-xs font-semibold uppercase tracking-wide text-slate-500">
                      <tr>
                        <th className="px-5 py-3.5">Ticket</th>
                        <th className="px-5 py-3.5">Category</th>
                        <th className="px-5 py-3.5">Priority</th>
                        <th className="px-5 py-3.5">Status</th>
                        <th className="px-5 py-3.5">Created</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {data.recent_tickets.map((ticket) => (
                        <tr
                          key={ticket.id}
                          onClick={() => navigate(`/tickets/${ticket.id}`)}
                          className="cursor-pointer transition hover:bg-slate-50"
                        >
                          <td className="px-5 py-3.5">
                            <p className="text-xs font-semibold text-indigo-600">{ticket.ticket_number}</p>
                            <p className="font-medium text-slate-900">{ticket.title}</p>
                          </td>
                          <td className="px-5 py-3.5 text-slate-600">{ticket.category}</td>
                          <td className="px-5 py-3.5">
                            <PriorityBadge priority={ticket.priority} />
                          </td>
                          <td className="px-5 py-3.5">
                            <StatusBadge status={ticket.status} />
                          </td>
                          <td className="px-5 py-3.5 text-slate-500">{formatDate(ticket.created_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>
        </>
      )}

      <TicketModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={(created) => navigate(`/tickets/${created.id}`)}
      />
    </Layout>
  );
}
