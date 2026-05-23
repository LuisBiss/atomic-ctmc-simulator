from __future__ import annotations

from site_flask.app import PHYSICAL_PRESETS, app


def test_flask_index_renders() -> None:
    with app.test_client() as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "Simulador Gillespie" in response.text
    assert "preset-select" in response.text


def test_flask_config_contains_presets_and_assets() -> None:
    with app.test_client() as client:
        response = client.get("/config")
    assert response.status_code == 200
    body = response.get_json()
    assert "fast_no_leakage" in body["presets"]
    assert "fizzle" in body["status_assets"]
    assert body["presets"]["fast_no_leakage"]["values"]["u235_enrichment_fraction"] == 0.05


def test_physical_presets_are_distinct() -> None:
    no_leakage = PHYSICAL_PRESETS["fast_no_leakage"]["values"]
    with_leakage = PHYSICAL_PRESETS["fast_with_leakage"]["values"]
    assert no_leakage["leakage_probability"] == 0.0
    assert with_leakage["leakage_probability"] > 0.0
