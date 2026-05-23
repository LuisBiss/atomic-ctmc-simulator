from __future__ import annotations

import os
import secrets
import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .gillespie_ctypes import GillespieEngine, LibraryLoadError
from .physics import (
    fallback_metadata,
    resolve_simulation_request,
)
from .schemas import SimulationRequest, SimulationResponse
from .settings import (
    LIMIT_PARAMETER_FIELDS,
    VPS_REQUEST_WALL_TIME_LIMIT_SECONDS,
    configured_fallback_parameters,
    configured_resource_limits,
)


app = FastAPI(
    title="Atomic CTMC Simulator API",
    version="0.1.0",
    description="Parameterized CTMC/Gillespie simulator backed by a C shared library.",
)

cors_origins = [
    origin.strip()
    for origin in os.environ.get("CORS_ALLOW_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

engine_load_error: str | None = None
try:
    engine: GillespieEngine | None = GillespieEngine()
except LibraryLoadError as exc:
    engine = None
    engine_load_error = str(exc)


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "atomic-ctmc-simulator", "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok" if engine is not None else "degraded",
        "engine_loaded": engine is not None,
        "engine_error": engine_load_error,
    }


@app.get("/limits")
def limits() -> dict[str, object]:
    return {
        "fallback": configured_fallback_parameters(),
        "resource_limits": configured_resource_limits(),
    }


@app.post("/simulate", response_model=SimulationResponse)
def simulate(request: SimulationRequest) -> SimulationResponse:
    if engine is None:
        raise HTTPException(
            status_code=503,
            detail={
                "message": "C simulation library is not available.",
                "engine_error": engine_load_error,
            },
        )

    resolved = resolve_simulation_request(request)
    resolved_request = resolved.request
    provided_fields = request.model_fields_set
    limit_fallback_fields = sorted(LIMIT_PARAMETER_FIELDS - provided_fields)
    seed = (
        resolved_request.seed
        if resolved_request.seed is not None
        else secrets.randbits(64)
    )
    seeded_request = resolved_request.model_copy(update={"seed": seed})
    started = time.perf_counter()
    result = engine.run(seeded_request)
    engine_elapsed_ms = (time.perf_counter() - started) * 1000.0

    if result["engine_status"]["code"] != 0:
        raise HTTPException(
            status_code=500,
            detail={
                "message": "C simulation engine returned an error.",
                "engine_status": result["engine_status"],
            },
        )

    result["fallback"] = fallback_metadata(
        resolved.fallback_fields,
        resolved.rate_source,
    )
    result["parameters"] = {
        "initial_neutrons": seeded_request.initial_neutrons,
        "lambda_fission": seeded_request.lambda_fission,
        "lambda_absorption": seeded_request.lambda_absorption,
        "lambda_escape": seeded_request.lambda_escape,
        "neutrons_per_fission": seeded_request.neutrons_per_fission,
    }
    result["physical_parameters"] = resolved.physical_parameters
    result["derived_rates"] = {
        "initial_neutrons": seeded_request.initial_neutrons,
        "lambda_fission": resolved.derived_rates["lambda_fission"],
        "lambda_absorption": resolved.derived_rates["lambda_absorption"],
        "lambda_escape": resolved.derived_rates["lambda_escape"],
        "neutrons_per_fission": max(1, round(seeded_request.nu_u235)),
    }
    result["limits"] = {
        "max_time": seeded_request.max_time,
        "max_events": seeded_request.max_events,
        "neutron_limit": seeded_request.neutron_limit,
        "max_points": seeded_request.max_points,
        "request_wall_time_limit_seconds": VPS_REQUEST_WALL_TIME_LIMIT_SECONDS,
    }
    result["performance"] = {
        "engine_elapsed_ms": engine_elapsed_ms,
    }
    if limit_fallback_fields:
        result["engine_status"]["message"] = (
            result["engine_status"]["message"]
            or f"Default limits applied for: {', '.join(limit_fallback_fields)}."
        )

    return SimulationResponse.model_validate(result)
