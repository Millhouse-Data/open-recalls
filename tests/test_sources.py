"""Offline unit tests for all five government recall parsers."""

from __future__ import annotations

import gzip
import json
from typing import Any

import pytest

from open_recalls import (
    HttpClient,
    SourceError,
    fetch_canada_recalls,
    fetch_eu_safety_gate,
    fetch_rappelconso,
    fetch_uk_opss,
    fetch_us_nhtsa,
    fetch_us_nhtsa_campaign,
    fetch_us_nhtsa_vehicle,
)


def make_client(handler: Any) -> HttpClient:
    return HttpClient(transport=handler)


def test_eu_safety_gate_parses_and_paginates() -> None:
    calls: list[dict[str, Any]] = []

    def transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float):
        assert method == "POST"
        payload = json.loads((body or b"{}").decode("utf-8"))
        calls.append(payload)
        page = payload["page"]
        if page == "0":
            data = {
                "content": [
                    {
                        "id": 10119897,
                        "reference": "SR/03716/26",
                        "publicationDate": "2026-12-16T10:56:49.830+00:00",
                        "product": {
                            "name": "Rain cover for buggies",
                            "nameSpecific": "Universal rain cover",
                            "brands": [{"brandName": "AcmeBaby"}],
                        },
                        "risk": {"riskType": [{"key": "riskType.chemical", "name": "CHEMICAL"}]},
                        "corrigendum": None,
                    }
                ],
                "last": False,
            }
        else:
            data = {
                "content": [
                    {
                        "id": 10119898,
                        "reference": "SR/03717/26",
                        "publicationDate": "2026-12-15T09:00:00+00:00",
                        "product": {"name": "Toy car", "nameSpecific": "Mini Racer", "brands": []},
                        "risk": {"riskType": [{"name": "CHOKING"}]},
                    }
                ],
                "last": True,
            }
        return 200, {"Content-Type": "application/json"}, json.dumps(data).encode("utf-8")

    notices = fetch_eu_safety_gate(limit=2, client=make_client(transport))
    assert len(notices) == 2
    assert len(calls) == 2
    assert notices[0].notice_id == "SR/03716/26"
    assert notices[0].brand == "AcmeBaby"
    assert notices[0].hazards == ("CHEMICAL",)
    assert notices[0].url == "https://ec.europa.eu/safety-gate-alerts/screen/webReport/alertDetail/10119897?lang=en"
    assert notices[0].to_dict()["country"] == "EU"


def test_rappelconso_filters_rapex_mirrors_and_redacts_contacts() -> None:
    def transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float):
        assert method == "GET"
        payload = {
            "total_count": 2,
            "results": [
                {
                    "id": 50119,
                    "numero_fiche": "a12/00262/21",
                    "numero_version": 0,
                    "lien_vers_la_fiche_rappel": "https://rappel.conso.gouv.fr/fiche-rappel/50119/rapex",
                    "date_publication": "2026-12-11T10:00:00+00:00",
                    "libelle": "rapex mirror",
                },
                {
                    "id": 24375,
                    "numero_fiche": "2026-12-0018",
                    "numero_version": 2,
                    "date_publication": "2026-12-11T11:37:20+00:00",
                    "libelle": "fromage de chevre",
                    "categorie_produit": "alimentation",
                    "sous_categorie_produit": "lait et produits laitiers",
                    "marque_produit": "ferme test",
                    "modeles_ou_references": "buche 200g",
                    "identification_produits": "3770017360356$tous les lots$ddm$2026-12-30",
                    "motif_rappel": "presence listeria¤contacter jean@ferme.fr",
                    "risques_encourus": "Listeria monocytogenes|Intoxication",
                    "conduites_a_tenir_par_le_consommateur": "Ne plus consommer|Appeler le 06 12 34 56 78",
                    "modalites_de_compensation": "Remboursement",
                    "lien_vers_la_fiche_rappel": "https://rappel.conso.gouv.fr/fiche-rappel/24375/interne",
                },
            ],
        }
        compressed = gzip.compress(json.dumps(payload).encode("utf-8"))
        return 200, {"Content-Encoding": "gzip"}, compressed

    notices = fetch_rappelconso(limit=5, client=make_client(transport))
    assert len(notices) == 1
    n = notices[0]
    assert n.notice_id == "2026-12-0018"
    assert n.published_at is not None and n.published_at.hour == 10
    assert "jean@ferme.fr" not in n.summary
    assert "[email redacted]" in n.summary
    assert "06 12 34 56 78" not in n.remedy
    assert n.identifiers == ("3770017360356 / tous les lots",)
    assert n.hazards == ("Listeria monocytogenes", "Intoxication")


def test_uk_opss_parses_results_and_unwraps_safelinks() -> None:
    def transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float):
        assert "filter_format=product_safety_alert_report_recall" in url
        payload = {
            "total": 1,
            "results": [
                {
                    "title": "Product Safety Report: Forgevio Induction Grill (2611-0194)",
                    "link": "/product-safety-alerts-reports-recalls/product-safety-report-forgevio-2611-0194",
                    "description": (
                        "Fire risk. See https://eur02.safelinks.protection.outlook.com/"
                        "?url=https%3A%2F%2Fwww.gov.uk%2Fguidance&data=05%7C02%7C"
                        "staff%40businessandtrade.gov.uk%7C123"
                    ),
                    "public_timestamp": "2026-12-16T09:31:58Z",
                    "product_category": "electrical-appliances-equipment",
                    "product_risk_level": "serious",
                    "product_measure_type": ["removal-of-listing-by-online-marketplace"],
                }
            ],
        }
        return 200, {}, json.dumps(payload).encode("utf-8")

    notices = fetch_uk_opss(limit=1, client=make_client(transport))
    assert len(notices) == 1
    n = notices[0]
    assert n.notice_id == "2611-0194"
    assert n.country == "GB"
    assert n.risk_level == "serious"
    assert n.url == "https://www.gov.uk/product-safety-alerts-reports-recalls/product-safety-report-forgevio-2611-0194"
    assert "staff@businessandtrade.gov.uk" not in n.summary
    assert "https://www.gov.uk/guidance" in n.summary


def test_canada_recalls_filters_ymyl_and_redacts_merchant_email() -> None:
    def transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float):
        payload = [
            {
                "NID": "1001",
                "Title": "Cannabis oil recall",
                "URL": "https://recalls-rappels.canada.ca/en/alert-recall/1001",
                "Organization": "Controlled substances and cannabis",
                "Product": "Oil",
                "Issue": "Labeling",
                "What you should do": "Return it.",
                "Category": "Cannabis",
                "Recall class": "Class 1",
                "Last updated": "2026-12-12",
                "Archived": "0",
            },
            {
                "NID": "1002",
                "Title": "Frozen berries recalled due to Norovirus",
                "URL": "https://recalls-rappels.canada.ca/en/alert-recall/1002",
                "Organization": "CFIA",
                "Product": "Frozen Berries",
                "Issue": "Norovirus",
                "What you should do": "Contact seller@example.com or 1-800-555-0199.",
                "Category": "Food",
                "Recall class": "Class 1",
                "Last updated": "2026-12-11",
                "Archived": "0",
            },
        ]
        return 200, {}, json.dumps(payload).encode("utf-8")

    notices = fetch_canada_recalls(limit=10, client=make_client(transport))
    assert len(notices) == 1
    assert notices[0].notice_id == "1002"
    assert "seller@example.com" not in notices[0].remedy
    assert "1-800-555-0199" not in notices[0].remedy


def test_us_nhtsa_socrata_and_vehicle_endpoints() -> None:
    def transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float):
        if "data.transportation.gov" in url:
            data = [
                {
                    "nhtsa_id": "26V100000",
                    "subject": "Passenger Air Bag May Not Deploy",
                    "manufacturer": "Ford Motor Company",
                    "component": "AIR BAGS",
                    "report_received_date": "2026-12-01T00:00:00.000",
                    "potentially_affected": "1200",
                    "recall_link": {"url": "https://www.nhtsa.gov/recalls?nhtsaId=26V100000"},
                    "do_not_drive_advisory": "true",
                }
            ]
            return 200, {}, json.dumps(data).encode("utf-8")
        data = {
            "Count": 1,
            "results": [
                {
                    "NHTSACampaignNumber": "20V314000",
                    "Make": "HONDA",
                    "Model": "ACCORD",
                    "ModelYear": "2020",
                    "Component": "FUEL SYSTEM",
                    "Manufacturer": "Honda (American Honda Motor Co.)",
                    "Summary": "Fuel pump may fail.",
                    "Consequence": "Engine stall.",
                    "Remedy": "Dealers will replace the fuel pump.",
                    "ReportReceivedDate": "28/05/2020",
                    "PotentialNumberofUnitsAffected": 136000,
                    "parkIt": False,
                    "parkOutSide": False,
                }
            ],
        }
        return 200, {}, json.dumps(data).encode("utf-8")

    client = make_client(transport)
    socrata = fetch_us_nhtsa(limit=1, client=client)
    assert socrata[0].notice_id == "26V100000"
    assert socrata[0].affected_units == 1200
    assert socrata[0].risk_level == "urgent"

    veh = fetch_us_nhtsa_vehicle("Honda", "Accord", 2020, client=client)
    assert veh[0].notice_id == "20V314000"
    assert veh[0].published_at is not None and veh[0].published_at.year == 2020

    camp = fetch_us_nhtsa_campaign("20V314000", client=client)
    assert camp[0].brand == "HONDA"


def test_http_error_raises_source_error() -> None:
    def failing_transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float):
        return 503, {}, b"Service Unavailable"

    with pytest.raises(SourceError) as exc_info:
        fetch_uk_opss(limit=1, client=make_client(failing_transport))
    assert exc_info.value.status_code == 503
