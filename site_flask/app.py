from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from flask import Flask, Response, jsonify, render_template, request


DEFAULT_API_BASE_URL = os.environ.get("ATOMIC_API_BASE_URL", "http://127.0.0.1:8000")
API_TIMEOUT_SECONDS = float(os.environ.get("ATOMIC_SITE_API_TIMEOUT_SECONDS", "10"))

STATUS_ASSETS = {
    "idle": "/static/assets/status/idle.svg",
    "fizzle": "/static/assets/status/fizzle.svg",
    "critical": "/static/assets/status/critical.svg",
    "max_time": "/static/assets/status/max_time.svg",
    "max_events": "/static/assets/status/max_events.svg",
    "max_points": "/static/assets/status/max_points.svg",
    "not_run": "/static/assets/status/not_run.svg",
    "error": "/static/assets/status/error.svg",
}

PHYSICAL_PRESETS: dict[str, dict[str, Any]] = {
    "fast_no_leakage": {
        "label": "Fissão rápida sem vazamento",
        "description": "Perfil didático padrão: U-235 a 5%, nêutrons rápidos e meio infinito.",
        "values": {
            "initial_neutrons": 1,
            "u235_enrichment_fraction": 0.05,
            "uranium_density_g_cm3": 19.0,
            "u235_atomic_mass_g_mol": 235.043924,
            "avogadro_constant": 6.02214076e23,
            "neutron_energy_regime": "fast",
            "neutron_energy_mev": 2.0,
            "sigma_f_u235_barns": 582.0,
            "sigma_a_u235_barns": 694.0,
            "nu_u235": 2.51,
            "geometry_model": "infinite_medium_no_leakage",
            "leakage_probability": 0.0,
            "non_leakage_probability": 1.0,
            "max_time": 10.0,
            "max_events": 100_000,
            "neutron_limit": 5_000,
            "max_points": 10_000,
        },
    },
    "fast_with_leakage": {
        "label": "Fissão rápida com vazamento didático",
        "description": "Mesmo perfil físico, mas com probabilidade de vazamento para demonstrar escape.",
        "values": {
            "initial_neutrons": 1,
            "u235_enrichment_fraction": 0.05,
            "uranium_density_g_cm3": 19.0,
            "u235_atomic_mass_g_mol": 235.043924,
            "avogadro_constant": 6.02214076e23,
            "neutron_energy_regime": "fast",
            "neutron_energy_mev": 2.0,
            "sigma_f_u235_barns": 582.0,
            "sigma_a_u235_barns": 694.0,
            "nu_u235": 2.51,
            "geometry_model": "finite_medium_didactic_leakage",
            "leakage_probability": 0.15,
            "non_leakage_probability": 0.85,
            "max_time": 10.0,
            "max_events": 100_000,
            "neutron_limit": 5_000,
            "max_points": 10_000,
        },
    },
    "manual_api_rates": {
        "label": "Taxas efetivas manuais",
        "description": "Usa lambdas pequenos para demonstrações visuais controladas.",
        "values": {
            "initial_neutrons": 1,
            "lambda_fission": 0.8,
            "lambda_absorption": 0.2,
            "lambda_escape": 0.1,
            "neutrons_per_fission": 2,
            "u235_enrichment_fraction": 0.05,
            "uranium_density_g_cm3": 19.0,
            "u235_atomic_mass_g_mol": 235.043924,
            "avogadro_constant": 6.02214076e23,
            "neutron_energy_regime": "fast",
            "neutron_energy_mev": 2.0,
            "sigma_f_u235_barns": 582.0,
            "sigma_a_u235_barns": 694.0,
            "nu_u235": 2.51,
            "geometry_model": "manual_effective_rates",
            "leakage_probability": 0.0,
            "non_leakage_probability": 1.0,
            "max_time": 10.0,
            "max_events": 100_000,
            "neutron_limit": 10_000,
            "max_points": 5_000,
        },
    },
}


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index() -> str:
        return render_template(
            "index.html",
            default_api_base_url=DEFAULT_API_BASE_URL,
            presets=PHYSICAL_PRESETS,
            status_assets=STATUS_ASSETS,
        )

    @app.get("/config")
    def config() -> Response:
        return jsonify(
            {
                "api_base_url": DEFAULT_API_BASE_URL,
                "api_timeout_seconds": API_TIMEOUT_SECONDS,
                "presets": PHYSICAL_PRESETS,
                "status_assets": STATUS_ASSETS,
            }
        )

    @app.get("/health-proxy")
    def health_proxy() -> tuple[Response, int]:
        return _api_request("GET", "/health", None)

    @app.post("/simulate")
    def simulate_proxy() -> tuple[Response, int]:
        payload = request.get_json(silent=True) or {}
        return _api_request("POST", "/simulate", payload)

    return app


def _api_request(
    method: str,
    path: str,
    payload: dict[str, Any] | None,
) -> tuple[Response, int]:
    api_url = f"{DEFAULT_API_BASE_URL.rstrip('/')}{path}"
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    api_request = urllib.request.Request(
        api_url,
        data=data,
        headers={"Content-Type": "application/json"},
        method=method,
    )

    try:
        with urllib.request.urlopen(api_request, timeout=API_TIMEOUT_SECONDS) as response:
            body = json.loads(response.read().decode("utf-8"))
            return jsonify(body), response.status
    except urllib.error.HTTPError as exc:
        body = json.loads(exc.read().decode("utf-8"))
        return jsonify(body), exc.code
    except Exception as exc:
        return (
            jsonify(
                {
                    "detail": {
                        "message": "Flask site could not reach the FastAPI service.",
                        "api_url": api_url,
                        "error": str(exc),
                    }
                }
            ),
            502,
        )


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
