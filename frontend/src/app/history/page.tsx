"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { History } from "lucide-react";
import { api, formatDateTime, type JobDetail, type JobSummary } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function HistoryPage() {
  const [items, setItems] = useState<JobSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [selected, setSelected] = useState<JobDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listJobs({ status: statusFilter || undefined, page_size: 30 });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load search history");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    load();
  }, [load]);

  async function openJob(jobId: string) {
    try {
      const detail = await api.getJob(jobId);
      setSelected(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job logs");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Search History</h1>
          <p className="mt-1 text-sm text-slate-500">
            {total} automation job{total === 1 ? "" : "s"} recorded.
          </p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="PENDING">Pending</option>
          <option value="PROCESSING">Processing</option>
          <option value="WAITING_FOR_VERIFICATION">Waiting for Verification</option>
          <option value="COMPLETED">Completed</option>
          <option value="FAILED">Failed</option>
        </select>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-2">
          {loading ? (
            <div className="p-10 text-center text-sm text-slate-500">Loading history...</div>
          ) : items.length === 0 ? (
            <div className="p-12 text-center">
              <History className="mx-auto h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">No search jobs found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Parameters</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Records</th>
                    <th className="px-4 py-3">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((job) => {
                    const sr = job.search_request;
                    const label =
                      sr?.project_name ||
                      sr?.registration_number ||
                      sr?.promoter_name ||
                      sr?.agent_name ||
                      sr?.district ||
                      "All";
                    return (
                      <tr
                        key={job.id}
                        onClick={() => openJob(job.id)}
                        className="cursor-pointer hover:bg-slate-50"
                      >
                        <td className="px-4 py-3 font-medium text-slate-900">{sr?.category || "—"}</td>
                        <td className="px-4 py-3 text-slate-600">{label}</td>
                        <td className="px-4 py-3"><StatusBadge status={job.status} /></td>
                        <td className="px-4 py-3 text-slate-700">{job.records_extracted}</td>
                        <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-500">
                          {formatDateTime(job.created_at)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Job Logs</h2>
          {!selected ? (
            <p className="mt-3 text-sm text-slate-500">Select a job row to inspect its execution logs.</p>
          ) : (
            <div className="mt-3 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs text-slate-500">{selected.id.slice(0, 12)}...</span>
                <StatusBadge status={selected.status} />
              </div>
              {selected.error_message && (
                <div className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                  {selected.error_message}
                </div>
              )}
              <div className="max-h-72 space-y-1.5 overflow-y-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-slate-200">
                {selected.logs.map((l) => (
                  <div key={l.id}>
                    <span className="text-slate-400">[{l.stage}]</span> {l.message}
                  </div>
                ))}
              </div>
              <Link
                href={selected.search_request?.category === "AGENT" ? "/agents" : "/projects"}
                className="inline-block text-xs font-medium text-brand-700 hover:underline"
              >
                Browse stored records →
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
