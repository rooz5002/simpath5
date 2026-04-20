#include "MetricsCollector.h"
#include <boost/json.hpp>
#include <cmath>
#include <limits>

namespace json = boost::json;

std::map<std::string, AlgoMetrics>
MetricsCollector::compute(const std::vector<RunRecord>& records) {
    std::map<std::string, AlgoMetrics> out;

    // First pass: accumulate sums
    for (const auto& r : records) {
        auto& m = out[r.algorithm];
        m.algorithm = r.algorithm;
        m.total_runs++;
        if (r.success) {
            m.successes++;
            m.avg_time_ms   += r.elapsed_ms;
            m.avg_path_len  += r.path_length;
            if (m.successes == 1) {
                m.min_time_ms = m.max_time_ms = r.elapsed_ms;
                m.min_path_len = m.max_path_len = r.path_length;
            } else {
                m.min_time_ms  = std::min(m.min_time_ms,  r.elapsed_ms);
                m.max_time_ms  = std::max(m.max_time_ms,  r.elapsed_ms);
                m.min_path_len = std::min(m.min_path_len, (double)r.path_length);
                m.max_path_len = std::max(m.max_path_len, (double)r.path_length);
            }
        }
    }

    // Second pass: finalise averages and std dev
    for (auto& [name, m] : out) {
        m.success_rate = m.total_runs > 0
            ? double(m.successes) / m.total_runs : 0.0;
        if (m.successes > 0) {
            m.avg_time_ms  /= m.successes;
            m.avg_path_len /= m.successes;
        }

        // Std dev of elapsed_ms over successful runs
        double var = 0.0;
        int n = 0;
        for (const auto& r : records) {
            if (r.algorithm == name && r.success) {
                double diff = r.elapsed_ms - m.avg_time_ms;
                var += diff * diff;
                n++;
            }
        }
        m.std_time_ms = n > 1 ? std::sqrt(var / n) : 0.0;
    }

    return out;
}

std::string MetricsCollector::to_json(const std::map<std::string, AlgoMetrics>& metrics) {
    json::array arr;
    for (const auto& [name, m] : metrics) {
        json::object obj;
        obj["algorithm"]    = m.algorithm;
        obj["total_runs"]   = m.total_runs;
        obj["successes"]    = m.successes;
        obj["success_rate"] = m.success_rate;
        obj["avg_time_ms"]  = m.avg_time_ms;
        obj["min_time_ms"]  = m.min_time_ms;
        obj["max_time_ms"]  = m.max_time_ms;
        obj["std_time_ms"]  = m.std_time_ms;
        obj["avg_path_len"] = m.avg_path_len;
        obj["min_path_len"] = m.min_path_len;
        obj["max_path_len"] = m.max_path_len;
        arr.push_back(obj);
    }
    json::object resp;
    resp["type"]    = "metrics";
    resp["metrics"] = arr;
    return json::serialize(resp);
}
