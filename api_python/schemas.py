from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from .settings import (
    DEFAULT_INITIAL_NEUTRONS,
    DEFAULT_AVOGADRO_CONSTANT,
    DEFAULT_GEOMETRY_MODEL,
    DEFAULT_LAMBDA_ABSORPTION,
    DEFAULT_LAMBDA_ESCAPE,
    DEFAULT_LAMBDA_FISSION,
    DEFAULT_MAX_EVENTS,
    DEFAULT_MAX_POINTS,
    DEFAULT_MAX_TIME,
    DEFAULT_NEUTRON_ENERGY_MEV,
    DEFAULT_NEUTRON_ENERGY_REGIME,
    DEFAULT_NEUTRON_SPEED_CM_S,
    DEFAULT_NEUTRONS_PER_FISSION,
    DEFAULT_NEUTRON_LIMIT,
    DEFAULT_NON_LEAKAGE_PROBABILITY,
    DEFAULT_LEAKAGE_PROBABILITY,
    DEFAULT_NU_U235,
    DEFAULT_SIGMA_A_U235_BARNS,
    DEFAULT_SIGMA_F_U235_BARNS,
    DEFAULT_U235_ATOMIC_MASS_G_MOL,
    DEFAULT_U235_ENRICHMENT_FRACTION,
    DEFAULT_URANIUM_DENSITY_G_CM3,
    UINT64_MAX,
    VPS_MAX_EVENTS,
    VPS_MAX_INITIAL_NEUTRONS,
    VPS_MAX_NEUTRONS_PER_FISSION,
    VPS_MAX_NEUTRON_LIMIT,
    VPS_MAX_POINTS,
    VPS_MAX_TIME,
)


class SimulationRequest(BaseModel):
    initial_neutrons: int = Field(
        DEFAULT_INITIAL_NEUTRONS,
        ge=1,
        le=VPS_MAX_INITIAL_NEUTRONS,
    )
    lambda_fission: Optional[float] = Field(
        float(DEFAULT_LAMBDA_FISSION) if DEFAULT_LAMBDA_FISSION is not None else None,
        ge=0.0,
        allow_inf_nan=False,
    )
    lambda_absorption: Optional[float] = Field(
        (
            float(DEFAULT_LAMBDA_ABSORPTION)
            if DEFAULT_LAMBDA_ABSORPTION is not None
            else None
        ),
        ge=0.0,
        allow_inf_nan=False,
    )
    lambda_escape: Optional[float] = Field(
        float(DEFAULT_LAMBDA_ESCAPE) if DEFAULT_LAMBDA_ESCAPE is not None else None,
        ge=0.0,
        allow_inf_nan=False,
    )
    neutrons_per_fission: Optional[int] = Field(
        (
            int(DEFAULT_NEUTRONS_PER_FISSION)
            if DEFAULT_NEUTRONS_PER_FISSION is not None
            else None
        ),
        ge=1,
        le=VPS_MAX_NEUTRONS_PER_FISSION,
    )
    max_time: float = Field(
        DEFAULT_MAX_TIME,
        gt=0.0,
        le=VPS_MAX_TIME,
        allow_inf_nan=False,
    )
    max_events: int = Field(DEFAULT_MAX_EVENTS, ge=1, le=VPS_MAX_EVENTS)
    neutron_limit: int = Field(DEFAULT_NEUTRON_LIMIT, ge=1, le=VPS_MAX_NEUTRON_LIMIT)
    max_points: int = Field(DEFAULT_MAX_POINTS, ge=1, le=VPS_MAX_POINTS)
    seed: Optional[int] = Field(default=None, ge=0, le=UINT64_MAX)
    u235_enrichment_fraction: float = Field(
        DEFAULT_U235_ENRICHMENT_FRACTION,
        gt=0.0,
        le=1.0,
        allow_inf_nan=False,
    )
    uranium_density_g_cm3: float = Field(
        DEFAULT_URANIUM_DENSITY_G_CM3,
        gt=0.0,
        allow_inf_nan=False,
    )
    u235_atomic_mass_g_mol: float = Field(
        DEFAULT_U235_ATOMIC_MASS_G_MOL,
        gt=0.0,
        allow_inf_nan=False,
    )
    avogadro_constant: float = Field(
        DEFAULT_AVOGADRO_CONSTANT,
        gt=0.0,
        allow_inf_nan=False,
    )
    neutron_energy_regime: str = Field(DEFAULT_NEUTRON_ENERGY_REGIME)
    neutron_energy_mev: float = Field(
        DEFAULT_NEUTRON_ENERGY_MEV,
        gt=0.0,
        allow_inf_nan=False,
    )
    neutron_speed_cm_s: float = Field(
        DEFAULT_NEUTRON_SPEED_CM_S,
        gt=0.0,
        allow_inf_nan=False,
    )
    sigma_f_u235_barns: float = Field(
        DEFAULT_SIGMA_F_U235_BARNS,
        ge=0.0,
        allow_inf_nan=False,
    )
    sigma_a_u235_barns: float = Field(
        DEFAULT_SIGMA_A_U235_BARNS,
        ge=0.0,
        allow_inf_nan=False,
    )
    nu_u235: float = Field(DEFAULT_NU_U235, gt=0.0, allow_inf_nan=False)
    geometry_model: str = Field(DEFAULT_GEOMETRY_MODEL)
    leakage_probability: float = Field(
        DEFAULT_LEAKAGE_PROBABILITY,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    )
    non_leakage_probability: float = Field(
        DEFAULT_NON_LEAKAGE_PROBABILITY,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    )

    @field_validator("lambda_fission", "lambda_absorption", "lambda_escape")
    @classmethod
    def reject_negative_zero_noise(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and value < 0.0:
            raise ValueError("rates must be non-negative")
        return value

    @model_validator(mode="after")
    def validate_rate_sum(self) -> "SimulationRequest":
        rates = [self.lambda_fission, self.lambda_absorption, self.lambda_escape]
        if all(rate is not None for rate in rates) and sum(rates) <= 0.0:
            raise ValueError("at least one transition rate must be greater than zero")
        if self.neutron_energy_regime not in {"fast", "thermal"}:
            raise ValueError("neutron_energy_regime must be 'fast' or 'thermal'")
        return self


class StatusModel(BaseModel):
    code: int
    label: str
    message: str | None = None


class SimulationSummary(BaseModel):
    initial_neutrons: int
    final_neutrons: int
    events: int
    final_time: float
    points_returned: int


class SimulationSeries(BaseModel):
    time: list[float]
    neutrons: list[int]


class EffectiveParameters(BaseModel):
    initial_neutrons: int
    lambda_fission: float
    lambda_absorption: float
    lambda_escape: float
    neutrons_per_fission: int


class PhysicalParameters(BaseModel):
    u235_enrichment_fraction: float
    uranium_density_g_cm3: float
    u235_atomic_mass_g_mol: float
    avogadro_constant: float
    neutron_energy_regime: str
    neutron_energy_mev: float
    neutron_speed_cm_s: float
    sigma_f_u235_barns: float
    sigma_a_u235_barns: float
    nu_u235: float
    geometry_model: str
    leakage_probability: float
    non_leakage_probability: float


class AppliedLimits(BaseModel):
    max_time: float
    max_events: int
    neutron_limit: int
    max_points: int
    request_wall_time_limit_seconds: float


class FallbackMetadata(BaseModel):
    applied: bool
    profile: str
    fields: list[str]
    rate_source: str
    calibration_note: str


class PerformanceMetadata(BaseModel):
    engine_elapsed_ms: float


class SimulationResponse(BaseModel):
    simulation_status: StatusModel
    engine_status: StatusModel
    seed: int
    fallback: FallbackMetadata
    parameters: EffectiveParameters
    physical_parameters: PhysicalParameters
    derived_rates: EffectiveParameters
    limits: AppliedLimits
    performance: PerformanceMetadata
    summary: SimulationSummary
    series: SimulationSeries
