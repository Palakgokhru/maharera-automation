"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Users } from "lucide-react";
import { api, type PromoterDetail, type PromoterSummary } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function PromotersPage() {
  const [items, setItems] = useState<PromoterSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<PromoterDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listPromoters({ q, page, page_size: 20 });
      setItems(res.items);
      setTotal(res.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load promoters");
    } finally {
      setLoading(false);
    }
  }, [q, page]);

  useEffect(() => {
    load();
  }, [load]);

  async function selectPromoter(id: string) {
    try {
      const detail = await api.getPromoter(id);
      setSelected(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load promoter details");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Promoters</h1>
        <p className="mt-1 text-sm text-slate-500">
          {total} unique developer / promoter record{total === 1 ? "" : "s"} linked to stored projects.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <input
          value={q}
          onChange={(e) => {
            setQ(e.target.value);
            setPage(1);
          }}
          placeholder="Filter by promoter name..."
          className="w-full max-w-md rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
        />
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-2">
          {loading ? (
            <div className="p-10 text-center text-sm text-slate-500">Loading promoters...</div>
          ) : items.length === 0 ? (
            <div className="p-12 text-center">
              <Users className="mx-auto h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">No promoters stored yet</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Promoter Name</th>
                    <th className="px-4 py-3">District</th>
                    <th className="px-4 py-3">State</th>
                    <th className="px-4 py-3">Projects</th>
                    <th className="px-4 py-3">Contact</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((p) => (
                    <tr
                      key={p.id}
                      onClick={() => selectPromoter(p.id)}
                      className={`cursor-pointer hover:bg-slate-50 ${selected?.id === p.id ? "bg-brand-50/50" : ""}`}
                    >
                      <td className="px-4 py-3 font-medium text-slate-900">{p.name}</td>
                      <td className="px-4 py-3 text-slate-600">{p.district || "Not Available"}</td>
                      <td className="px-4 py-3 text-slate-600">{p.state || "Not Available"}</td>
                      <td className="px-4 py-3 font-semibold text-brand-700">{p.project_count}</td>
                      <td className="px-4 py-3 text-xs text-slate-500">
                        {[p.email, p.phone].filter(Boolean).join(" • ") || "Not Available"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Associated Projects</h2>
          {!selected ? (
            <p className="mt-3 text-sm text-slate-500">Select a promoter row to inspect registration details and linked projects.</p>
          ) : (
            <div className="mt-3 space-y-4 text-sm">
              <div>
                <p className="font-semibold text-slate-900">{selected.name}</p>
                <p className="text-xs text-slate-500">
                  Reg. No.: {selected.registration_number || "Not Available"}
                </p>
                <p className="text-xs text-slate-500">
                  Address: {selected.address || "Not Available"}
                </p>
              </div>
              <ul className="divide-y divide-slate-100">
                {selected.projects.map((proj) => (
                  <li key={proj.id} className="py-2">
                    <Link
                      href={`/projects/${encodeURIComponent(proj.registration_number)}`}
                      className="font-medium text-brand-700 hover:underline"
                    >
                      {proj.name}
                    </Link>
                    <div className="mt-0.5 flex items-center justify-between gap-2 text-xs text-slate-500">
                      <span className="font-mono">{proj.registration_number}</span>
                      <StatusBadge status={proj.status} />
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
