#pragma once
#include "DataRecorder.h"
#include <string>
#include <map>
#include <vector>

struct AlgoMetrics {
    std::string algorithm;
    int         total_runs    = 0;
    int         successes     = 0;
    double      success_rate  = 0.0;   // 0–1
    double      avg_time_ms   = 0.0;
    double      min_time_ms   = 0.0;
    double      max_time_ms   = 0.0;
    double      std_time_ms   = 0.0;
    double      avg_path_len  = 0.0;
    double      min_path_len  = 0.0;
    double      max_path_len  = 0.0;
};

class MetricsCollector {
public:
    /** Compute per-algorithm metrics from a set of records. */
    static std::map<std::string, AlgoMetrics>
    compute(const std::vector<RunRecord>& records);

    /** Serialise metrics to a JSON string. */
    static std::string to_json(const std::map<std::string, AlgoMetrics>& metrics);
};
