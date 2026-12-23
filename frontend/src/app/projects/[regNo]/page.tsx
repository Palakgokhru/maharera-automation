"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Download, ExternalLink, MapPin, ShieldAlert } from "lucide-react";
import { api, formatBytes, formatDateTime, type ProjectDetail } from "@/lib/api";
import { StatusBadge } from "@/components/StatusBadge";

export default function ProjectDetailPage() {
  const params = useParams<{ regNo: string }>();
  const regNo = decodeURIComponent(params.regNo || "");
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!regNo) return;
    setLoading(true);
    api
      .getProject(regNo)
      .then((data) => {
        setProject(data);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load project"))
      .finally(() => setLoading(false));
  }, [regNo]);

  if (loading) {
    return <div className="p-10 text-center text-sm text-slate-500">Loading project details...</div>;
  }

  if (error || !project) {
    return (
      <div className="space-y-4">
        <Link href="/projects" className="inline-flex items-center gap-1.5 text-sm text-brand-700 hover:underline">
          <ArrowLeft className="h-4 w-4" /> Back to Projects
        </Link>
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-700">
          {error || "Project not found"}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link href="/projects" className="mb-2 inline-flex items-center gap-1.5 text-xs font-medium text-brand-700 hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Projects
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{project.name}</h1>
            <StatusBadge status={project.status} />
          </div>
          <p className="mt-1 font-mono text-sm text-slate-500">{project.registration_number}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {project.detail_url && (
            <a
              href={project.detail_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-700 px-3.5 py-2 text-xs font-medium text-white hover:bg-brand-800"
            >
              Official Detail Page <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}
          {project.qr_url && (
            <a
              href={project.qr_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              View QR <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}
        </div>
      </div>

      {!project.details_extracted && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div>
            <p className="font-medium">Card-level public data stored</p>
            <p className="mt-0.5 text-xs text-amber-800">
              Deep project fields (architects, engineers, building configuration, approvals, and
              documents) sit behind MahaRERA&apos;s CAPTCHA gate on the individual project view.
              Re-run this search with <strong>Open individual detail pages</strong> enabled and
              complete manual verification to populate those sections.
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Registration & Location</h2>
          <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
            <div><dt className="text-xs text-slate-500">Project Type</dt><dd className="font-medium text-slate-800">{project.project_type || "Not Available"}</dd></div>
            <div><dt className="text-xs text-slate-500">Last Modified (Portal)</dt><dd className="font-medium text-slate-800">{project.last_modified_on_portal || "Not Available"}</dd></div>
            <div><dt className="text-xs text-slate-500">Registration Date</dt><dd className="font-medium text-slate-800">{project.registration_date || "Not Available"}</dd></div>
            <div><dt className="text-xs text-slate-500">Proposed Completion</dt><dd className="font-medium text-slate-800">{project.proposed_completion_date || "Not Available"}</dd></div>
            <div><dt className="text-xs text-slate-500">Revised / Validity Date</dt><dd className="font-medium text-slate-800">{project.revised_completion_date || "Not Available"}</dd></div>
            <div><dt className="text-xs text-slate-500">State / District</dt><dd className="font-medium text-slate-800">{[project.district, project.state].filter(Boolean).join(", ") || "Not Available"}</dd></div>
            <div><dt className="text-xs text-slate-500">Taluka / Location</dt><dd className="font-medium text-slate-800">{project.location_text || project.taluka || "Not Available"}</dd></div>
            <div><dt className="text-xs text-slate-500">Pincode</dt><dd className="font-medium text-slate-800">{project.pincode || "Not Available"}</dd></div>
            <div className="col-span-2"><dt className="text-xs text-slate-500">Address</dt><dd className="font-medium text-slate-800">{project.address || "Not Available"}</dd></div>
            <div className="col-span-2"><dt className="text-xs text-slate-500">Last Extracted</dt><dd className="text-xs font-medium text-slate-600">{formatDateTime(project.last_extracted_at || project.updated_at)}</dd></div>
          </dl>
          {(project.certificate_url || project.extension_certificate_url || project.original_application_url) && (
            <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-3 text-xs">
              {project.certificate_url && (
                <a href={project.certificate_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-100">
                  Registration Certificate <ExternalLink className="h-3 w-3" />
                </a>
              )}
              {project.extension_certificate_url && (
                <a href={project.extension_certificate_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-100">
                  Extension Certificate <ExternalLink className="h-3 w-3" />
                </a>
              )}
              {project.original_application_url && (
                <a href={project.original_application_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-100">
                  Original Application <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
          )}
          {(project.maps_url || project.route_url) && (
            <div className="mt-4 flex flex-wrap gap-3 border-t border-slate-100 pt-3 text-xs">
              {project.maps_url && (
                <a href={project.maps_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-medium text-brand-700 hover:underline">
                  <MapPin className="h-3.5 w-3.5" /> Open Map
                  {project.latitude != null && project.longitude != null && (
                    <span className="text-slate-500">({project.latitude.toFixed(4)}, {project.longitude.toFixed(4)})</span>
                  )}
                </a>
              )}
              {project.route_url && (
                <a href={project.route_url} target="_blank" rel="noreferrer" className="font-medium text-brand-700 hover:underline">
                  Directions
                </a>
              )}
            </div>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Promoter Details</h2>
          {!project.promoter ? (
            <p className="mt-3 text-sm text-slate-500">No promoter details available.</p>
          ) : (
            <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
              <div className="col-span-2"><dt className="text-xs text-slate-500">Promoter Name</dt><dd className="font-medium text-slate-900">{project.promoter.name}</dd></div>
              <div><dt className="text-xs text-slate-500">Stored Projects</dt><dd className="font-medium text-slate-800">{project.promoter.project_count}</dd></div>
              <div><dt className="text-xs text-slate-500">Email</dt><dd className="font-medium text-slate-800">{project.promoter.email || "Not Available"}</dd></div>
              <div><dt className="text-xs text-slate-500">Phone</dt><dd className="font-medium text-slate-800">{project.promoter.phone || "Not Available"}</dd></div>
              <div><dt className="text-xs text-slate-500">Website</dt><dd className="font-medium text-slate-800">{project.promoter.website || "Not Available"}</dd></div>
              <div className="col-span-2"><dt className="text-xs text-slate-500">Address</dt><dd className="font-medium text-slate-800">{project.promoter.address || "Not Available"}</dd></div>
            </dl>
          )}
        </section>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Architects ({project.architects.length})</h2>
          {project.architects.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No architect data extracted yet.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 text-sm">
              {project.architects.map((a) => (
                <li key={a.id} className="py-2">
                  <div className="font-medium text-slate-900">{a.name}</div>
                  <div className="text-xs text-slate-500">{a.coa_number || "No COA recorded"}</div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Engineers ({project.engineers.length})</h2>
          {project.engineers.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No engineer data extracted yet.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 text-sm">
              {project.engineers.map((e) => (
                <li key={e.id} className="py-2">
                  <div className="font-medium text-slate-900">{e.name}</div>
                  <div className="text-xs text-slate-500">
                    {e.engineer_type} {e.license_number ? `• ${e.license_number}` : ""}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">
          Building Configuration ({project.building_configurations.length})
        </h2>
        {project.building_configurations.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No building configuration records extracted yet.</p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Building</th>
                  <th className="px-3 py-2">Wing</th>
                  <th className="px-3 py-2">Unit Type</th>
                  <th className="px-3 py-2">Floors</th>
                  <th className="px-3 py-2">Apartments</th>
                  <th className="px-3 py-2">Booked</th>
                  <th className="px-3 py-2">Completion</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {project.building_configurations.map((b) => (
                  <tr key={b.id}>
                    <td className="px-3 py-2 font-medium text-slate-800">{b.building_name}</td>
                    <td className="px-3 py-2 text-slate-600">{b.wing_name || "—"}</td>
                    <td className="px-3 py-2 text-slate-600">{b.unit_type || "—"}</td>
                    <td className="px-3 py-2 text-slate-600">{b.number_of_floors ?? "—"}</td>
                    <td className="px-3 py-2 text-slate-600">{b.number_of_apartments ?? "—"}</td>
                    <td className="px-3 py-2 text-slate-600">{b.booked_apartments ?? "—"}</td>
                    <td className="px-3 py-2 text-slate-600">{b.proposed_completion_date || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Approvals ({project.approvals.length})</h2>
          {project.approvals.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No approval records extracted yet.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 text-sm">
              {project.approvals.map((ap) => (
                <li key={ap.id} className="py-2">
                  <div className="font-medium text-slate-900">{ap.approval_name}</div>
                  <div className="text-xs text-slate-500">
                    {[ap.issuing_authority, ap.approval_number, ap.approval_date].filter(Boolean).join(" • ") || "—"}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Documents & Certificates ({project.documents.length})</h2>
          {project.documents.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">No document links extracted yet.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 text-sm">
              {project.documents.map((doc) => (
                <li key={doc.id} className="flex items-center justify-between gap-3 py-2.5">
                  <div>
                    <div className="font-medium text-slate-900">{doc.document_name}</div>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span>{doc.document_category}</span>
                      <span>• {formatBytes(doc.file_size_bytes)}</span>
                      <span>• {formatDateTime(doc.downloaded_at)}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={doc.download_status} />
                    {doc.download_status === "DOWNLOADED" && (
                      <a
                        href={api.documentDownloadUrl(doc.id)}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Download className="h-3.5 w-3.5" /> File
                      </a>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">
          Associated Real Estate Agents ({project.agents?.length || 0})
        </h2>
        {!project.agents || project.agents.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">Not Available (no agent details extracted for this project yet).</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-100 text-sm">
            {project.agents.map((ag) => (
              <li key={ag.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <div>
                  <div className="font-medium text-slate-900">{ag.name}</div>
                  <div className="font-mono text-xs text-slate-500">{ag.registration_number}</div>
                </div>
                <span className="text-xs text-slate-500">{ag.status || "Not Available"}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">
          Quarterly Progress Reports (QPR) ({project.qpr_summary?.length || 0})
        </h2>
        {!project.qpr_summary || project.qpr_summary.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">Not Available (accessible only after manual verification on the detail page).</p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left font-semibold uppercase text-slate-500">
                <tr>
                  {Object.keys(project.qpr_summary[0]).map((col) => (
                    <th key={col} className="px-3 py-2">{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {project.qpr_summary.map((row, i) => (
                  <tr key={i}>
                    {Object.values(row).map((val, j) => (
                      <td key={j} className="px-3 py-2 text-slate-700">{val || "Not Available"}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {(project.complaints_summary || project.litigation_info) ? (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Complaints & Litigation</h2>
          <p className="mt-2 whitespace-pre-wrap text-sm text-slate-700">
            {project.litigation_info || project.complaints_summary}
          </p>
        </section>
      ) : (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Complaints & Litigation</h2>
          <p className="mt-2 text-sm text-slate-500">Not Available</p>
        </section>
      )}
    </div>
  );
}
