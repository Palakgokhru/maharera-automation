"""Unit tests for pure MahaRERA card/row parsing helpers."""

from app.automation.parsers import (
    extract_coordinates_from_maps_url,
    extract_page_info,
    extract_portal_detail_id,
    extract_total_results,
    parse_agent_row_dict,
    parse_project_card_dict,
)


def test_extract_totals_and_pages():
    sample = "Showing Final 132 Result   Pages 1 of 14"
    assert extract_total_results(sample) == 132
    assert extract_page_info(sample) == (1, 14)

    sample_commas = "Showing Final 49,810 Result   Pages 2 of 4981"
    assert extract_total_results(sample_commas) == 49810
    assert extract_page_info(sample_commas) == (2, 4981)


def test_extract_coordinates_and_detail_id():
    maps_url = "https://www.google.com/maps/search/?api=1&query=18.678912,73.681234"
    lat, lon = extract_coordinates_from_maps_url(maps_url)
    assert lat == 18.678912
    assert lon == 73.681234

    detail_url = "https://maharerait.maharashtra.gov.in/public/project/view/1629"
    assert extract_portal_detail_id(detail_url) == "1629"
    assert extract_portal_detail_id("https://maharerait.maharashtra.gov.in/agent/view/4521") == "4521"


def test_parse_project_card_dict():
    card_text = """
    # P52100011522
    LODHA BELMONDO ASHBRIDGE D, E
    Macrotech Developers Limited
    Mawal
    Find Route
    State
    MAHARASHTRA
    Pincode
    412101
    District
    Pune
    Last Modified
    2026-10-15
    Certificate
    Extension Certificate
    N/A
    """
    links = [
        {"text": "Mawal", "href": "https://www.google.com/maps/search/?api=1&query=18.6789,73.6812"},
        {"text": "Find Route", "href": "https://www.google.com/maps/dir/?destination=18.6789,73.6812"},
        {"text": "View Details", "href": "https://maharerait.maharashtra.gov.in/public/project/view/1629"},
        {"text": "View Original Application", "href": "https://maharerait.maharashtra.gov.in/public/project/view/1629?isOriginal=true"},
        {"text": "View QR", "href": "https://maharerait.maharashtra.gov.in/project/view/1629"},
    ]
    parsed = parse_project_card_dict(
        card_text=card_text,
        links=links,
        base_url="https://www.maharera.maharashtra.gov.in/projects-search-result",
        project_type_label="Registered Projects",
    )
    assert parsed is not None
    assert parsed["registration_number"] == "P52100011522"
    assert parsed["name"] == "LODHA BELMONDO ASHBRIDGE D, E"
    assert parsed["promoter_name"] == "Macrotech Developers Limited"
    assert parsed["state"] == "MAHARASHTRA"
    assert parsed["pincode"] == "412101"
    assert parsed["district"] == "Pune"
    assert parsed["portal_detail_id"] == "1629"
    assert parsed["latitude"] == 18.6789
    assert parsed["longitude"] == 73.6812
    assert parsed["status"] == "Registered"
    assert parsed["extension_certificate_url"] is None


def test_parse_project_card_missing_fields_preserved_as_none():
    parsed = parse_project_card_dict(
        card_text="# P51800099999\nMinimal Tower\n",
        links=[],
        base_url="https://www.maharera.maharashtra.gov.in/projects-search-result",
    )
    assert parsed is not None
    assert parsed["promoter_name"] is None
    assert parsed["pincode"] is None
    assert parsed["detail_url"] is None
    assert parsed["latitude"] is None


def test_parse_agent_row_dict():
    row = parse_agent_row_dict(
        cells=["1", "Sunrise Realty Advisory", "A51800012345", "View", "View", "View Agent"],
        links=[
            {"text": "View", "href": "https://maharerait.maharashtra.gov.in/agent/view/9876"},
            {"text": "View", "href": "https://maharerait.maharashtra.gov.in/agent/view/9876?isOriginal=true"},
            {"text": "View Agent", "href": "#"},
        ],
        base_url="https://www.maharera.maharashtra.gov.in/agents-search-result",
    )
    assert row is not None
    assert row["registration_number"] == "A51800012345"
    assert row["name"] == "Sunrise Realty Advisory"
    assert row["portal_detail_id"] == "9876"
    assert row["application_url"] == "https://maharerait.maharashtra.gov.in/agent/view/9876?isOriginal=true"
    assert row["certificate_url"] is None
