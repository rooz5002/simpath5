#include "DataRecorder.h"
#include <chrono>

void DataRecorder::start_recording() {
    recording_ = true;
}

void DataRecorder::stop_recording() {
    recording_ = false;
}

void DataRecorder::record(RunRecord rec) {
    if (!recording_) return;
    if (rec.timestamp_ms == 0) {
        rec.timestamp_ms = std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::system_clock::now().time_since_epoch()
        ).count();
    }
    rec.path_length = static_cast<int>(rec.path.size());
    records_.push_back(std::move(rec));
}

void DataRecorder::clear() {
    records_.clear();
}
