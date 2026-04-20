'''
ML-Augmented A* — uses a trained CNN to predict a path cost heuristic.

Falls back to Manhattan distance if no model is available.
Compatible with TensorFlow or PyTorch models saved by the SIMPATH training tool.

MAP_TYPE = "GRID"

By Amir Ali Mokhtarzadeh 2025
'''

MAP_TYPE = "GRID"

import heapq, os, math
import numpy as np

# ── Model loading (lazy, cached) ────────────────────────────────────────────
_model       = None
_model_path  = None
_backend     = None

def _find_model():
    """Locate model file relative to this script or in ../models/."""
    here    = os.path.dirname(os.path.abspath(__file__))
    models  = os.path.join(here, '..', 'models')
    for name in ['path_cnn.keras', 'path_cnn.pt']:
        for base in [here, models]:
            p = os.path.join(base, name)
            if os.path.exists(p):
                return p
    return None

def _load_model():
    global _model, _model_path, _backend
    path = _find_model()
    if not path:
        return None, None

    if path.endswith('.keras'):
        try:
            import tensorflow as tf
            _model   = tf.keras.models.load_model(path)
            _backend = 'tensorflow'
            _model_path = path
            print(f'[ml_astar] Loaded TensorFlow model: {path}')
            return _model, _backend
        except Exception as e:
            print(f'[ml_astar] TF load failed: {e}')

    if path.endswith('.pt'):
        try:
            import torch, sys
            sys.path.insert(0, os.path.join(os.path.dirname(path), '..', 'training'))
            from model import _TorchModel, PathCNN  # type: ignore
            net = PathCNN()
            net.load_state_dict(torch.load(path, map_location='cpu'))
            net.eval()
            _model   = _TorchModel(net)
            _backend = 'pytorch'
            _model_path = path
            print(f'[ml_astar] Loaded PyTorch model: {path}')
            return _model, _backend
        except Exception as e:
            print(f'[ml_astar] PyTorch load failed: {e}')

    return None, None


def _predict_cost_map(model, backend, grid, start, goal, gs):
    """Run model inference to get a per-cell cost estimate."""
    try:
        X = np.zeros((1, gs, gs, 3), dtype=np.float32)
        for r in range(min(len(grid), gs)):
            for c in range(min(len(grid[r]), gs)):
                X[0, r, c, 0] = float(grid[r][c])
        if start[0] < gs and start[1] < gs: X[0, start[0], start[1], 1] = 1.0
        if goal[0]  < gs and goal[1]  < gs: X[0, goal[0],  goal[1],  2] = 1.0

        pred = model.predict(X)   # shape (1, gs, gs, 1)
        return pred[0, :, :, 0]  # (gs, gs)
    except Exception:
        return None


# ── Main find_path ──────────────────────────────────────────────────────────

def find_path(grid, start, goal):
    """
    ML-Augmented A* pathfinding.
    Uses CNN cost prediction as an additional heuristic term when a model is available.
    """
    global _model, _backend
    if _model is None:
        _model, _backend = _load_model()

    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    start = tuple(start)
    goal  = tuple(goal)

    # Get ML cost map if model available
    cost_map = None
    if _model is not None:
        cost_map = _predict_cost_map(_model, _backend, grid, start, goal, max(rows, cols))

    def h(a, b):
        manhattan = abs(a[0]-b[0]) + abs(a[1]-b[1])
        if cost_map is not None and a[0] < cost_map.shape[0] and a[1] < cost_map.shape[1]:
            ml_cost = float(1.0 - cost_map[a[0], a[1]])  # high path-prob = low cost
            return 0.6 * manhattan + 0.4 * ml_cost * (rows + cols)
        return manhattan

    def free(x, y):
        return 0 <= x < rows and 0 <= y < cols and grid[x][y] == 0

    if not free(*start): raise RuntimeError("ml_astar: start position is blocked.")
    if not free(*goal):  raise RuntimeError("ml_astar: goal position is blocked.")

    open_set  = [(h(start, goal), 0.0, start)]
    came_from = {}
    g_score   = {start: 0.0}

    while open_set:
        f, g, cur = heapq.heappop(open_set)
        if cur == goal:
            path = []
            while cur in came_from:
                path.append(cur)
                cur = came_from[cur]
            path.append(start)
            return path[::-1]
        if g > g_score.get(cur, float('inf')) + 1e-9:
            continue
        for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
            nb = (cur[0]+dx, cur[1]+dy)
            if not free(*nb): continue
            ng = g_score[cur] + 1
            if ng < g_score.get(nb, float('inf')):
                g_score[nb]   = ng
                came_from[nb] = cur
                heapq.heappush(open_set, (ng + h(nb, goal), ng, nb))

    raise RuntimeError("ml_astar: No path found!")
