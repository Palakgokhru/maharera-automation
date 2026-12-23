"use client";

import type { DownloadStatus, JobStatus } from "@/lib/api";

const STYLES: Record<string, string> = {
  COMPLETED: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  DOWNLOADED: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  Registered: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  PROCESSING: "bg-sky-50 text-sky-700 ring-sky-200",
  PENDING: "bg-slate-100 text-slate-700 ring-slate-200",
  WAITING_FOR_VERIFICATION: "bg-amber-50 text-amber-800 ring-amber-300",
  SKIPPED: "bg-slate-100 text-slate-600 ring-slate-200",
  RESTRICTED: "bg-amber-50 text-amber-800 ring-amber-200",
  FAILED: "bg-rose-50 text-rose-700 ring-rose-200",
  CANCELLED: "bg-slate-100 text-slate-600 ring-slate-300",
  Revoked: "bg-rose-50 text-rose-700 ring-rose-200",
};

export function StatusBadge({ status }: { status?: JobStatus | DownloadStatus | string | null }) {
  const label = status || "Unknown";
  const cls = STYLES[label] || "bg-slate-100 text-slate-700 ring-slate-200";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${cls}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          label === "PROCESSING"
            ? "animate-pulse bg-sky-500"
            : label === "WAITING_FOR_VERIFICATION"
            ? "animate-pulse bg-amber-500"
            : label === "COMPLETED" || label === "DOWNLOADED" || label === "Registered"
            ? "bg-emerald-500"
            : label === "FAILED" || label === "Revoked"
            ? "bg-rose-500"
            : "bg-slate-400"
        }`}
      />
      {label.replace(/_/g, " ")}
    </span>
  );
}
