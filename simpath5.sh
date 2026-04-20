#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
V4_DIR="/media/Shared/sharedcloud/projects/simpath/ver-4"

# Kill any leftover engine processes
pkill -f simpath4_engine 2>/dev/null; sleep 0.5

# Use ver-5 engine if built, fall back to ver-4
ENGINE2D="${SCRIPT_DIR}/engine-build/engine/simpath4_engine"
ENGINE3D="${SCRIPT_DIR}/engine-build/engine3d/simpath4_engine3d"

if [[ ! -f "$ENGINE2D" ]]; then
  echo "[simpath5] ver-5 engine not built — using ver-4 binary"
  ENGINE2D="${V4_DIR}/engine-build/engine/simpath4_engine"
fi
if [[ ! -f "$ENGINE3D" ]]; then
  ENGINE3D="${V4_DIR}/engine-build/engine3d/simpath4_engine3d"
fi

echo "Starting 2D engine..."
"$ENGINE2D" 8765 "${SCRIPT_DIR}/methods" &
PID2D=$!

if [[ -f "$ENGINE3D" ]]; then
  echo "Starting 3D engine..."
  "$ENGINE3D" 8766 "${SCRIPT_DIR}/methods3d" &
  PID3D=$!
else
  PID3D=""
fi

sleep 2

# Launch Electron
cd "${SCRIPT_DIR}/gui"
SIMPATH_ENGINES_EXTERNAL=1 npm run build && \
SIMPATH_ENGINES_EXTERNAL=1 npm run electron:compile && \
SIMPATH_ENGINES_EXTERNAL=1 npx electron . --no-sandbox

# Clean up engines when Electron exits
kill $PID2D 2>/dev/null
[[ -n "$PID3D" ]] && kill $PID3D 2>/dev/null
