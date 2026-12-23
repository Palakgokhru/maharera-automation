"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { History, RotateCcw, ShieldAlert, XCircle } from "lucide-react";
import { api, formatDateTime, type JobDetail, type JobSummary } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";

function formatDuration(seconds?: number | null): string {
  if (seconds === undefined || seconds === null) return "—";
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  const mins = Math.floor(seconds / 60);
  const rem = Math.round(seconds % 60);
  return `${mins}m ${rem}s`;
}

export default function HistoryPage() {
  const [items, setItems] = useState<JobSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [selected, setSelected] = useState<JobDetail | null>(null);
  const [captchaText, setCaptchaText] = useState("");
  const [actionBusy, setActionBusy] = useState(false);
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
      setCaptchaText("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job logs");
    }
  }

  async function handleCancel(jobId: string) {
    setActionBusy(true);
    try {
      await api.cancelJob(jobId);
      await load();
      await openJob(jobId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to cancel job");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleRetry(jobId: string) {
    setActionBusy(true);
    try {
      const res = await api.retryJob(jobId);
      await load();
      await openJob(res.job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to retry job");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleVerify(action: "submit" | "skip" | "cancel") {
    if (!selected) return;
    setActionBusy(true);
    try {
      await api.verifyJob(selected.id, {
        action,
        captcha_text: action === "submit" ? captchaText.trim() : undefined,
      });
      await load();
      await openJob(selected.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit verification");
    } finally {
      setActionBusy(false);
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
          <option value="CANCELLED">Cancelled</option>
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
                    <th className="px-3 py-3">Job ID</th>
                    <th className="px-3 py-3">Category</th>
                    <th className="px-3 py-3">Parameters</th>
                    <th className="px-3 py-3">Status</th>
                    <th className="px-3 py-3">Records</th>
                    <th className="px-3 py-3">Duration</th>
                    <th className="px-3 py-3">Created</th>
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
                        className={`cursor-pointer hover:bg-slate-50 ${selected?.id === job.id ? "bg-brand-50/50" : ""}`}
                      >
                        <td className="px-3 py-3 font-mono text-[11px] text-slate-500">{job.id.slice(0, 8)}</td>
                        <td className="px-3 py-3 font-medium text-slate-900">{sr?.category || "—"}</td>
                        <td className="px-3 py-3 text-slate-600">{label}</td>
                        <td className="px-3 py-3"><StatusBadge status={job.status} /></td>
                        <td className="px-3 py-3 text-slate-700">
                          {job.records_extracted}
                          {job.total_results_reported != null && (
                            <span className="text-xs text-slate-400"> / {job.total_results_reported}</span>
                          )}
                        </td>
                        <td className="px-3 py-3 text-xs text-slate-500">{formatDuration(job.duration_seconds)}</td>
                        <td className="whitespace-nowrap px-3 py-3 text-xs text-slate-500">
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
          <h2 className="text-base font-semibold text-slate-900">Job Detail & Logs</h2>
          {!selected ? (
            <p className="mt-3 text-sm text-slate-500">Select a job row to inspect its logs, retry/cancel, or complete verification.</p>
          ) : (
            <div className="mt-3 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs text-slate-500">{selected.id.slice(0, 12)}...</span>
                <StatusBadge status={selected.status} />
              </div>
              <div className="flex flex-wrap gap-2">
                {["PENDING", "PROCESSING", "WAITING_FOR_VERIFICATION"].includes(selected.status) && (
                  <button
                    disabled={actionBusy}
                    onClick={() => handleCancel(selected.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Cancel Job
                  </button>
                )}
                {["FAILED", "CANCELLED"].includes(selected.status) && (
                  <button
                    disabled={actionBusy}
                    onClick={() => handleRetry(selected.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-brand-200 bg-brand-50 px-2.5 py-1.5 text-xs font-medium text-brand-800 hover:bg-brand-100 disabled:opacity-50"
                  >
                    <RotateCcw className="h-3.5 w-3.5" /> Retry Job
                  </button>
                )}
              </div>

              {selected.status === "WAITING_FOR_VERIFICATION" && (
                <div className="space-y-2 rounded-lg border border-amber-300 bg-amber-50 p-3">
                  <div className="flex items-start gap-1.5 text-xs font-medium text-amber-900">
                    <ShieldAlert className="h-4 w-4 shrink-0 text-amber-700" />
                    <span>{selected.verification_reason || "Manual CAPTCHA required"}</span>
                  </div>
                  {selected.verification_screenshot_path && (
                    <img
                      src={api.verificationScreenshotUrl(selected.id)}
                      alt="Verification challenge screenshot"
                      className="w-full rounded border border-amber-200 bg-white"
                    />
                  )}
                  <input
                    value={captchaText}
                    onChange={(e) => setCaptchaText(e.target.value)}
                    placeholder="Enter CAPTCHA text"
                    className="w-full rounded border border-amber-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                  <div className="flex gap-2">
                    <button
                      disabled={actionBusy || !captchaText.trim()}
                      onClick={() => handleVerify("submit")}
                      className="flex-1 rounded bg-amber-700 px-2 py-1 text-xs font-medium text-white disabled:opacity-50"
                    >
                      Submit
                    </button>
                    <button
                      disabled={actionBusy}
                      onClick={() => handleVerify("skip")}
                      className="rounded border border-amber-400 bg-white px-2 py-1 text-xs font-medium text-amber-900"
                    >
                      Skip
                    </button>
                  </div>
                </div>
              )}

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
