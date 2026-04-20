#pragma once

#include "map/GridMap.h"
#include "map/MapType.h"
#include "planner/PlannerRegistry.h"
#include "license/LicenseManager.h"
#include "license/FeatureGate.h"
#include "data/DataRecorder.h"
#include "data/MetricsCollector.h"
#include "data/DatasetExporter.h"
#include "data/BenchmarkRunner.h"
#include <string>

#ifndef SIMPATH_HMAC_SECRET
#define SIMPATH_HMAC_SECRET "CHANGE_ME_BEFORE_RELEASE_SIMPATH4_SECRET"
#endif

class Engine {
public:
    Engine(const std::string& methods_dir);

    std::string handle(const std::string& json_msg);

    const license::LicenseResult& license() const { return gate_.current(); }

private:
    // ── Existing handlers ─────────────────────────────────────────────────────
    std::string handle_ping();
    std::string handle_list_algorithms();
    std::string handle_set_grid(const std::string& json_msg);
    std::string handle_set_obstacle(const std::string& json_msg);
    std::string handle_find_path(const std::string& json_msg);
    std::string handle_get_license();
    std::string handle_activate_license(const std::string& json_msg);
    std::string handle_upload_plugin(const std::string& json_msg);
    std::string handle_reload_plugins();

    // ── Phase 4: Data & Analytics handlers ───────────────────────────────────
    std::string handle_start_recording();
    std::string handle_stop_recording();
    std::string handle_get_recordings();    // returns count + status
    std::string handle_export_dataset(const std::string& json_msg);  // format: csv|json
    std::string handle_get_metrics();
    std::string handle_clear_recordings();
    std::string handle_run_benchmark(const std::string& json_msg);

    // ── Members ───────────────────────────────────────────────────────────────
    std::string              methods_dir_;
    GridMap                  map_;
    PlannerRegistry          registry_;
    license::LicenseManager  license_mgr_;
    license::FeatureGate     gate_;
    DataRecorder             recorder_;
    BenchmarkRunner          benchmark_;
};
