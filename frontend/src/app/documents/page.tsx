"use client";

import { useCallback, useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import {
  api,
  formatBytes,
  formatDateTime,
  type DocumentDownloadHistoryItem,
  type ProjectDocument,
} from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function DocumentsPage() {
  const [items, setItems] = useState<ProjectDocument[]>([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [regFilter, setRegFilter] = useState("");
  const [selectedDoc, setSelectedDoc] = useState<ProjectDocument | null>(null);
  const [history, setHistory] = useState<DocumentDownloadHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listDocuments({
        status: statusFilter || undefined,
        registration_number: regFilter || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, regFilter]);

  useEffect(() => {
    load();
  }, [load]);

  async function viewHistory(doc: ProjectDocument) {
    setSelectedDoc(doc);
    try {
      const rows = await api.getDocumentHistory(doc.id);
      setHistory(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load download history");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Documents</h1>
        <p className="mt-1 text-sm text-slate-500">
          {total} tracked document record{total === 1 ? "" : "s"} (metadata & download history in PostgreSQL, files in local storage).
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2">
        <input
          value={regFilter}
          onChange={(e) => setRegFilter(e.target.value)}
          placeholder="Filter by project reg. no. (e.g. P52100011522)"
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
        >
          <option value="">All Download Statuses</option>
          <option value="DOWNLOADED">Downloaded</option>
          <option value="PENDING">Pending</option>
          <option value="RESTRICTED">Restricted</option>
          <option value="SKIPPED">Skipped</option>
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
            <div className="p-10 text-center text-sm text-slate-500">Loading documents...</div>
          ) : items.length === 0 ? (
            <div className="p-12 text-center">
              <FileText className="mx-auto h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">No documents tracked yet</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Document Name</th>
                    <th className="px-4 py-3">Project Reg. No.</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Size</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Download Date</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((doc) => (
                    <tr
                      key={doc.id}
                      onClick={() => viewHistory(doc)}
                      className={`cursor-pointer hover:bg-slate-50 ${selectedDoc?.id === doc.id ? "bg-brand-50/50" : ""}`}
                    >
                      <td className="px-4 py-3 font-medium text-slate-900">{doc.document_name}</td>
                      <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-brand-800">
                        {doc.project_registration_number}
                      </td>
                      <td className="px-4 py-3 text-slate-600">{doc.document_category}</td>
                      <td className="px-4 py-3 text-slate-600">{formatBytes(doc.file_size_bytes)}</td>
                      <td className="px-4 py-3"><StatusBadge status={doc.download_status} /></td>
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-500">
                        {formatDateTime(doc.downloaded_at)}
                      </td>
                      <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                        {doc.download_status === "DOWNLOADED" ? (
                          <a
                            href={api.documentDownloadUrl(doc.id)}
                            className="inline-flex items-center gap-1 rounded-lg bg-brand-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-brand-800"
                          >
                            <Download className="h-3.5 w-3.5" /> Download
                          </a>
                        ) : (
                          <span className="text-xs text-slate-400">{doc.error_message || "Not Available"}</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Download History</h2>
          {!selectedDoc ? (
            <p className="mt-3 text-sm text-slate-500">Select a document row to inspect SHA-256 metadata and attempt history.</p>
          ) : (
            <div className="mt-3 space-y-3 text-xs">
              <div>
                <p className="font-semibold text-slate-900">{selectedDoc.document_name}</p>
                <p className="mt-0.5 break-all font-mono text-[11px] text-slate-500">
                  SHA-256: {selectedDoc.sha256_hash || "Not Available"}
                </p>
              </div>
              {history.length === 0 ? (
                <p className="text-slate-500">No download attempts recorded yet.</p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {history.map((h) => (
                    <li key={h.id} className="space-y-1 py-2">
                      <div className="flex items-center justify-between">
                        <StatusBadge status={h.status} />
                        <span className="text-slate-400">{formatDateTime(h.attempted_at)}</span>
                      </div>
                      <div className="text-slate-500">
                        HTTP: {h.http_status_code ?? "—"} • Size: {formatBytes(h.file_size_bytes)}
                      </div>
                      {h.error_message && <div className="text-rose-600">{h.error_message}</div>}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
