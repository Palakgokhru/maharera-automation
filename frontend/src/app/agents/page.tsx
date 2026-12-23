"use client";

import { useCallback, useEffect, useState } from "react";
import { ExternalLink, UserCheck } from "lucide-react";
import { api, formatDateTime, MAHARASHTRA_DISTRICTS, type AgentRecord } from "@/lib/api";

export default function AgentsPage() {
  const [items, setItems] = useState<AgentRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [district, setDistrict] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listAgents({ q, district: district || undefined, page, page_size: 20 });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load agents");
    } finally {
      setLoading(false);
    }
  }, [q, district, page]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Real Estate Agents</h1>
        <p className="mt-1 text-sm text-slate-500">
          {total} stored MahaRERA real estate agent record{total === 1 ? "" : "s"}.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2">
        <input
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
          placeholder="Search agent name or certificate number..."
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
        />
        <select
          value={district}
          onChange={(e) => {
            setDistrict(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
        >
          <option value="">All Districts</option>
          {MAHARASHTRA_DISTRICTS.map((d) => (
            <option key={d} value={d}>{d}</option>
          ))}
        </select>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading agents...</div>
        ) : items.length === 0 ? (
          <div className="p-12 text-center">
            <UserCheck className="mx-auto h-8 w-8 text-slate-300" />
            <p className="mt-2 text-sm font-medium text-slate-700">No agents stored yet</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Certificate No.</th>
                  <th className="px-4 py-3">Agent Name</th>
                  <th className="px-4 py-3">District</th>
                  <th className="px-4 py-3">Status / Validity</th>
                  <th className="px-4 py-3">Updated</th>
                  <th className="px-4 py-3">Portal Links</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-medium text-brand-800">
                      {a.registration_number}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900">{a.name}</td>
                    <td className="px-4 py-3 text-slate-600">{a.district || "Not Available"}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      <div>{a.status || "Not Available"}</div>
                      <div className="text-slate-400">{a.validity_date || ""}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">{formatDateTime(a.updated_at)}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3 text-xs">
                        {a.detail_url && (
                          <a href={a.detail_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-brand-700 hover:underline">
                            Details <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                        {a.application_url && (
                          <a href={a.application_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-slate-600 hover:underline">
                            Application <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
