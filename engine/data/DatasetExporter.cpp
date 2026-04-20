#include "DatasetExporter.h"
#include <boost/json.hpp>
#include <sstream>

namespace json = boost::json;

std::string DatasetExporter::to_csv(const std::vector<RunRecord>& records) {
    std::ostringstream ss;
    ss << "timestamp_ms,algorithm,map_type,rows,cols,start_r,start_c,"
          "goal_r,goal_c,success,elapsed_ms,path_length,path,grid\n";

    for (const auto& r : records) {
        ss << r.timestamp_ms << ","
           << r.algorithm    << ","
           << r.map_type     << ","
           << r.rows         << ","
           << r.cols         << ","
           << r.start.first  << ","
           << r.start.second << ","
           << r.goal.first   << ","
           << r.goal.second  << ","
           << (r.success ? "1" : "0") << ","
           << r.elapsed_ms   << ","
           << r.path_length  << ",\"";

        // Path as semicolon-separated x:y pairs
        for (std::size_t i = 0; i < r.path.size(); ++i) {
            if (i) ss << ";";
            ss << r.path[i].first << ":" << r.path[i].second;
        }
        ss << "\",\"";

        // Grid as row|col flattened
        for (std::size_t x = 0; x < r.grid.size(); ++x) {
            if (x) ss << "|";
            for (std::size_t y = 0; y < r.grid[x].size(); ++y) {
                if (y) ss << ",";
                ss << r.grid[x][y];
            }
        }
        ss << "\"\n";
    }
    return ss.str();
}

std::string DatasetExporter::to_json(const std::vector<RunRecord>& records) {
    json::array arr;
    for (const auto& r : records) {
        json::object obj;
        obj["timestamp_ms"] = r.timestamp_ms;
        obj["algorithm"]    = r.algorithm;
        obj["map_type"]     = r.map_type;
        obj["rows"]         = r.rows;
        obj["cols"]         = r.cols;
        obj["start"]        = json::array{r.start.first, r.start.second};
        obj["goal"]         = json::array{r.goal.first,  r.goal.second};
        obj["success"]      = r.success;
        obj["elapsed_ms"]   = r.elapsed_ms;
        obj["path_length"]  = r.path_length;

        json::array path_arr;
        for (const auto& p : r.path)
            path_arr.push_back(json::array{p.first, p.second});
        obj["path"] = path_arr;

        json::array grid_arr;
        for (const auto& row : r.grid) {
            json::array row_arr;
            for (int cell : row) row_arr.push_back(cell);
            grid_arr.push_back(row_arr);
        }
        obj["grid"] = grid_arr;

        arr.push_back(obj);
    }

    json::object resp;
    resp["type"]    = "dataset";
    resp["count"]   = static_cast<int>(records.size());
    resp["records"] = arr;
    return json::serialize(resp);
}
