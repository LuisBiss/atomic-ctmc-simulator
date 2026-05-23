from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .schemas import SimulationRequest
from .settings import (
    BARN_TO_CM2,
    DEFAULT_GEOMETRY_MODEL,
    DEFAULT_LEAKAGE_PROBABILITY,
    DEFAULT_NON_LEAKAGE_PROBABILITY,
    DEFAULT_NEUTRON_ENERGY_MEV,
    DEFAULT_NEUTRON_ENERGY_REGIME,
    DEFAULT_NEUTRON_SPEED_CM_S,
    DEFAULT_SIGMA_A_U235_BARNS,
    DEFAULT_SIGMA_F_U235_BARNS,
    DEFAULT_U235_ATOMIC_MASS_G_MOL,
    DEFAULT_U235_ENRICHMENT_FRACTION,
    DEFAULT_URANIUM_DENSITY_G_CM3,
    DEFAULT_AVOGADRO_CONSTANT,
    DEFAULT_NU_U235,
    FALLBACK_CALIBRATION_NOTE,
    FALLBACK_PROFILE_NAME,
    PHYSICAL_FALLBACK_FIELDS,
    RATE_FIELDS,
)


@dataclass(frozen=True)
class ResolvedSimulation:
    request: SimulationRequest
    fallback_fields: list[str]
    rate_source: str
    physical_parameters: dict[str, Any]
    derived_rates: dict[str, float]


def _number_density_u235_atoms_cm3(request: SimulationRequest) -> float:
    return (
        request.uranium_density_g_cm3
        * request.u235_enrichment_fraction
        / request.u235_atomic_mass_g_mol
        * request.avogadro_constant
    )


def derive_effective_rates(request: SimulationRequest) -> dict[str, float]:
    number_density = _number_density_u235_atoms_cm3(request)
    sigma_fission_cm2 = request.sigma_f_u235_barns * BARN_TO_CM2
    sigma_absorption_cm2 = request.sigma_a_u235_barns * BARN_TO_CM2
    sigma_capture_cm2 = max(sigma_absorption_cm2 - sigma_fission_cm2, 0.0)

    non_leakage = max(0.0, min(1.0, request.non_leakage_probability))
    leakage = max(0.0, min(1.0, request.leakage_probability))
    neutron_speed = request.neutron_speed_cm_s

    lambda_fission = neutron_speed * number_density * sigma_fission_cm2 * non_leakage
    lambda_absorption = neutron_speed * number_density * sigma_capture_cm2 * non_leakage
    lambda_escape = neutron_speed * number_density * sigma_absorption_cm2 * leakage

    return {
        "lambda_fission": lambda_fission,
        "lambda_absorption": lambda_absorption,
        "lambda_escape": lambda_escape,
    }


def physical_parameter_payload(request: SimulationRequest) -> dict[str, Any]:
    return {
        "u235_enrichment_fraction": request.u235_enrichment_fraction,
        "uranium_density_g_cm3": request.uranium_density_g_cm3,
        "u235_atomic_mass_g_mol": request.u235_atomic_mass_g_mol,
        "avogadro_constant": request.avogadro_constant,
        "neutron_energy_regime": request.neutron_energy_regime,
        "neutron_energy_mev": request.neutron_energy_mev,
        "neutron_speed_cm_s": request.neutron_speed_cm_s,
        "sigma_f_u235_barns": request.sigma_f_u235_barns,
        "sigma_a_u235_barns": request.sigma_a_u235_barns,
        "nu_u235": request.nu_u235,
        "geometry_model": request.geometry_model,
        "leakage_probability": request.leakage_probability,
        "non_leakage_probability": request.non_leakage_probability,
    }


def resolve_simulation_request(request: SimulationRequest) -> ResolvedSimulation:
    provided_fields = request.model_fields_set
    fallback_fields = sorted(PHYSICAL_FALLBACK_FIELDS - provided_fields)
    derived_rates = derive_effective_rates(request)

    if all(getattr(request, field) is not None for field in RATE_FIELDS):
        rate_source = "api_rates"
    else:
        rate_source = "derived_from_physical_parameters"

    lambda_fission = (
        request.lambda_fission
        if request.lambda_fission is not None
        else derived_rates["lambda_fission"]
    )
    lambda_absorption = (
        request.lambda_absorption
        if request.lambda_absorption is not None
        else derived_rates["lambda_absorption"]
    )
    lambda_escape = (
        request.lambda_escape
        if request.lambda_escape is not None
        else derived_rates["lambda_escape"]
    )
    neutrons_per_fission = (
        request.neutrons_per_fission
        if request.neutrons_per_fission is not None
        else max(1, round(request.nu_u235))
    )

    resolved_request = request.model_copy(
        update={
            "lambda_fission": lambda_fission,
            "lambda_absorption": lambda_absorption,
            "lambda_escape": lambda_escape,
            "neutrons_per_fission": neutrons_per_fission,
        }
    )

    return ResolvedSimulation(
        request=resolved_request,
        fallback_fields=fallback_fields,
        rate_source=rate_source,
        physical_parameters=physical_parameter_payload(resolved_request),
        derived_rates=derived_rates,
    )


def fallback_metadata(fallback_fields: list[str], rate_source: str) -> dict[str, Any]:
    return {
        "applied": bool(fallback_fields),
        "profile": FALLBACK_PROFILE_NAME,
        "fields": fallback_fields,
        "rate_source": rate_source,
        "calibration_note": FALLBACK_CALIBRATION_NOTE,
    }


def fallback_defaults_payload() -> dict[str, Any]:
    return {
        "profile": FALLBACK_PROFILE_NAME,
        "calibration_note": FALLBACK_CALIBRATION_NOTE,
        "initial_neutrons": 1,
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

