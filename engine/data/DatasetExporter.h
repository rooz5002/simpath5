#pragma once
#include "DataRecorder.h"
#include <string>
#include <vector>

/**
 * Exports recorded runs to CSV or JSON-encoded numpy-compatible format.
 * CSV: one row per run, grid serialised as flat comma-separated ints.
 * JSON-NPZ: structured JSON readable by the Python training tool.
 */
class DatasetExporter {
public:
    /** Returns CSV text (header + rows). */
    static std::string to_csv(const std::vector<RunRecord>& records);

    /**
     * Returns a JSON string carrying all fields needed by the
     * Python training tool to reconstruct numpy arrays.
     * Format: {"type":"dataset","records":[{...}, ...]}
     */
    static std::string to_json(const std::vector<RunRecord>& records);
};
