"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, Loader2, Search, ShieldAlert } from "lucide-react";
import {
  api,
  formatDateTime,
  MAHARASHTRA_DISTRICTS,
  type JobDetail,
  type SearchCategory,
} from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function SearchPage() {
  const [category, setCategory] = useState<SearchCategory>("PROJECT");
  const [projectName, setProjectName] = useState("");
  const [registrationNumber, setRegistrationNumber] = useState("");
  const [promoterName, setPromoterName] = useState("");
  const [agentName, setAgentName] = useState("");
  const [agentRegNo, setAgentRegNo] = useState("");
  const [district, setDistrict] = useState("");
  const [pincode, setPincode] = useState("");
  const [projectType, setProjectType] = useState("Registered Projects");
  const [completionDate, setCompletionDate] = useState("");
  const [maxPages, setMaxPages] = useState(1);
  const [fetchDetails, setFetchDetails] = useState(false);
  const [downloadDocuments, setDownloadDocuments] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [jobDetail, setJobDetail] = useState<JobDetail | null>(null);
  const [captchaText, setCaptchaText] = useState("");
  const [verifying, setVerifying] = useState(false);

  useEffect(() => {
    if (!activeJobId) return;
    let cancelled = false;
    const poll = async () => {
      try {
        const detail = await api.getJob(activeJobId);
        if (!cancelled) setJobDetail(detail);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to poll job status");
      }
    };
    poll();
    const interval = setInterval(async () => {
      const detail = await api.getJob(activeJobId).catch(() => null);
      if (detail && !cancelled) {
        setJobDetail(detail);
        if (detail.status === "COMPLETED" || detail.status === "FAILED" || detail.status === "CANCELLED") {
          clearInterval(interval);
        }
      }
    }, 2500);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [activeJobId]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (pincode && !/^\d{5,6}$/.test(pincode.trim())) {
      setError("Pincode must be a 5 or 6 digit number.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await api.createSearch({
        category,
        project_name: category === "PROJECT" ? projectName || undefined : undefined,
        registration_number:
          category !== "AGENT" ? registrationNumber || undefined : undefined,
        promoter_name: category === "PROMOTER" ? promoterName || undefined : undefined,
        agent_name: category === "AGENT" ? agentName || undefined : undefined,
        agent_registration_number:
          category === "AGENT" ? agentRegNo || undefined : undefined,
        state: "MAHARASHTRA",
        district: district || undefined,
        pincode: pincode.trim() || undefined,
        project_type: category === "PROJECT" ? projectType : undefined,
        completion_date: category === "PROJECT" ? completionDate || undefined : undefined,
        max_pages: maxPages,
        fetch_details: fetchDetails,
        download_documents: downloadDocuments,
      });
      setActiveJobId(res.job_id);
      setJobDetail(null);
      setCaptchaText("");
      setNotice(`Job ${res.job_id.slice(0, 8)} queued successfully.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit search job");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCancelJob() {
    if (!activeJobId) return;
    setVerifying(true);
    try {
      await api.cancelJob(activeJobId);
      setJobDetail(await api.getJob(activeJobId));
      setNotice("Job cancellation requested.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to cancel job");
    } finally {
      setVerifying(false);
    }
  }

  async function handleRetryJob() {
    if (!activeJobId) return;
    setVerifying(true);
    try {
      const res = await api.retryJob(activeJobId);
      setActiveJobId(res.job_id);
      setNotice(`Retry job ${res.job_id.slice(0, 8)} queued.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to retry job");
    } finally {
      setVerifying(false);
    }
  }

  async function handleVerify(action: "submit" | "skip" | "cancel") {
    if (!activeJobId) return;
    setVerifying(true);
    setError(null);
    try {
      await api.verifyJob(activeJobId, {
        action,
        captcha_text: action === "submit" ? captchaText.trim() : undefined,
      });
      setCaptchaText("");
      const updated = await api.getJob(activeJobId);
      setJobDetail(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification submission failed");
    } finally {
      setVerifying(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">New MahaRERA Search</h1>
        <p className="mt-1 text-sm text-slate-500">
          Launches a headless Playwright job against official public MahaRERA search pages and
          persists extracted records into PostgreSQL.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        <form
          onSubmit={handleSubmit}
          className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-3"
        >
          <div>
            <label className="mb-2 block text-xs font-semibold uppercase tracking-wide text-slate-500">
              Search Category
            </label>
            <div className="grid grid-cols-3 gap-2">
              {(["PROJECT", "PROMOTER", "AGENT"] as SearchCategory[]).map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategory(cat)}
                  className={`rounded-lg border px-3 py-2 text-sm font-medium transition ${
                    category === cat
                      ? "border-brand-600 bg-brand-50 text-brand-800"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  {cat === "PROJECT" ? "Projects" : cat === "PROMOTER" ? "Promoters" : "Agents"}
                </button>
              ))}
            </div>
          </div>

          {category === "PROJECT" && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">Project Name</label>
                <input
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="e.g. Lodha"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  MahaRERA Reg. Number
                </label>
                <input
                  value={registrationNumber}
                  onChange={(e) => setRegistrationNumber(e.target.value)}
                  placeholder="e.g. P52100011522"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">Project List</label>
                <select
                  value={projectType}
                  onChange={(e) => setProjectType(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                >
                  <option value="Registered Projects">Registered Projects</option>
                  <option value="Revoked Projects">Revoked Projects</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">Completion Date</label>
                <input
                  value={completionDate}
                  onChange={(e) => setCompletionDate(e.target.value)}
                  placeholder="Optional (as supported by portal)"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                />
              </div>
            </div>
          )}

          {category === "PROMOTER" && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  Promoter / Developer Name
                </label>
                <input
                  value={promoterName}
                  onChange={(e) => setPromoterName(e.target.value)}
                  placeholder="e.g. Macrotech"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  Project Reg. Number
                </label>
                <input
                  value={registrationNumber}
                  onChange={(e) => setRegistrationNumber(e.target.value)}
                  placeholder="Optional"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                />
              </div>
            </div>
          )}

          {category === "AGENT" && (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">Agent Name</label>
                <input
                  value={agentName}
                  onChange={(e) => setAgentName(e.target.value)}
                  placeholder="e.g. Sunrise Realty"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  Agent Registration No.
                </label>
                <input
                  value={agentRegNo}
                  onChange={(e) => setAgentRegNo(e.target.value)}
                  placeholder="e.g. A51800012345"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
                />
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">District</label>
              <select
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
              >
                <option value="">All Districts</option>
                {MAHARASHTRA_DISTRICTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Pincode</label>
              <input
                value={pincode}
                onChange={(e) => setPincode(e.target.value)}
                placeholder="e.g. 412101"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Max Pages</label>
              <input
                type="number"
                min={1}
                max={10}
                value={maxPages}
                onChange={(e) => setMaxPages(Number(e.target.value) || 1)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
              />
            </div>
          </div>

          {category !== "AGENT" && (
            <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-sm">
              <label className="flex items-start gap-2.5">
                <input
                  type="checkbox"
                  checked={fetchDetails}
                  onChange={(e) => setFetchDetails(e.target.checked)}
                  className="mt-1 rounded border-slate-300 text-brand-700"
                />
                <span>
                  <span className="font-medium text-slate-800">Open individual detail pages</span>
                  <span className="block text-xs text-slate-500">
                    MahaRERA protects project detail views with a CAPTCHA gate. If enabled, the job
                    pauses in <code className="text-[11px]">WAITING_FOR_VERIFICATION</code> for manual input.
                  </span>
                </span>
              </label>
              <label className="flex items-start gap-2.5">
                <input
                  type="checkbox"
                  checked={downloadDocuments}
                  onChange={(e) => setDownloadDocuments(e.target.checked)}
                  className="mt-1 rounded border-slate-300 text-brand-700"
                />
                <span>
                  <span className="font-medium text-slate-800">Download publicly accessible documents</span>
                  <span className="block text-xs text-slate-500">
                    Restricted or CAPTCHA-gated files are skipped and recorded as RESTRICTED.
                  </span>
                </span>
              </label>
            </div>
          )}

          {notice && (
            <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2.5 text-sm text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              {notice}
            </div>
          )}

          {error && (
            <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-brand-700 px-4 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-brand-800 disabled:opacity-60"
          >
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            {submitting ? "Queueing automation job..." : "Start MahaRERA Search"}
          </button>
        </form>

        <div className="space-y-4 lg:col-span-2">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900">Live Job Monitor</h2>
            {!activeJobId ? (
              <p className="mt-3 text-sm text-slate-500">
                Submit a search to monitor real-time job status, extracted counts, and Playwright logs.
              </p>
            ) : !jobDetail ? (
              <div className="mt-4 flex items-center gap-2 text-sm text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading job status...
              </div>
            ) : (
              <div className="mt-3 space-y-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs text-slate-500">{jobDetail.id.slice(0, 12)}...</span>
                  <StatusBadge status={jobDetail.status} />
                </div>
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="rounded-lg bg-slate-50 p-3">
                    <p className="text-xs text-slate-500">Records Saved</p>
                    <p className="text-lg font-semibold text-slate-900">{jobDetail.records_extracted}</p>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-3">
                    <p className="text-xs text-slate-500">Pages Scraped</p>
                    <p className="text-lg font-semibold text-slate-900">{jobDetail.pages_scraped}</p>
                  </div>
                </div>

                {jobDetail.status === "WAITING_FOR_VERIFICATION" && (
                  <div className="space-y-3 rounded-lg border border-amber-300 bg-amber-50 p-3.5">
                    <div className="flex items-start gap-2 text-xs font-medium text-amber-900">
                      <ShieldAlert className="h-4 w-4 shrink-0 text-amber-700" />
                      <span>
                        {jobDetail.verification_reason || "Manual CAPTCHA verification required"}
                      </span>
                    </div>
                    {jobDetail.verification_screenshot_path && (
                      <img
                        src={api.verificationScreenshotUrl(jobDetail.id)}
                        alt="Verification challenge screenshot"
                        className="w-full rounded border border-amber-200 bg-white"
                      />
                    )}
                    <input
                      value={captchaText}
                      onChange={(e) => setCaptchaText(e.target.value)}
                      placeholder="Enter visible CAPTCHA text"
                      className="w-full rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-sm"
                    />
                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={verifying || !captchaText.trim()}
                        onClick={() => handleVerify("submit")}
                        className="flex-1 rounded-lg bg-amber-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-amber-800 disabled:opacity-50"
                      >
                        Submit CAPTCHA
                      </button>
                      <button
                        type="button"
                        disabled={verifying}
                        onClick={() => handleVerify("skip")}
                        className="rounded-lg border border-amber-400 bg-white px-3 py-1.5 text-xs font-medium text-amber-900 hover:bg-amber-100"
                      >
                        Skip Details
                      </button>
                    </div>
                  </div>
                )}

                {jobDetail.status === "COMPLETED" && (
                  <div className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
                    <span className="flex items-center gap-1.5 font-medium">
                      <CheckCircle2 className="h-4 w-4" /> Extraction complete
                    </span>
                    <Link
                      href={category === "AGENT" ? "/agents" : "/projects"}
                      className="font-semibold underline"
                    >
                      View records
                    </Link>
                  </div>
                )}

                {jobDetail.error_message && (
                  <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                    {jobDetail.error_message}
                  </div>
                )}

                <div className="flex flex-wrap gap-2">
                  {["PENDING", "PROCESSING", "WAITING_FOR_VERIFICATION"].includes(jobDetail.status) && (
                    <button
                      type="button"
                      disabled={verifying}
                      onClick={handleCancelJob}
                      className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                    >
                      Cancel Job
                    </button>
                  )}
                  {["FAILED", "CANCELLED"].includes(jobDetail.status) && (
                    <button
                      type="button"
                      disabled={verifying}
                      onClick={handleRetryJob}
                      className="rounded-lg border border-brand-200 bg-brand-50 px-3 py-1.5 text-xs font-medium text-brand-800 hover:bg-brand-100 disabled:opacity-50"
                    >
                      Retry Job
                    </button>
                  )}
                </div>

                <div>
                  <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Execution Logs
                  </p>
                  <div className="max-h-56 space-y-1.5 overflow-y-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-slate-200">
                    {jobDetail.logs.map((log) => (
                      <div key={log.id} className="leading-relaxed">
                        <span className="text-slate-400">[{log.stage}]</span> {log.message}
                      </div>
                    ))}
                  </div>
                  <p className="mt-2 text-[11px] text-slate-400">
                    Started: {formatDateTime(jobDetail.started_at)}
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
