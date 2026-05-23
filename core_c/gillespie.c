#include "gillespie.h"

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static void reset_result(GillespieResult *result)
{
    if (result == NULL) {
        return;
    }

    memset(result, 0, sizeof(*result));
    result->engine_status = G_ENGINE_OK;
    result->simulation_status = G_SIMULATION_NOT_RUN;
}

static int finish_result(
    GillespieResult *result,
    int engine_status,
    int simulation_status,
    uint64_t events,
    uint64_t points_count,
    double final_time,
    uint64_t final_neutrons)
{
    result->engine_status = engine_status;
    result->simulation_status = simulation_status;
    result->events = events;
    result->points_count = points_count;
    result->final_time = final_time;
    result->final_neutrons = final_neutrons;
    return engine_status;
}

static int is_valid_input(const GillespieInput *input)
{
    if (input == NULL) {
        return 0;
    }

    if (input->initial_neutrons == 0 ||
        input->neutrons_per_fission == 0 ||
        input->max_events == 0 ||
        input->neutron_limit == 0 ||
        input->max_points == 0) {
        return 0;
    }

    if (!isfinite(input->lambda_fission) ||
        !isfinite(input->lambda_absorption) ||
        !isfinite(input->lambda_escape) ||
        input->lambda_fission < 0.0 ||
        input->lambda_absorption < 0.0 ||
        input->lambda_escape < 0.0) {
        return 0;
    }

    const double rate_sum =
        input->lambda_fission + input->lambda_absorption + input->lambda_escape;
    if (!isfinite(rate_sum) || rate_sum <= 0.0) {
        return 0;
    }

    if (!isfinite(input->max_time) || input->max_time <= 0.0) {
        return 0;
    }

    return 1;
}

static uint64_t splitmix64_next(uint64_t *state)
{
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

static double uniform_open_01(uint64_t *state)
{
    const uint64_t value = splitmix64_next(state) >> 11;
    return ((double)value + 1.0) * (1.0 / 9007199254740993.0);
}

static int allocate_series(const GillespieInput *input, GillespieResult *result)
{
    if (input->max_points > (uint64_t)(SIZE_MAX / sizeof(double)) ||
        input->max_points > (uint64_t)(SIZE_MAX / sizeof(uint64_t))) {
        return 0;
    }

    result->times = calloc((size_t)input->max_points, sizeof(double));
    result->neutrons = calloc((size_t)input->max_points, sizeof(uint64_t));
    if (result->times == NULL || result->neutrons == NULL) {
        free(result->times);
        free(result->neutrons);
        result->times = NULL;
        result->neutrons = NULL;
        return 0;
    }

    return 1;
}

static void store_point(
    GillespieResult *result,
    uint64_t index,
    double time,
    uint64_t neutrons)
{
    result->times[index] = time;
    result->neutrons[index] = neutrons;
}

int gillespie_run(const GillespieInput *input, GillespieResult *result)
{
    if (result == NULL) {
        return G_ENGINE_INVALID_INPUT;
    }

    reset_result(result);

    if (!is_valid_input(input)) {
        return finish_result(
            result,
            G_ENGINE_INVALID_INPUT,
            G_SIMULATION_NOT_RUN,
            0,
            0,
            0.0,
            0);
    }

    if (!allocate_series(input, result)) {
        return finish_result(
            result,
            G_ENGINE_ALLOCATION_FAILED,
            G_SIMULATION_NOT_RUN,
            0,
            0,
            0.0,
            0);
    }

    uint64_t rng_state = input->seed;
    uint64_t events = 0;
    uint64_t points_count = 0;
    uint64_t neutrons = input->initial_neutrons;
    double time = 0.0;

    store_point(result, points_count++, time, neutrons);

    if (neutrons >= input->neutron_limit) {
        return finish_result(
            result,
            G_ENGINE_OK,
            G_SIMULATION_CRITICAL,
            events,
            points_count,
            time,
            neutrons);
    }

    const double rate_sum =
        input->lambda_fission + input->lambda_absorption + input->lambda_escape;

    for (;;) {
        if (events >= input->max_events) {
            return finish_result(
                result,
                G_ENGINE_OK,
                G_SIMULATION_MAX_EVENTS,
                events,
                points_count,
                time,
                neutrons);
        }

        if (points_count >= input->max_points) {
            return finish_result(
                result,
                G_ENGINE_OK,
                G_SIMULATION_MAX_POINTS,
                events,
                points_count,
                time,
                neutrons);
        }

        const double total_rate = (double)neutrons * rate_sum;
        if (!isfinite(total_rate) || total_rate <= 0.0) {
            return finish_result(
                result,
                G_ENGINE_NUMERIC_ERROR,
                G_SIMULATION_NOT_RUN,
                events,
                points_count,
                time,
                neutrons);
        }

        const double dt = -log(uniform_open_01(&rng_state)) / total_rate;
        if (!isfinite(dt) || dt < 0.0) {
            return finish_result(
                result,
                G_ENGINE_NUMERIC_ERROR,
                G_SIMULATION_NOT_RUN,
                events,
                points_count,
                time,
                neutrons);
        }

        const double next_time = time + dt;
        if (!isfinite(next_time) || next_time >= input->max_time) {
            time = input->max_time;
            store_point(result, points_count++, time, neutrons);
            return finish_result(
                result,
                G_ENGINE_OK,
                G_SIMULATION_MAX_TIME,
                events,
                points_count,
                time,
                neutrons);
        }

        time = next_time;
        const double event_selector = uniform_open_01(&rng_state) * rate_sum;

        if (event_selector < input->lambda_fission) {
            const uint64_t increment = (uint64_t)input->neutrons_per_fission - 1U;
            if (increment > UINT64_MAX - neutrons) {
                return finish_result(
                    result,
                    G_ENGINE_NUMERIC_ERROR,
                    G_SIMULATION_NOT_RUN,
                    events,
                    points_count,
                    time,
                    neutrons);
            }
            neutrons += increment;
        } else {
            if (neutrons == 0) {
                return finish_result(
                    result,
                    G_ENGINE_NUMERIC_ERROR,
                    G_SIMULATION_NOT_RUN,
                    events,
                    points_count,
                    time,
                    neutrons);
            }
            neutrons -= 1U;
        }

        events++;
        store_point(result, points_count++, time, neutrons);

        if (neutrons == 0) {
            return finish_result(
                result,
                G_ENGINE_OK,
                G_SIMULATION_FIZZLE,
                events,
                points_count,
                time,
                neutrons);
        }

        if (neutrons >= input->neutron_limit) {
            return finish_result(
                result,
                G_ENGINE_OK,
                G_SIMULATION_CRITICAL,
                events,
                points_count,
                time,
                neutrons);
        }
    }
}

void gillespie_free_result(GillespieResult *result)
{
    if (result == NULL) {
        return;
    }

    free(result->times);
    free(result->neutrons);
    result->times = NULL;
    result->neutrons = NULL;
    result->points_count = 0;
}

const char *gillespie_engine_status_label(int status)
{
    switch (status) {
    case G_ENGINE_OK:
        return "ok";
    case G_ENGINE_INVALID_INPUT:
        return "invalid_input";
    case G_ENGINE_ALLOCATION_FAILED:
        return "allocation_failed";
    case G_ENGINE_NUMERIC_ERROR:
        return "numeric_error";
    default:
        return "unknown";
    }
}

const char *gillespie_simulation_status_label(int status)
{
    switch (status) {
    case G_SIMULATION_NOT_RUN:
        return "not_run";
    case G_SIMULATION_FIZZLE:
        return "fizzle";
    case G_SIMULATION_CRITICAL:
        return "critical";
    case G_SIMULATION_MAX_TIME:
        return "max_time";
    case G_SIMULATION_MAX_EVENTS:
        return "max_events";
    case G_SIMULATION_MAX_POINTS:
        return "max_points";
    default:
        return "unknown";
    }
}

