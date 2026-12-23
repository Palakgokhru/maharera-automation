"""Pure parsing helpers for MahaRERA search result pages and metadata extraction."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

REG_NO_PATTERN = re.compile(r"\b([PA]\d{8,14})\b", re.IGNORECASE)
TOTAL_RESULTS_PATTERN = re.compile(r"Showing\s+(?:Final\s+)?([\d,]+)\s+Result", re.IGNORECASE)
PAGES_PATTERN = re.compile(r"Pages?\s+(\d+)\s+of\s+(\d+)", re.IGNORECASE)
DETAIL_ID_PATTERN = re.compile(r"/(?:public/)?(?:project|agent)/view/(\d+)", re.IGNORECASE)
COORD_PATTERN = re.compile(r"(-?\d{1,2}\.\d{3,})\s*,\s*(-?\d{1,3}\.\d{3,})")


def extract_total_results(text: str) -> int | None:
    match = TOTAL_RESULTS_PATTERN.search(text or "")
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def extract_page_info(text: str) -> tuple[int | None, int | None]:
    match = PAGES_PATTERN.search(text or "")
    if not match:
        return None, None
    return int(match.group(1)), int(match.group(2))


def extract_portal_detail_id(url: str | None) -> str | None:
    if not url:
        return None
    match = DETAIL_ID_PATTERN.search(url)
    return match.group(1) if match else None


def extract_coordinates_from_maps_url(url: str | None) -> tuple[float | None, float | None]:
    if not url:
        return None, None
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    for key in ("query", "q", "destination", "ll"):
        for val in qs.get(key, []):
            m = COORD_PATTERN.search(val)
            if m:
                try:
                    return float(m.group(1)), float(m.group(2))
                except ValueError:
                    continue
    m = COORD_PATTERN.search(url)
    if m:
        try:
            return float(m.group(1)), float(m.group(2))
        except ValueError:
            return None, None
    return None, None


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = re.sub(r"\s+", " ", value).strip()
    if not normalized or normalized.upper() in ("N/A", "NA", "-"):
        return None
    return normalized


def normalize_href(href: str | None, base_url: str) -> str | None:
    if not href:
        return None
    stripped = href.strip()
    if stripped in ("", "#") or stripped.lower().startswith("javascript:"):
        return None
    return urljoin(base_url, stripped)


def extract_labeled_value(text: str, label: str) -> str | None:
    """Extract a value following a known label on a card (e.g., 'Pincode 412101')."""
    if not text:
        return None
    pattern = re.compile(
        rf"{re.escape(label)}\s*[:\-]?\s*([^\n|]+?)(?=\s+(?:State|Pincode|District|Last Modified|Certificate|Extension Certificate|Application|View\s|$)|\n|$)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        return None
    return clean_text(match.group(1))


def parse_project_card_dict(
    *,
    card_text: str,
    links: list[dict[str, str]],
    base_url: str,
    project_type_label: str | None = None,
) -> dict[str, Any] | None:
    """Build a normalized project dictionary from raw card text and anchors."""
    reg_match = REG_NO_PATTERN.search(card_text or "")
    if not reg_match:
        return None
    reg_no = reg_match.group(1).upper()

    lines = [re.sub(r"\s+", " ", ln).strip() for ln in (card_text or "").splitlines()]
    lines = [ln for ln in lines if ln]

    # Card typically displays: '# P52100011522', project name, promoter name, then metadata labels.
    project_name: str | None = None
    promoter_name: str | None = None
    reg_idx = -1
    for i, line in enumerate(lines):
        if reg_no in line.upper():
            reg_idx = i
            break

    stop_tokens = (
        "state",
        "pincode",
        "district",
        "last modified",
        "certificate",
        "extension certificate",
        "application",
        "find route",
        "view details",
        "view original",
        "view qr",
    )
    if reg_idx >= 0:
        for candidate in lines[reg_idx + 1 :]:
            lower = candidate.lower()
            if any(lower.startswith(tok) for tok in stop_tokens):
                break
            if project_name is None:
                project_name = candidate
            elif promoter_name is None:
                promoter_name = candidate
                break

    if not project_name:
        return None

    detail_url = None
    original_application_url = None
    qr_url = None
    certificate_url = None
    extension_certificate_url = None
    maps_url = None
    route_url = None
    location_text = None

    for link in links:
        label = (link.get("text") or "").strip().lower()
        href = normalize_href(link.get("href"), base_url)
        raw_href = (link.get("href") or "").strip()
        if not href:
            continue

        if "view original" in label or "isoriginal=true" in href.lower():
            original_application_url = href
        elif "view details" in label or "/public/project/view/" in href.lower():
            detail_url = detail_url or href
        elif "view qr" in label or (
            "maharerait.maharashtra.gov.in/project/view/" in href.lower()
        ):
            qr_url = href
        elif "extension certificate" in label:
            extension_certificate_url = href
        elif "view certificate" in label:
            certificate_url = href
        elif "find route" in label or "google.com/maps/dir" in href.lower():
            route_url = href
        elif "google.com/maps" in href.lower() or "maps.google" in href.lower():
            maps_url = maps_url or href
            if not location_text and label and "find route" not in label:
                location_text = clean_text(link.get("text"))
        elif raw_href.startswith("https://maharerait.maharashtra.gov.in/public/project/view/"):
            detail_url = detail_url or href

    lat, lon = extract_coordinates_from_maps_url(maps_url or route_url)
    portal_detail_id = extract_portal_detail_id(detail_url or original_application_url or qr_url)

    state = extract_labeled_value(card_text, "State")
    district = extract_labeled_value(card_text, "District")
    pincode = extract_labeled_value(card_text, "Pincode")
    last_modified = extract_labeled_value(card_text, "Last Modified")
    if pincode and not re.match(r"^\d{5,6}$", pincode):
        pm = re.search(r"\b(\d{6})\b", pincode)
        pincode = pm.group(1) if pm else pincode

    status = None
    if project_type_label:
        if "revoked" in project_type_label.lower():
            status = "Revoked"
        elif "registered" in project_type_label.lower():
            status = "Registered"

    return {
        "registration_number": reg_no,
        "name": project_name,
        "promoter_name": promoter_name,
        "project_type": project_type_label,
        "status": status,
        "state": state,
        "district": district,
        "taluka": location_text,
        "pincode": pincode,
        "location_text": location_text,
        "latitude": lat,
        "longitude": lon,
        "maps_url": maps_url,
        "route_url": route_url,
        "portal_detail_id": portal_detail_id,
        "detail_url": detail_url,
        "original_application_url": original_application_url,
        "qr_url": qr_url,
        "certificate_url": certificate_url,
        "extension_certificate_url": extension_certificate_url,
        "last_modified_on_portal": last_modified,
        "details_extracted": False,
        "raw_card_data": {
            "lines": lines,
            "links": links,
        },
    }


def parse_agent_row_dict(
    *,
    cells: list[str],
    links: list[dict[str, str]],
    base_url: str,
) -> dict[str, Any] | None:
    """Parse one row from the 6-column /agents-search-result HTML table."""
    cleaned_cells = [re.sub(r"\s+", " ", c or "").strip() for c in cells]
    if len(cleaned_cells) < 3:
        return None
    name = clean_text(cleaned_cells[1])
    cert_no = clean_text(cleaned_cells[2])
    if not name or not cert_no:
        return None
    # Skip header rows if accidentally passed
    if "certificate" in cert_no.lower() or "agent name" in name.lower():
        return None

    detail_url = None
    application_url = None
    certificate_url = None
    for link in links:
        href = normalize_href(link.get("href"), base_url)
        label = (link.get("text") or "").strip().lower()
        if not href:
            continue
        if "isoriginal=true" in href.lower():
            application_url = href
        elif "/agent/view/" in href.lower() and not detail_url:
            detail_url = href
        elif "view agent" in label or "certificate" in label:
            certificate_url = href

    return {
        "registration_number": cert_no.upper(),
        "name": name,
        "portal_detail_id": extract_portal_detail_id(detail_url or application_url),
        "detail_url": detail_url,
        "application_url": application_url,
        "certificate_url": certificate_url,
        "raw_data": {"cells": cleaned_cells, "links": links},
    }
