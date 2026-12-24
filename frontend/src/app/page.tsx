"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  Clock,
  FileText,
  RefreshCw,
  Search,
  ShieldAlert,
  UserCheck,
  Users,
} from "lucide-react";
import { api, type DashboardOverview, type HealthStatus, formatDateTime } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function OverviewPage() {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const [ovRes, hlRes] = await Promise.allSettled([api.overview(), api.health()]);
      if (hlRes.status === "fulfilled") {
        setHealth(hlRes.value);
      }
      if (ovRes.status === "fulfilled") {
        setData(ovRes.value);
        setError(null);
      } else {
        setError(
          ovRes.reason instanceof Error
            ? ovRes.reason.message
            : "Failed to load dashboard overview (is PostgreSQL running?)"
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard overview");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    const timer = setInterval(load, 8000);
    return () => clearInterval(timer);
  }, [load]);

  const metrics = data
    ? [
        { label: "Total Searches", value: data.total_searches, icon: Search, tone: "text-slate-700 bg-slate-100" },
        { label: "Completed Jobs", value: data.completed_searches, icon: CheckCircle2, tone: "text-emerald-700 bg-emerald-50" },
        { label: "Pending Jobs", value: data.pending_searches, icon: Clock, tone: "text-slate-600 bg-slate-100" },
        { label: "Processing Jobs", value: data.processing_searches ?? 0, icon: RefreshCw, tone: "text-sky-700 bg-sky-50" },
        { label: "Failed Jobs", value: data.failed_searches, icon: AlertCircle, tone: "text-rose-700 bg-rose-50" },
        { label: "Awaiting Verification", value: data.waiting_verification_searches, icon: ShieldAlert, tone: "text-amber-700 bg-amber-50" },
        { label: "Projects Collected", value: data.total_projects, icon: Building2, tone: "text-brand-700 bg-brand-50" },
        { label: "Promoters Stored", value: data.total_promoters, icon: Users, tone: "text-indigo-700 bg-indigo-50" },
        { label: "Agents Stored", value: data.total_agents, icon: UserCheck, tone: "text-teal-700 bg-teal-50" },
        { label: "Documents Downloaded", value: data.total_documents_downloaded, icon: FileText, tone: "text-emerald-700 bg-emerald-50" },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Overview</h1>
          <p className="mt-1 text-sm text-slate-500">
            Monitor MahaRERA automation jobs, extracted public records, and downloaded documents.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={load}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
          <Link
            href="/search"
            className="inline-flex items-center gap-2 rounded-lg bg-brand-700 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-brand-800"
          >
            <Search className="h-4 w-4" />
            New Search
          </Link>
        </div>
      </div>

      {health && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600 shadow-sm">
          <span className="font-semibold text-slate-800">System Health:</span>
          <span className={health.database_connected ? "text-emerald-700" : "text-rose-700"}>
            Database: {health.database_connected ? "Connected" : "Disconnected"}
          </span>
          <span className="text-slate-300">|</span>
          <span className={health.playwright_available ? "text-emerald-700" : "text-amber-700"}>
            Playwright: {health.playwright_available ? "Available" : "Missing"}
          </span>
          {health.database_error && (
            <span className="truncate text-rose-600">({health.database_error})</span>
          )}
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading && !data ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="h-24 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {metrics.map(({ label, value, icon: Icon, tone }) => (
            <div
              key={label}
              className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div>
                <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
                <p className="mt-2 text-2xl font-semibold text-slate-900">{value}</p>
              </div>
              <div className={`flex h-11 w-11 items-center justify-center rounded-lg ${tone}`}>
                <Icon className="h-5 w-5" />
              </div>
            </div>
          ))}
        </div>
      )}

      <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <h2 className="text-base font-semibold text-slate-900">Recent Automation Activity</h2>
          <Link href="/history" className="text-xs font-medium text-brand-700 hover:underline">
            View all history
          </Link>
        </div>
        {!data || data.recent_jobs.length === 0 ? (
          <div className="px-5 py-10 text-center text-sm text-slate-500">
            No automation jobs run yet. Start by launching a{" "}
            <Link href="/search" className="font-medium text-brand-700 hover:underline">
              MahaRERA search
            </Link>
            .
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3">Category</th>
                  <th className="px-5 py-3">Query</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Records</th>
                  <th className="px-5 py-3">Docs</th>
                  <th className="px-5 py-3">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_jobs.map((job) => {
                  const sr = job.search_request;
                  const summary =
                    sr?.project_name ||
                    sr?.registration_number ||
                    sr?.promoter_name ||
                    sr?.agent_name ||
                    sr?.district ||
                    "All records";
                  return (
                    <tr key={job.id} className="hover:bg-slate-50">
                      <td className="px-5 py-3 font-medium text-slate-800">{sr?.category || "—"}</td>
                      <td className="px-5 py-3 text-slate-600">{summary}</td>
                      <td className="px-5 py-3">
                        <StatusBadge status={job.status} />
                      </td>
                      <td className="px-5 py-3 text-slate-700">{job.records_extracted}</td>
                      <td className="px-5 py-3 text-slate-700">{job.documents_downloaded}</td>
                      <td className="px-5 py-3 text-slate-500">{formatDateTime(job.created_at)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
