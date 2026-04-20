#pragma once
#include <string>
#include <vector>
#include <cstdint>

/**
 * One recorded path-planning run.
 */
struct RunRecord {
    std::string           algorithm;
    std::string           map_type;
    int                   rows;
    int                   cols;
    std::vector<std::vector<int>> grid;   // grid[row][col]
    std::pair<int,int>    start;
    std::pair<int,int>    goal;
    std::vector<std::pair<int,int>> path;
    double                elapsed_ms;
    bool                  success;
    int                   path_length;    // number of cells in path
    int64_t               timestamp_ms;  // Unix ms
};

/**
 * Accumulates RunRecords in memory while recording is active.
 * Thread-safe for single-threaded engine use (no mutex needed).
 */
class DataRecorder {
public:
    DataRecorder() = default;

    void start_recording();
    void stop_recording();
    bool is_recording() const { return recording_; }

    /** Add a successful or failed run. */
    void record(RunRecord rec);

    const std::vector<RunRecord>& records() const { return records_; }
    std::size_t count() const { return records_.size(); }

    void clear();

private:
    bool                    recording_ = false;
    std::vector<RunRecord>  records_;
};
