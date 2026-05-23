from __future__ import annotations

import ctypes
import os
from pathlib import Path
from typing import Any

from .schemas import SimulationRequest


ENGINE_STATUS: dict[int, tuple[str, str | None]] = {
    0: ("ok", None),
    10: ("invalid_input", "Defensive validation failed inside the C engine."),
    11: ("allocation_failed", "The C engine could not allocate output arrays."),
    12: ("numeric_error", "The C engine detected NaN, overflow, or invalid rates."),
}

SIMULATION_STATUS: dict[int, tuple[str, str]] = {
    -1: ("not_run", "Simulation did not run because the engine returned an error."),
    0: ("fizzle", "Neutron population reached zero."),
    1: ("critical", "Neutron population reached the configured neutron_limit."),
    2: ("max_time", "Simulation reached the configured max_time."),
    3: ("max_events", "Simulation reached the configured max_events."),
    4: ("max_points", "Simulation reached the configured max_points."),
}


class LibraryLoadError(RuntimeError):
    pass


class _CGillespieInput(ctypes.Structure):
    _fields_ = [
        ("initial_neutrons", ctypes.c_uint64),
        ("lambda_fission", ctypes.c_double),
        ("lambda_absorption", ctypes.c_double),
        ("lambda_escape", ctypes.c_double),
        ("neutrons_per_fission", ctypes.c_uint32),
        ("max_time", ctypes.c_double),
        ("max_events", ctypes.c_uint64),
        ("neutron_limit", ctypes.c_uint64),
        ("max_points", ctypes.c_uint64),
        ("seed", ctypes.c_uint64),
    ]


class _CGillespieResult(ctypes.Structure):
    _fields_ = [
        ("engine_status", ctypes.c_int),
        ("simulation_status", ctypes.c_int),
        ("events", ctypes.c_uint64),
        ("points_count", ctypes.c_uint64),
        ("final_neutrons", ctypes.c_uint64),
        ("final_time", ctypes.c_double),
        ("times", ctypes.POINTER(ctypes.c_double)),
        ("neutrons", ctypes.POINTER(ctypes.c_uint64)),
    ]


def _default_library_path() -> Path:
    return Path(__file__).resolve().parents[1] / "core_c" / "libgillespie.so"


def _status_payload(
    status_map: dict[int, tuple[str, str | None]],
    code: int,
) -> dict[str, Any]:
    label, message = status_map.get(code, ("unknown", "Unknown status code."))
    return {"code": code, "label": label, "message": message}


class GillespieEngine:
    def __init__(self, library_path: str | os.PathLike[str] | None = None) -> None:
        path = Path(
            library_path
            or os.environ.get("GILLESPIE_LIB_PATH")
            or _default_library_path()
        )
        if not path.exists():
            raise LibraryLoadError(f"C library not found: {path}")

        try:
            self._lib = ctypes.CDLL(str(path))
        except OSError as exc:
            raise LibraryLoadError(f"Could not load C library {path}: {exc}") from exc

        self._lib.gillespie_run.argtypes = [
            ctypes.POINTER(_CGillespieInput),
            ctypes.POINTER(_CGillespieResult),
        ]
        self._lib.gillespie_run.restype = ctypes.c_int
        self._lib.gillespie_free_result.argtypes = [
            ctypes.POINTER(_CGillespieResult)
        ]
        self._lib.gillespie_free_result.restype = None

    def run(self, request: SimulationRequest) -> dict[str, Any]:
        if (
            request.lambda_fission is None
            or request.lambda_absorption is None
            or request.lambda_escape is None
            or request.neutrons_per_fission is None
        ):
            raise ValueError("simulation request must be resolved before calling C")

        c_input = _CGillespieInput(
            initial_neutrons=request.initial_neutrons,
            lambda_fission=request.lambda_fission,
            lambda_absorption=request.lambda_absorption,
            lambda_escape=request.lambda_escape,
            neutrons_per_fission=request.neutrons_per_fission,
            max_time=request.max_time,
            max_events=request.max_events,
            neutron_limit=request.neutron_limit,
            max_points=request.max_points,
            seed=request.seed or 0,
        )
        c_result = _CGillespieResult()

        self._lib.gillespie_run(ctypes.byref(c_input), ctypes.byref(c_result))
        try:
            points_count = int(c_result.points_count)
            if points_count > request.max_points:
                raise RuntimeError("C engine returned more points than requested")
            if points_count > 0 and (not c_result.times or not c_result.neutrons):
                raise RuntimeError("C engine returned null series pointers")

            times = [float(c_result.times[index]) for index in range(points_count)]
            neutrons = [
                int(c_result.neutrons[index]) for index in range(points_count)
            ]

            return {
                "simulation_status": _status_payload(
                    SIMULATION_STATUS,
                    int(c_result.simulation_status),
                ),
                "engine_status": _status_payload(
                    ENGINE_STATUS,
                    int(c_result.engine_status),
                ),
                "seed": int(request.seed or 0),
                "summary": {
                    "initial_neutrons": request.initial_neutrons,
                    "final_neutrons": int(c_result.final_neutrons),
                    "events": int(c_result.events),
                    "final_time": float(c_result.final_time),
                    "points_returned": points_count,
                },
                "series": {
                    "time": times,
                    "neutrons": neutrons,
                },
            }
        finally:
            self._lib.gillespie_free_result(ctypes.byref(c_result))
