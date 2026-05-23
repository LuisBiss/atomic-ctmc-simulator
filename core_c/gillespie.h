#ifndef GILLESPIE_H
#define GILLESPIE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    G_ENGINE_OK = 0,
    G_ENGINE_INVALID_INPUT = 10,
    G_ENGINE_ALLOCATION_FAILED = 11,
    G_ENGINE_NUMERIC_ERROR = 12
} GillespieEngineStatus;

typedef enum {
    G_SIMULATION_NOT_RUN = -1,
    G_SIMULATION_FIZZLE = 0,
    G_SIMULATION_CRITICAL = 1,
    G_SIMULATION_MAX_TIME = 2,
    G_SIMULATION_MAX_EVENTS = 3,
    G_SIMULATION_MAX_POINTS = 4
} GillespieSimulationStatus;

typedef struct {
    uint64_t initial_neutrons;
    double lambda_fission;
    double lambda_absorption;
    double lambda_escape;
    uint32_t neutrons_per_fission;
    double max_time;
    uint64_t max_events;
    uint64_t neutron_limit;
    uint64_t max_points;
    uint64_t seed;
} GillespieInput;

typedef struct {
    int engine_status;
    int simulation_status;
    uint64_t events;
    uint64_t points_count;
    uint64_t final_neutrons;
    double final_time;
    double *times;
    uint64_t *neutrons;
} GillespieResult;

int gillespie_run(const GillespieInput *input, GillespieResult *result);
void gillespie_free_result(GillespieResult *result);
const char *gillespie_engine_status_label(int status);
const char *gillespie_simulation_status_label(int status);

#ifdef __cplusplus
}
#endif

#endif

