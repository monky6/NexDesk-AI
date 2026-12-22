import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Search,
  Ticket,
  Users,
} from "lucide-react";
import Layout from "../components/Layout";
import StatsCard from "../components/StatsCard";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import api, { getErrorMessage } from "../api/client";
import { formatDate, TICKET_STATUSES } from "../utils/format";

function BarList({ items, barColor = "bg-indigo-600" }) {
  const max = Math.max(...items.map((i) => i.count), 1);
  return (
    <div className="space-y-3">
      {items.length === 0 ? (
        <p className="text-sm text-slate-400">No ticket data yet.</p>
      ) : (
        items.map((item) => (
          <div key={item.label}>
            <div className="mb-1 flex items-center justify-between text-xs font-medium">
              <span className="text-slate-700">{item.label}</span>
              <span className="font-semibold text-slate-900">{item.count}</span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className={`h-full rounded-full transition-all duration-300 ${barColor}`}
                style={{ width: `${Math.round((item.count / max) * 100)}%` }}
              />
            </div>
          </div>
        ))
      )}
    </div>
  );
}

export default function AdminDashboardPage() {
  const navigate = useNavigate();
  const [tab, setTab] = useState("overview"); // overview | tickets | users
  const [analytics, setAnalytics] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadOverview = useCallback(async () => {
    try {
      const [dashRes, ticketsRes, usersRes] = await Promise.all([
        api.get("/api/admin/dashboard"),
        api.get("/api/tickets"),
        api.get("/api/admin/users"),
      ]);
      setAnalytics(dashRes.data);
      setTickets(ticketsRes.data);
      setUsers(usersRes.data);
      setError("");
    } catch (err) {
      setError(getErrorMessage(err, "Failed to load admin analytics."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const handleQuickStatusChange = async (ticketId, newStatus) => {
    try {
      await api.patch(`/api/tickets/${ticketId}`, { status: newStatus });
      await loadOverview();
    } catch (err) {
      setError(getErrorMessage(err, "Failed to update ticket status."));
    }
  };

  const filteredTickets = tickets.filter((t) => {
    const matchesStatus = statusFilter === "All" || t.status === statusFilter;
    const term = search.trim().toLowerCase();
    const matchesSearch =
      !term ||
      t.title.toLowerCase().includes(term) ||
      t.ticket_number.toLowerCase().includes(term) ||
      t.creator_name.toLowerCase().includes(term);
    return matchesStatus && matchesSearch;
  });

  return (
    <Layout
      title="Admin Console"
      subtitle="Monitor IT helpdesk performance, manage all support tickets, and oversee employees"
    >
      {/* Tabs */}
      <div className="mb-6 flex flex-wrap gap-2">
        {[
          { id: "overview", label: "Analytics Overview" },
          { id: "tickets", label: `All Tickets (${tickets.length})` },
          { id: "users", label: `Users (${users.length})` },
        ].map((item) => (
          <button
            key={item.id}
            onClick={() => setTab(item.id)}
            className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${
              tab === item.id
                ? "bg-indigo-600 text-white shadow-sm"
                : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-slate-200/70" />
          ))}
        </div>
      ) : tab === "overview" ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <StatsCard title="Total Tickets" value={analytics.total_tickets} icon={Ticket} accent="indigo" />
            <StatsCard title="Open" value={analytics.open_tickets} icon={Clock} accent="blue" />
            <StatsCard title="In Progress" value={analytics.in_progress_tickets} icon={Clock} accent="amber" />
            <StatsCard
              title="Critical Active"
              value={analytics.critical_tickets}
              icon={AlertCircle}
              accent="rose"
            />
            <StatsCard
              title="Resolution Rate"
              value={`${analytics.resolution_rate}%`}
              subtitle={`${analytics.total_chat_sessions} AI chats`}
              icon={CheckCircle2}
              accent="emerald"
            />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
              <h3 className="mb-4 text-base font-bold text-slate-900">Tickets by Category</h3>
              <BarList items={analytics.tickets_by_category} barColor="bg-indigo-600" />
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-card">
              <h3 className="mb-4 text-base font-bold text-slate-900">Tickets by Priority</h3>
              <BarList items={analytics.tickets_by_priority} barColor="bg-blue-500" />
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white shadow-card">
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
              <h3 className="text-base font-bold text-slate-900">Latest Support Requests</h3>
              <button
                onClick={() => setTab("tickets")}
                className="text-xs font-semibold text-indigo-600 hover:underline"
              >
                Manage all tickets →
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50/80 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-5 py-3">Ticket</th>
                    <th className="px-5 py-3">Employee</th>
                    <th className="px-5 py-3">Priority</th>
                    <th className="px-5 py-3">Status</th>
                    <th className="px-5 py-3">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {analytics.recent_tickets.map((t) => (
                    <tr
                      key={t.id}
                      onClick={() => navigate(`/tickets/${t.id}`)}
                      className="cursor-pointer hover:bg-slate-50"
                    >
                      <td className="px-5 py-3">
                        <p className="text-xs font-semibold text-indigo-600">{t.ticket_number}</p>
                        <p className="font-medium text-slate-900">{t.title}</p>
                      </td>
                      <td className="px-5 py-3 text-slate-600">{t.creator_name}</td>
                      <td className="px-5 py-3">
                        <PriorityBadge priority={t.priority} />
                      </td>
                      <td className="px-5 py-3">
                        <StatusBadge status={t.status} />
                      </td>
                      <td className="px-5 py-3 text-slate-500">{formatDate(t.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : tab === "tickets" ? (
        <div className="space-y-4">
          <div className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-card sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search ticket ID, title, or employee name..."
                className="w-full rounded-xl border border-slate-300 py-2 pl-10 pr-4 text-sm"
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="All">All Statuses</option>
              {TICKET_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50/80 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-5 py-3.5">Ticket</th>
                    <th className="px-5 py-3.5">Employee</th>
                    <th className="px-5 py-3.5">Category</th>
                    <th className="px-5 py-3.5">Priority</th>
                    <th className="px-5 py-3.5">Quick Status</th>
                    <th className="px-5 py-3.5">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredTickets.map((t) => (
                    <tr key={t.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3.5">
                        <p className="text-xs font-semibold text-indigo-600">{t.ticket_number}</p>
                        <p className="font-medium text-slate-900">{t.title}</p>
                      </td>
                      <td className="px-5 py-3.5">
                        <p className="text-slate-800">{t.creator_name}</p>
                        <p className="text-xs text-slate-400">{t.creator_department}</p>
                      </td>
                      <td className="px-5 py-3.5 text-slate-600">{t.category}</td>
                      <td className="px-5 py-3.5">
                        <PriorityBadge priority={t.priority} />
                      </td>
                      <td className="px-5 py-3.5">
                        <select
                          value={t.status}
                          onChange={(e) => handleQuickStatusChange(t.id, e.target.value)}
                          className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium"
                        >
                          {TICKET_STATUSES.map((s) => (
                            <option key={s} value={s}>
                              {s}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="px-5 py-3.5">
                        <button
                          onClick={() => navigate(`/tickets/${t.id}`)}
                          className="text-xs font-semibold text-indigo-600 hover:underline"
                        >
                          Open →
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-card">
          <div className="flex items-center gap-2 border-b border-slate-100 px-6 py-4">
            <Users className="h-5 w-5 text-indigo-600" />
            <h3 className="text-base font-bold text-slate-900">Registered Users</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50/80 text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3.5">Name</th>
                  <th className="px-5 py-3.5">Department</th>
                  <th className="px-5 py-3.5">Role</th>
                  <th className="px-5 py-3.5">Tickets</th>
                  <th className="px-5 py-3.5">Joined</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5">
                      <p className="font-medium text-slate-900">{u.full_name}</p>
                      <p className="text-xs text-slate-400">{u.email}</p>
                    </td>
                    <td className="px-5 py-3.5 text-slate-600">{u.department}</td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                          u.role === "admin"
                            ? "bg-indigo-100 text-indigo-700"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {u.role}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-slate-600">
                      {u.ticket_count} total ({u.open_ticket_count} active)
                    </td>
                    <td className="px-5 py-3.5 text-slate-500">{formatDate(u.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </Layout>
  );
}
