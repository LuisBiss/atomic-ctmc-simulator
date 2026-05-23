#include "gillespie.h"

#include <assert.h>
#include <stdio.h>

static GillespieInput base_input(void)
{
    GillespieInput input = {
        .initial_neutrons = 1,
        .lambda_fission = 0.0,
        .lambda_absorption = 1.0,
        .lambda_escape = 0.0,
        .neutrons_per_fission = 2,
        .max_time = 10.0,
        .max_events = 100,
        .neutron_limit = 100,
        .max_points = 100,
        .seed = 123456789ULL,
    };
    return input;
}

static void test_fizzle(void)
{
    GillespieInput input = base_input();
    GillespieResult result;

    assert(gillespie_run(&input, &result) == G_ENGINE_OK);
    assert(result.engine_status == G_ENGINE_OK);
    assert(result.simulation_status == G_SIMULATION_FIZZLE);
    assert(result.events == 1);
    assert(result.final_neutrons == 0);
    assert(result.points_count == 2);
    gillespie_free_result(&result);
}

static void test_critical(void)
{
    GillespieInput input = base_input();
    input.lambda_fission = 1.0;
    input.lambda_absorption = 0.0;
    input.neutrons_per_fission = 3;
    input.neutron_limit = 3;

    GillespieResult result;
    assert(gillespie_run(&input, &result) == G_ENGINE_OK);
    assert(result.simulation_status == G_SIMULATION_CRITICAL);
    assert(result.events == 1);
    assert(result.final_neutrons == 3);
    gillespie_free_result(&result);
}

static void test_initial_critical(void)
{
    GillespieInput input = base_input();
    input.initial_neutrons = 10;
    input.neutron_limit = 10;

    GillespieResult result;
    assert(gillespie_run(&input, &result) == G_ENGINE_OK);
    assert(result.simulation_status == G_SIMULATION_CRITICAL);
    assert(result.events == 0);
    assert(result.points_count == 1);
    assert(result.final_neutrons == 10);
    gillespie_free_result(&result);
}

static void test_max_events(void)
{
    GillespieInput input = base_input();
    input.lambda_fission = 1.0;
    input.lambda_absorption = 0.0;
    input.neutrons_per_fission = 1;
    input.max_events = 3;

    GillespieResult result;
    assert(gillespie_run(&input, &result) == G_ENGINE_OK);
    assert(result.simulation_status == G_SIMULATION_MAX_EVENTS);
    assert(result.events == 3);
    assert(result.final_neutrons == 1);
    gillespie_free_result(&result);
}

static void test_max_time(void)
{
    GillespieInput input = base_input();
    input.lambda_absorption = 0.000000000001;
    input.max_time = 0.000000001;

    GillespieResult result;
    assert(gillespie_run(&input, &result) == G_ENGINE_OK);
    assert(result.simulation_status == G_SIMULATION_MAX_TIME);
    assert(result.events == 0);
    assert(result.final_time == input.max_time);
    gillespie_free_result(&result);
}

static void test_max_points(void)
{
    GillespieInput input = base_input();
    input.max_points = 1;

    GillespieResult result;
    assert(gillespie_run(&input, &result) == G_ENGINE_OK);
    assert(result.simulation_status == G_SIMULATION_MAX_POINTS);
    assert(result.events == 0);
    assert(result.points_count == 1);
    gillespie_free_result(&result);
}

static void test_invalid_input(void)
{
    GillespieInput input = base_input();
    input.lambda_absorption = 0.0;

    GillespieResult result;
    assert(gillespie_run(&input, &result) == G_ENGINE_INVALID_INPUT);
    assert(result.engine_status == G_ENGINE_INVALID_INPUT);
    assert(result.simulation_status == G_SIMULATION_NOT_RUN);
    gillespie_free_result(&result);
}

int main(void)
{
    test_fizzle();
    test_critical();
    test_initial_critical();
    test_max_events();
    test_max_time();
    test_max_points();
    test_invalid_input();

    puts("core_c tests passed");
    return 0;
}

