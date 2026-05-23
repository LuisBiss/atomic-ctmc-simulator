# API Contract

The service exposes a parameterized CTMC/Gillespie simulation. Callers may provide effective rates directly. If rates are omitted, the API derives didactic fallback rates from a documented fast-fission reference profile.

## `POST /simulate`

### Request

```json
{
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
  "geometry_model": "infinite_medium_no_leakage",
  "leakage_probability": 0.0,
  "non_leakage_probability": 1.0,
  "max_time": 10.0,
  "max_events": 100000,
  "neutron_limit": 10000,
  "max_points": 5000,
  "seed": 123456789
}
```

`seed` is optional. If absent, the API generates a random unsigned 64-bit seed and returns it in the response.

Model parameters:

- `initial_neutrons`: active neutron count at `t=0`.
- `lambda_fission`: optional effective fission event rate per active neutron; derived from physical fallback when omitted.
- `lambda_absorption`: optional effective non-fission absorption event rate per active neutron; derived from physical fallback when omitted.
- `lambda_escape`: optional effective escape event rate per active neutron; derived from leakage fallback when omitted.
- `neutrons_per_fission`: optional active neutrons produced by one fission event; defaults to `round(nu_u235)`.
- `u235_enrichment_fraction`, `uranium_density_g_cm3`, `u235_atomic_mass_g_mol`, `avogadro_constant`, `neutron_energy_regime`, `neutron_energy_mev`, `neutron_speed_cm_s`, `sigma_f_u235_barns`, `sigma_a_u235_barns`, `nu_u235`, `geometry_model`, `leakage_probability`, and `non_leakage_probability`: physical fallback inputs.

Computational safety parameters:

- `max_time`: maximum simulated time.
- `max_events`: hard event-count cap.
- `neutron_limit`: population threshold for `critical`.
- `max_points`: maximum returned time-series points.

### Response

```json
{
  "simulation_status": {
    "code": 1,
    "label": "critical",
    "message": "Neutron population reached the configured neutron_limit."
  },
  "engine_status": {
    "code": 0,
    "label": "ok",
    "message": null
  },
  "seed": 123456789,
  "fallback": {
    "applied": false,
    "profile": "fast_fission_didactic_no_leakage",
    "fields": [],
    "rate_source": "api_rates",
    "calibration_note": "Fallback didactic profile note."
  },
  "parameters": {
    "initial_neutrons": 1,
    "lambda_fission": 0.8,
    "lambda_absorption": 0.2,
    "lambda_escape": 0.1,
    "neutrons_per_fission": 2
  },
  "physical_parameters": {
    "u235_enrichment_fraction": 0.05,
    "uranium_density_g_cm3": 19.0,
    "u235_atomic_mass_g_mol": 235.043924,
    "avogadro_constant": 6.02214076e23,
    "neutron_energy_regime": "fast",
    "neutron_energy_mev": 2.0,
    "neutron_speed_cm_s": 1956082583.38045,
    "sigma_f_u235_barns": 582.0,
    "sigma_a_u235_barns": 694.0,
    "nu_u235": 2.51,
    "geometry_model": "infinite_medium_no_leakage",
    "leakage_probability": 0.0,
    "non_leakage_probability": 1.0
  },
  "derived_rates": {
    "initial_neutrons": 1,
    "lambda_fission": 2768553530.697513,
    "lambda_absorption": 532708930.4431544,
    "lambda_escape": 0.0,
    "neutrons_per_fission": 3
  },
  "limits": {
    "max_time": 10.0,
    "max_events": 100000,
    "neutron_limit": 10000,
    "max_points": 5000,
    "request_wall_time_limit_seconds": 2.0
  },
  "performance": {
    "engine_elapsed_ms": 0.1
  },
  "summary": {
    "initial_neutrons": 1,
    "final_neutrons": 10000,
    "events": 8421,
    "final_time": 3.7281,
    "points_returned": 5000
  },
  "series": {
    "time": [0.0, 0.0021, 0.0034],
    "neutrons": [1, 2, 3]
  }
}
```

## Simulation Status Codes

- `-1 = not_run`: engine error prevented simulation.
- `0 = fizzle`: population reached `0`.
- `1 = critical`: population reached or exceeded `neutron_limit`.
- `2 = max_time`: simulation reached `max_time`.
- `3 = max_events`: simulation reached `max_events`.
- `4 = max_points`: simulation reached `max_points`.

## Engine Status Codes

- `0 = ok`: C engine completed.
- `10 = invalid_input`: defensive C validation failed.
- `11 = allocation_failed`: C allocation failed.
- `12 = numeric_error`: C detected NaN, overflow, or invalid numeric state.

## HTTP Status Codes

- `200`: simulation returned successfully.
- `422`: FastAPI/Pydantic rejected request input.
- `500`: C engine returned an unexpected error after API validation.
- `503`: C shared library is unavailable.
