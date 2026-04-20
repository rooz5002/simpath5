"""
Dataset utilities for SIMPATH training tool.

Loads datasets exported from the SIMPATH engine (JSON or numpy .npz).
Also generates synthetic datasets for offline training.

Adapted from simpath/DL_augmented_a_star/dataset_creator.py
"""
import json, random, numpy as np
from pathlib import Path


def load_json(path: str) -> dict:
    """Load a JSON dataset exported by the SIMPATH engine."""
    with open(path) as f:
        data = json.load(f)
    records = data.get("records", [])
    grids, starts, goals, paths, labels = [], [], [], [], []
    for r in records:
        if not r.get("success"):
            continue
        grids.append(r["grid"])
        starts.append(r["start"])
        goals.append(r["goal"])
        paths.append(r["path"])
        labels.append(1 if r["success"] else 0)
    return {
        "grids":  grids,
        "starts": starts,
        "goals":  goals,
        "paths":  paths,
        "labels": labels,
        "count":  len(grids),
    }


def load_npz(path: str) -> dict:
    """Load a .npz dataset (from previous simpath versions or this tool)."""
    d = np.load(path, allow_pickle=True)
    return {k: d[k].tolist() for k in d.files}


def save_npz(data: dict, path: str) -> None:
    np.savez_compressed(path, **{k: np.array(v) for k, v in data.items()})
    print(f"[dataset] Saved {data.get('count', '?')} samples to {path}")


def generate_synthetic(
    n_samples: int = 500,
    grid_size: int = 20,
    obstacle_density: float = 0.20,
) -> dict:
    """
    Generate synthetic path-planning samples with A* ground truth.
    Adapted from simpath/DL_augmented_a_star/dataset_creator.py.
    """
    import heapq

    def astar(grid, start, goal):
        rows, cols = len(grid), len(grid[0])
        def h(a, b): return abs(a[0]-b[0]) + abs(a[1]-b[1])
        open_set = [(h(start, goal), 0, start)]
        came = {}; g = {start: 0}
        while open_set:
            _, cost, cur = heapq.heappop(open_set)
            if cur == goal:
                path = []
                while cur in came: path.append(cur); cur = came[cur]
                return path[::-1]
            if cost > g.get(cur, float('inf')): continue
            for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
                nb = (cur[0]+dx, cur[1]+dy)
                if 0 <= nb[0] < rows and 0 <= nb[1] < cols and grid[nb[0]][nb[1]] == 0:
                    ng = g[cur] + 1
                    if ng < g.get(nb, float('inf')):
                        g[nb] = ng; came[nb] = cur
                        heapq.heappush(open_set, (ng + h(nb, goal), ng, nb))
        return None

    grids, starts, goals, paths = [], [], [], []
    attempts = 0
    while len(grids) < n_samples and attempts < n_samples * 5:
        attempts += 1
        grid = [[1 if random.random() < obstacle_density else 0
                 for _ in range(grid_size)] for _ in range(grid_size)]
        free = [(r,c) for r in range(grid_size) for c in range(grid_size) if grid[r][c] == 0]
        if len(free) < 2: continue
        s, g = random.sample(free, 2)
        grid[s[0]][s[1]] = 0; grid[g[0]][g[1]] = 0
        path = astar(grid, s, g)
        if path is None: continue
        grids.append(grid); starts.append(list(s)); goals.append(list(g))
        paths.append([list(p) for p in path])

    print(f"[dataset] Generated {len(grids)}/{n_samples} samples "
          f"({attempts} attempts, {grid_size}×{grid_size}, {obstacle_density:.0%} density)")
    return {"grids": grids, "starts": starts, "goals": goals,
            "paths": paths, "count": len(grids)}


def to_xy(data: dict, grid_size: int = 20):
    """
    Convert dataset dict to (X, y) numpy arrays for model training.
    X shape: (N, grid_size, grid_size, 3) — grid + start_channel + goal_channel
    y shape: (N, grid_size, grid_size, 1) — path mask (1=path cell, 0=not)
    """
    N = data["count"]
    gs = grid_size
    X = np.zeros((N, gs, gs, 3), dtype=np.float32)
    y = np.zeros((N, gs, gs, 1), dtype=np.float32)

    for i in range(N):
        grid  = data["grids"][i]
        start = data["starts"][i]
        goal  = data["goals"][i]
        path  = data["paths"][i]

        # Channel 0: obstacle map
        for r in range(min(len(grid), gs)):
            for c in range(min(len(grid[r]), gs)):
                X[i, r, c, 0] = float(grid[r][c])

        # Channel 1: start marker
        if start[0] < gs and start[1] < gs:
            X[i, start[0], start[1], 1] = 1.0

        # Channel 2: goal marker
        if goal[0] < gs and goal[1] < gs:
            X[i, goal[0], goal[1], 2] = 1.0

        # y: path mask
        for p in path:
            if p[0] < gs and p[1] < gs:
                y[i, p[0], p[1], 0] = 1.0

    return X, y
