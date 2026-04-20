#include "BenchmarkRunner.h"
#include <boost/json.hpp>
#include <chrono>
#include <iostream>

namespace json = boost::json;

BenchmarkRunner::BenchmarkRunner(PlannerRegistry& registry)
    : registry_(registry) {}

std::vector<RunRecord> BenchmarkRunner::run(
    const std::vector<BenchmarkEnv>& envs,
    const std::vector<std::string>&  algo_names,
    int runs_per_pair)
{
    std::vector<RunRecord> results;

    for (const auto& env : envs) {
        for (const auto& algo : algo_names) {
            IPathPlanner* planner = registry_.get(algo);
            if (!planner) {
                std::cerr << "[BenchmarkRunner] unknown algorithm: " << algo << "\n";
                continue;
            }

            // Best-of runs_per_pair: collect all, keep all for averaging
            for (int run = 0; run < runs_per_pair; ++run) {
                GridMap map;
                map.resize(env.rows, env.cols);
                for (int x = 0; x < env.rows; ++x)
                    for (int y = 0; y < env.cols; ++y)
                        map.set_cell(x, y, env.grid[x][y]);

                Point start{env.start.first, env.start.second};
                Point goal {env.goal.first,  env.goal.second};

                RunRecord rec;
                rec.algorithm  = algo;
                rec.map_type   = map_type_to_string(planner->map_type());
                rec.rows       = env.rows;
                rec.cols       = env.cols;
                rec.grid       = env.grid;
                rec.start      = env.start;
                rec.goal       = env.goal;

                try {
                    auto t0 = std::chrono::high_resolution_clock::now();
                    PathResult pr = planner->find_path(map, start, goal);
                    auto t1 = std::chrono::high_resolution_clock::now();
                    rec.elapsed_ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
                    rec.success    = true;
                    for (const auto& p : pr.path)
                        rec.path.emplace_back(p.first, p.second);
                } catch (const std::exception& e) {
                    rec.success    = false;
                    rec.elapsed_ms = 0.0;
                    std::cerr << "[BenchmarkRunner] " << algo
                              << " on " << env.name << ": " << e.what() << "\n";
                }
                results.push_back(std::move(rec));
            }
        }
    }
    return results;
}

std::vector<BenchmarkEnv> BenchmarkRunner::parse_envs(const std::string& json_str) {
    std::vector<BenchmarkEnv> envs;
    try {
        auto jv  = json::parse(json_str);
        auto arr = jv.as_array();
        for (const auto& item : arr) {
            const auto& obj = item.as_object();
            BenchmarkEnv env;
            env.name  = std::string(obj.at("name").as_string());
            env.rows  = (int)obj.at("rows").as_int64();
            env.cols  = (int)obj.at("cols").as_int64();

            const auto& garr = obj.at("grid").as_array();
            for (const auto& row : garr) {
                std::vector<int> r;
                for (const auto& cell : row.as_array())
                    r.push_back((int)cell.as_int64());
                env.grid.push_back(r);
            }

            const auto& sarr = obj.at("start").as_array();
            env.start = {(int)sarr[0].as_int64(), (int)sarr[1].as_int64()};
            const auto& garr2 = obj.at("goal").as_array();
            env.goal  = {(int)garr2[0].as_int64(), (int)garr2[1].as_int64()};

            envs.push_back(std::move(env));
        }
    } catch (const std::exception& e) {
        std::cerr << "[BenchmarkRunner] parse_envs error: " << e.what() << "\n";
    }
    return envs;
}
