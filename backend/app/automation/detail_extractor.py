"""Project detail page extractor for MahaRERA public view pages.

This module runs ONLY after the page is accessible (i.e., past any manual
verification gate). It extracts labeled fields, structured tables, and
publicly downloadable document links, preserving absent values as None.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

from playwright.async_api import Page

from app.automation.parsers import clean_text

LABEL_FIELD_MAP: dict[str, str] = {
    "project address": "address",
    "address": "address",
    "project type": "project_type",
    "project status": "status",
    "current status": "status",
    "registration date": "registration_date",
    "proposed date of completion": "proposed_completion_date",
    "revised proposed date of completion": "revised_completion_date",
    "extended date of completion": "revised_completion_date",
    "litigations": "litigation_info",
    "litigation": "litigation_info",
    "complaints": "complaints_summary",
}


async def extract_project_details_from_page(page: Page, base_url: str) -> dict[str, Any]:
    """Extract all publicly visible structured fields and document links from a project page."""
    raw_pairs: dict[str, str] = await page.evaluate(
        """() => {
            const pairs = {};
            const norm = (s) => (s || '').replace(/\\s+/g, ' ').trim();

            // Key-value table rows
            document.querySelectorAll('tr').forEach((tr) => {
                const cells = Array.from(tr.querySelectorAll('th, td')).map((c) => norm(c.innerText));
                if (cells.length === 2 && cells[0] && cells[1]) {
                    pairs[cells[0]] = cells[1];
                }
            });

            // Definition lists
            document.querySelectorAll('dt').forEach((dt) => {
                const dd = dt.nextElementSibling;
                if (dd && dd.tagName === 'DD') {
                    const k = norm(dt.innerText);
                    const v = norm(dd.innerText);
                    if (k && v) pairs[k] = v;
                }
            });

            // Label + sibling blocks (Bootstrap/Angular public view layouts)
            document.querySelectorAll('label').forEach((lbl) => {
                const k = norm(lbl.innerText).replace(/:$/, '');
                if (!k || k.length > 80) return;
                const parent = lbl.parentElement;
                if (!parent) return;
                const full = norm(parent.innerText);
                if (full.length > k.length + 1) {
                    const val = norm(full.replace(lbl.innerText, ''));
                    if (val && !pairs[k]) pairs[k] = val;
                }
            });
            return pairs;
        }"""
    )

    mapped: dict[str, Any] = {
        "details_extracted": True,
        "raw_detail_data": {"fields": raw_pairs},
        "agents": [],
        "architects": [],
        "engineers": [],
        "buildings": [],
        "approvals": [],
        "qpr_summary": [],
        "documents": [],
    }

    promoter_details: dict[str, str] = {}
    for raw_key, raw_val in raw_pairs.items():
        key_l = raw_key.lower().strip().rstrip(":")
        val = clean_text(raw_val)
        if not val:
            continue
        for match_key, field_name in LABEL_FIELD_MAP.items():
            if match_key in key_l and field_name not in mapped:
                mapped[field_name] = val
                break
        if "email" in key_l and "@" in val:
            promoter_details.setdefault("email", val)
        elif "website" in key_l:
            promoter_details.setdefault("website", val)
        elif any(t in key_l for t in ("contact", "mobile", "phone")) and re.search(r"\d{6,}", val):
            promoter_details.setdefault("phone", val)

    if promoter_details:
        mapped["promoter_details"] = promoter_details

    # Extract tables for buildings, architects, engineers, approvals
    tables: list[dict[str, Any]] = await page.evaluate(
        """() => {
            return Array.from(document.querySelectorAll('table')).map((tbl) => {
                const headers = Array.from(tbl.querySelectorAll('thead th, tr:first-child th'))
                    .map((th) => (th.innerText || '').replace(/\\s+/g, ' ').trim());
                const rows = Array.from(tbl.querySelectorAll('tbody tr, tr'))
                    .map((tr) => Array.from(tr.querySelectorAll('td'))
                        .map((td) => (td.innerText || '').replace(/\\s+/g, ' ').trim()))
                    .filter((r) => r.length > 0 && r.some((c) => c));
                return { headers, rows };
            }).filter((t) => t.headers.length > 0 && t.rows.length > 0);
        }"""
    )

    for table in tables:
        hdr_text = " ".join(table["headers"]).lower()
        headers = [h.lower() for h in table["headers"]]

        if "building" in hdr_text or "wing" in hdr_text or "apartment" in hdr_text:
            for row in table["rows"]:
                record = dict(zip(headers, row))
                b_name = clean_text(
                    record.get("building name") or record.get("name") or (row[0] if row else None)
                )
                if not b_name:
                    continue
                mapped["buildings"].append(
                    {
                        "building_name": b_name,
                        "wing_name": clean_text(record.get("wing") or record.get("wing name")) or "",
                        "unit_type": clean_text(record.get("type") or record.get("apartment type")) or "",
                        "proposed_completion_date": clean_text(
                            record.get("proposed date of completion")
                            or record.get("completion date")
                        ),
                        "number_of_floors": _safe_int(
                            record.get("number of floors") or record.get("floors")
                        ),
                        "number_of_apartments": _safe_int(
                            record.get("number of apartments") or record.get("apartments")
                        ),
                        "booked_apartments": _safe_int(record.get("booked")),
                        "carpet_area_sqm": _safe_float(record.get("carpet area")),
                        "raw_data": record,
                    }
                )
        elif "architect" in hdr_text:
            for row in table["rows"]:
                record = dict(zip(headers, row))
                name = clean_text(record.get("name") or (row[0] if row else None))
                if name:
                    mapped["architects"].append(
                        {
                            "name": name,
                            "coa_number": clean_text(record.get("coa") or record.get("registration")),
                            "address": clean_text(record.get("address")),
                            "details": record,
                        }
                    )
        elif "engineer" in hdr_text:
            for row in table["rows"]:
                record = dict(zip(headers, row))
                name = clean_text(record.get("name") or (row[0] if row else None))
                if name:
                    mapped["engineers"].append(
                        {
                            "name": name,
                            "engineer_type": clean_text(record.get("type")) or "General",
                            "license_number": clean_text(
                                record.get("license") or record.get("registration")
                            ),
                            "address": clean_text(record.get("address")),
                            "details": record,
                        }
                    )
        elif "approval" in hdr_text or "authority" in hdr_text:
            for row in table["rows"]:
                record = dict(zip(headers, row))
                appr_name = clean_text(
                    record.get("approval") or record.get("name") or (row[0] if row else None)
                )
                if appr_name:
                    mapped["approvals"].append(
                        {
                            "approval_name": appr_name,
                            "issuing_authority": clean_text(record.get("authority")),
                            "approval_number": clean_text(record.get("number")) or "",
                            "approval_date": clean_text(record.get("date")),
                            "status": clean_text(record.get("status")),
                            "raw_data": record,
                        }
                    )
        elif "agent" in hdr_text:
            for row in table["rows"]:
                record = dict(zip(headers, row))
                name = clean_text(
                    record.get("agent name") or record.get("name") or (row[0] if row else None)
                )
                reg_no = clean_text(
                    record.get("registration number")
                    or record.get("maharera registration number")
                    or record.get("certificate no")
                    or record.get("certificate no.")
                )
                if name and reg_no:
                    mapped["agents"].append(
                        {
                            "name": name,
                            "registration_number": reg_no,
                            "address": clean_text(record.get("address")),
                            "status": clean_text(record.get("status")),
                        }
                    )
        elif "quarter" in hdr_text or "qpr" in hdr_text or "progress" in hdr_text:
            for row in table["rows"]:
                record = dict(zip(headers, row))
                if any(v for v in record.values()):
                    mapped["qpr_summary"].append(record)

    # Extract publicly accessible document links (PDF/DOC/XLS/images)
    links: list[dict[str, str]] = await page.evaluate(
        """() => {
            return Array.from(document.querySelectorAll('a[href]')).map((a) => ({
                text: (a.innerText || a.getAttribute('title') || '').replace(/\\s+/g, ' ').trim(),
                href: a.getAttribute('href') || '',
            }));
        }"""
    )

    doc_extensions = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".jpeg", ".png")
    doc_keywords = (
        "certificate",
        "commencement",
        "sanction",
        "plan",
        "title",
        "agreement",
        "declaration",
        "permission",
        "quarter",
        "qpr",
        "form",
        "document",
        "download",
    )
    seen_urls: set[str] = set()
    for link in links:
        raw_href = (link.get("href") or "").strip()
        if not raw_href or raw_href == "#" or raw_href.lower().startswith("javascript:"):
            continue
        full_url = urljoin(base_url, raw_href)
        if full_url in seen_urls:
            continue
        label = clean_text(link.get("text")) or "Document"
        lower_url = full_url.lower()
        lower_label = label.lower()
        if lower_url.endswith(doc_extensions) or (
            any(k in lower_label for k in doc_keywords) and "view details" not in lower_label
        ):
            seen_urls.add(full_url)
            category = classify_document_category(lower_label, lower_url)
            mapped["documents"].append(
                {
                    "document_name": label,
                    "document_category": category,
                    "source_url": full_url,
                }
            )

    return mapped


def classify_document_category(lower_label: str, lower_url: str) -> str:
    combined = f"{lower_label} {lower_url}"
    if "extension" in combined and "certificate" in combined:
        return "Extension Certificate"
    if "certificate" in combined:
        return "Registration Certificate"
    if "plan" in combined or "layout" in combined:
        return "Approved Plan"
    if "declaration" in combined or "affidavit" in combined:
        return "Promoter Declaration"
    if "quarter" in combined or "qpr" in combined:
        return "Quarterly Progress Report"
    if any(w in combined for w in ("permission", "commencement", "sanction", "approval", "noc")):
        return "Permission / Approval"
    return "Public Document"


def _safe_int(val: str | None) -> int | None:
    if not val:
        return None
    m = re.search(r"\d+", val.replace(",", ""))
    return int(m.group(0)) if m else None


def _safe_float(val: str | None) -> float | None:
    if not val:
        return None
    m = re.search(r"\d+(?:\.\d+)?", val.replace(",", ""))
    return float(m.group(0)) if m else None
