from __future__ import annotations

import pytest
from pydantic import ValidationError

from api_python.main import engine, health, limits, simulate
from api_python.schemas import SimulationRequest


BASE_PAYLOAD = {
    "initial_neutrons": 1,
    "lambda_fission": 0.8,
    "lambda_absorption": 0.2,
    "lambda_escape": 0.1,
    "neutrons_per_fission": 2,
    "max_time": 10.0,
    "max_events": 100_000,
    "neutron_limit": 10_000,
    "max_points": 5_000,
}


def require_engine() -> None:
    if engine is None:
        pytest.skip("C library is not built; run `make core` first")


def test_health_shape() -> None:
    body = health()
    assert "engine_loaded" in body


def test_rejects_zero_rate_sum() -> None:
    payload = {
        **BASE_PAYLOAD,
        "lambda_fission": 0.0,
        "lambda_absorption": 0.0,
        "lambda_escape": 0.0,
    }
    with pytest.raises(ValidationError):
        SimulationRequest(**payload)


def test_generates_seed_when_missing() -> None:
    require_engine()
    body = simulate(SimulationRequest(**BASE_PAYLOAD)).model_dump()
    assert isinstance(body["seed"], int)
    assert body["seed"] >= 0
    assert body["series"]["time"][0] == 0.0
    assert body["summary"]["initial_neutrons"] == BASE_PAYLOAD["initial_neutrons"]


def test_explicit_seed_is_reproducible() -> None:
    require_engine()
    payload = {**BASE_PAYLOAD, "seed": 42}
    first = simulate(SimulationRequest(**payload)).model_dump()
    second = simulate(SimulationRequest(**payload)).model_dump()
    assert first["series"] == second["series"]
    assert first["seed"] == 42


def test_physical_fallback_derives_rates() -> None:
    require_engine()
    body = simulate(SimulationRequest(seed=123)).model_dump()
    assert body["fallback"]["applied"] is True
    assert body["fallback"]["profile"] == "fast_fission_didactic_no_leakage"
    assert body["fallback"]["rate_source"] == "derived_from_physical_parameters"
    assert body["parameters"]["lambda_fission"] > 0
    assert body["parameters"]["lambda_absorption"] > 0
    assert body["parameters"]["lambda_escape"] == 0
    assert body["physical_parameters"]["neutron_energy_regime"] == "fast"
    assert body["physical_parameters"]["geometry_model"] == "infinite_medium_no_leakage"


def test_limits_endpoint_shape() -> None:
    body = limits()
    assert "fallback" in body
    assert "resource_limits" in body
    assert body["fallback"]["u235_enrichment_fraction"] == 0.05
    assert body["resource_limits"]["vps_max_events"] > 0
