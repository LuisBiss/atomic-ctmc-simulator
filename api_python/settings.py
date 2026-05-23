from __future__ import annotations

import os
from math import sqrt


def _env_int(name: str, default: int) -> int:
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    return int(raw_value)


def _env_float(name: str, default: float) -> float:
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    return float(raw_value)


UINT64_MAX = 2**64 - 1
BARN_TO_CM2 = 1e-24
MEV_TO_J = 1.602176634e-13
NEUTRON_MASS_KG = 1.67492749804e-27

FALLBACK_PROFILE_NAME = os.environ.get(
    "ATOMIC_FALLBACK_PROFILE_NAME",
    "fast_fission_didactic_no_leakage",
)
FALLBACK_CALIBRATION_NOTE = os.environ.get(
    "ATOMIC_FALLBACK_CALIBRATION_NOTE",
    (
        "Fallback didático de fissão rápida sem vazamento geométrico. "
        "Use apenas para apresentação de CTMC/Gillespie; não é calibração "
        "de criticidade ou projeto nuclear."
    ),
)

DEFAULT_INITIAL_NEUTRONS = _env_int("ATOMIC_DEFAULT_INITIAL_NEUTRONS", 1)
DEFAULT_LAMBDA_FISSION = os.environ.get("ATOMIC_DEFAULT_LAMBDA_FISSION")
DEFAULT_LAMBDA_ABSORPTION = os.environ.get("ATOMIC_DEFAULT_LAMBDA_ABSORPTION")
DEFAULT_LAMBDA_ESCAPE = os.environ.get("ATOMIC_DEFAULT_LAMBDA_ESCAPE")

DEFAULT_U235_ENRICHMENT_FRACTION = _env_float(
    "ATOMIC_DEFAULT_U235_ENRICHMENT_FRACTION",
    0.05,
)
DEFAULT_URANIUM_DENSITY_G_CM3 = _env_float(
    "ATOMIC_DEFAULT_URANIUM_DENSITY_G_CM3",
    19.0,
)
DEFAULT_U235_ATOMIC_MASS_G_MOL = _env_float(
    "ATOMIC_DEFAULT_U235_ATOMIC_MASS_G_MOL",
    235.043924,
)
DEFAULT_AVOGADRO_CONSTANT = _env_float(
    "ATOMIC_DEFAULT_AVOGADRO_CONSTANT",
    6.02214076e23,
)
DEFAULT_NEUTRON_ENERGY_REGIME = os.environ.get(
    "ATOMIC_DEFAULT_NEUTRON_ENERGY_REGIME",
    "fast",
)
DEFAULT_NEUTRON_ENERGY_MEV = _env_float(
    "ATOMIC_DEFAULT_NEUTRON_ENERGY_MEV",
    2.0,
)
DEFAULT_NEUTRON_SPEED_CM_S = _env_float(
    "ATOMIC_DEFAULT_NEUTRON_SPEED_CM_S",
    sqrt(2.0 * DEFAULT_NEUTRON_ENERGY_MEV * MEV_TO_J / NEUTRON_MASS_KG) * 100.0,
)
DEFAULT_SIGMA_F_U235_BARNS = _env_float("ATOMIC_DEFAULT_SIGMA_F_U235_BARNS", 582.0)
DEFAULT_SIGMA_A_U235_BARNS = _env_float("ATOMIC_DEFAULT_SIGMA_A_U235_BARNS", 694.0)
DEFAULT_NU_U235 = _env_float("ATOMIC_DEFAULT_NU_U235", 2.51)
DEFAULT_GEOMETRY_MODEL = os.environ.get(
    "ATOMIC_DEFAULT_GEOMETRY_MODEL",
    "infinite_medium_no_leakage",
)
DEFAULT_LEAKAGE_PROBABILITY = _env_float("ATOMIC_DEFAULT_LEAKAGE_PROBABILITY", 0.0)
DEFAULT_NON_LEAKAGE_PROBABILITY = _env_float(
    "ATOMIC_DEFAULT_NON_LEAKAGE_PROBABILITY",
    1.0,
)
DEFAULT_NEUTRONS_PER_FISSION = os.environ.get("ATOMIC_DEFAULT_NEUTRONS_PER_FISSION")

DEFAULT_MAX_TIME = _env_float("ATOMIC_DEFAULT_MAX_TIME", 10.0)
DEFAULT_MAX_EVENTS = _env_int("ATOMIC_DEFAULT_MAX_EVENTS", 100_000)
DEFAULT_NEUTRON_LIMIT = _env_int("ATOMIC_DEFAULT_NEUTRON_LIMIT", 10_000)
DEFAULT_MAX_POINTS = _env_int("ATOMIC_DEFAULT_MAX_POINTS", 5_000)

VPS_MAX_INITIAL_NEUTRONS = _env_int("ATOMIC_VPS_MAX_INITIAL_NEUTRONS", 10_000_000)
VPS_MAX_NEUTRONS_PER_FISSION = _env_int("ATOMIC_VPS_MAX_NEUTRONS_PER_FISSION", 64)
VPS_MAX_TIME = _env_float("ATOMIC_VPS_MAX_TIME", 1_000_000.0)
VPS_MAX_EVENTS = _env_int("ATOMIC_VPS_MAX_EVENTS", 5_000_000)
VPS_MAX_NEUTRON_LIMIT = _env_int("ATOMIC_VPS_MAX_NEUTRON_LIMIT", 10_000_000)
VPS_MAX_POINTS = _env_int("ATOMIC_VPS_MAX_POINTS", 100_000)
VPS_REQUEST_WALL_TIME_LIMIT_SECONDS = _env_float(
    "ATOMIC_VPS_REQUEST_WALL_TIME_LIMIT_SECONDS",
    2.0,
)

RATE_FIELDS = frozenset(
    {
        "lambda_fission",
        "lambda_absorption",
        "lambda_escape",
    }
)

PHYSICAL_FALLBACK_FIELDS = frozenset(
    {
        "initial_neutrons",
        "neutrons_per_fission",
        "u235_enrichment_fraction",
        "uranium_density_g_cm3",
        "u235_atomic_mass_g_mol",
        "avogadro_constant",
        "neutron_energy_regime",
        "neutron_energy_mev",
        "neutron_speed_cm_s",
        "sigma_f_u235_barns",
        "sigma_a_u235_barns",
        "nu_u235",
        "geometry_model",
        "leakage_probability",
        "non_leakage_probability",
    }
)

LIMIT_PARAMETER_FIELDS = frozenset(
    {
        "max_time",
        "max_events",
        "neutron_limit",
        "max_points",
    }
)


def configured_resource_limits() -> dict[str, int | float]:
    return {
        "vps_max_initial_neutrons": VPS_MAX_INITIAL_NEUTRONS,
        "vps_max_neutrons_per_fission": VPS_MAX_NEUTRONS_PER_FISSION,
        "vps_max_time": VPS_MAX_TIME,
        "vps_max_events": VPS_MAX_EVENTS,
        "vps_max_neutron_limit": VPS_MAX_NEUTRON_LIMIT,
        "vps_max_points": VPS_MAX_POINTS,
        "vps_request_wall_time_limit_seconds": VPS_REQUEST_WALL_TIME_LIMIT_SECONDS,
    }


def configured_fallback_parameters() -> dict[str, int | float | str]:
    return {
        "profile": FALLBACK_PROFILE_NAME,
        "calibration_note": FALLBACK_CALIBRATION_NOTE,
        "initial_neutrons": DEFAULT_INITIAL_NEUTRONS,
        "lambda_fission": DEFAULT_LAMBDA_FISSION,
        "lambda_absorption": DEFAULT_LAMBDA_ABSORPTION,
        "lambda_escape": DEFAULT_LAMBDA_ESCAPE,
        "neutrons_per_fission": DEFAULT_NEUTRONS_PER_FISSION,
        "u235_enrichment_fraction": DEFAULT_U235_ENRICHMENT_FRACTION,
        "uranium_density_g_cm3": DEFAULT_URANIUM_DENSITY_G_CM3,
        "u235_atomic_mass_g_mol": DEFAULT_U235_ATOMIC_MASS_G_MOL,
        "avogadro_constant": DEFAULT_AVOGADRO_CONSTANT,
        "neutron_energy_regime": DEFAULT_NEUTRON_ENERGY_REGIME,
        "neutron_energy_mev": DEFAULT_NEUTRON_ENERGY_MEV,
        "neutron_speed_cm_s": DEFAULT_NEUTRON_SPEED_CM_S,
        "sigma_f_u235_barns": DEFAULT_SIGMA_F_U235_BARNS,
        "sigma_a_u235_barns": DEFAULT_SIGMA_A_U235_BARNS,
        "nu_u235": DEFAULT_NU_U235,
        "geometry_model": DEFAULT_GEOMETRY_MODEL,
        "leakage_probability": DEFAULT_LEAKAGE_PROBABILITY,
        "non_leakage_probability": DEFAULT_NON_LEAKAGE_PROBABILITY,
    }
