#pragma once
#include "DataRecorder.h"
#include "../planner/PlannerRegistry.h"
#include "../map/GridMap.h"
#include <string>
#include <vector>

struct BenchmarkEnv {
    std::string           name;
    int                   rows;
    int                   cols;
    std::vector<std::vector<int>> grid;
    std::pair<int,int>    start;
    std::pair<int,int>    goal;
};

struct BenchmarkResult {
    std::string           env_name;
    std::vector<RunRecord> records;   // one per algorithm
};

/**
 * Runs each algorithm in the registry against a set of environments.
 * Returns one RunRecord per (env, algorithm) pair.
 */
class BenchmarkRunner {
public:
    BenchmarkRunner(PlannerRegistry& registry);

    /**
     * Run all algorithms in `algo_names` against `envs`.
     * Repeats `runs_per_pair` times to get stable timing.
     */
    std::vector<RunRecord> run(
        const std::vector<BenchmarkEnv>& envs,
        const std::vector<std::string>&  algo_names,
        int runs_per_pair = 3
    );

    /**
     * Parse environments from a JSON array string.
     * Each element: {"name":..., "rows":..., "cols":...,
     *                "grid":[[...]], "start":[r,c], "goal":[r,c]}
     */
    static std::vector<BenchmarkEnv> parse_envs(const std::string& json_str);

private:
    PlannerRegistry& registry_;
};
