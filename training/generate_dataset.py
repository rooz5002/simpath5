"""
SIMPATH 5 — Automatic Dataset Generator

Generates thousands of path-planning scenarios using A* as ground truth.
Saves output as both .npz (for training) and .json (importable into SIMPATH engine).

Usage:
  python generate_dataset.py                        # 2000 samples, 20x20 grid
  python generate_dataset.py -n 5000 -g 30          # 5000 samples, 30x30
  python generate_dataset.py -n 1000 -g 20 -d 0.30  # 30% obstacle density
  python generate_dataset.py --multi-size            # mixed grid sizes 10/15/20/25
"""

import argparse, heapq, json, random, time
import numpy as np
from pathlib import Path


# ── A* ground truth ───────────────────────────────────────────────────────────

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


# ── Scenario generator ────────────────────────────────────────────────────────

def generate(n: int, grid_size: int = 20, density: float = 0.20,
             seed: int | None = None) -> list[dict]:
    if seed is not None:
        random.seed(seed); np.random.seed(seed)

    scenarios = []
    attempts  = 0
    t0        = time.time()

    while len(scenarios) < n:
        attempts += 1
        gs   = grid_size
        grid = [[1 if random.random() < density else 0
                 for _ in range(gs)] for _ in range(gs)]

        free_cells = [(r, c) for r in range(gs) for c in range(gs) if grid[r][c] == 0]
        if len(free_cells) < 2:
            continue

        s, g = random.sample(free_cells, 2)
        grid[s[0]][s[1]] = 0
        grid[g[0]][g[1]] = 0

        path = astar(grid, s, g)
        if path is None:
            continue

        scenarios.append({
            "grid":    grid,
            "start":   list(s),
            "goal":    list(g),
            "path":    [list(p) for p in path],
            "success": True,
            "algorithm": "A_Star",
            "elapsed_ms": 0.0,
            "rows": gs, "cols": gs,
            "map_type": "GRID",
            "timestamp_ms": int(time.time() * 1000),
        })

        done = len(scenarios)
        if done % 100 == 0 or done == n:
            elapsed = time.time() - t0
            rate    = done / elapsed if elapsed > 0 else 0
            eta     = (n - done) / rate if rate > 0 else 0
            print(f"  {done:>5}/{n}  |  {done/n*100:5.1f}%  |  "
                  f"{rate:5.0f} scenarios/s  |  ETA {eta:5.0f}s  "
                  f"(attempts: {attempts})", end='\r', flush=True)

    print()
    success_rate = n / attempts * 100 if attempts > 0 else 0
    print(f"  Generated {n} scenarios in {time.time()-t0:.1f}s  "
          f"(success rate: {success_rate:.1f}%)")
    return scenarios


def generate_multi_size(n: int, sizes: list[int] = None,
                        density: float = 0.20) -> list[dict]:
    """Generate scenarios across multiple grid sizes (balanced)."""
    if sizes is None:
        sizes = [10, 15, 20, 25]
    per_size = n // len(sizes)
    all_scenarios = []
    for sz in sizes:
        print(f"\n[generate] Grid {sz}×{sz} — {per_size} scenarios")
        all_scenarios.extend(generate(per_size, sz, density))
    random.shuffle(all_scenarios)
    return all_scenarios


# ── Save helpers ──────────────────────────────────────────────────────────────

def save_npz(scenarios: list[dict], path: str) -> None:
    grids  = [s["grid"]  for s in scenarios]
    starts = [s["start"] for s in scenarios]
    goals  = [s["goal"]  for s in scenarios]
    paths  = [s["path"]  for s in scenarios]
    np.savez_compressed(path,
                        grids=np.array(grids, dtype=object),
                        starts=np.array(starts),
                        goals=np.array(goals),
                        paths=np.array(paths, dtype=object))
    print(f"[save] NPZ → {path}  ({Path(path).stat().st_size//1024} KB)")


def save_json(scenarios: list[dict], path: str) -> None:
    data = {"type": "dataset", "count": len(scenarios), "records": scenarios}
    with open(path, 'w') as f:
        json.dump(data, f, separators=(',', ':'))
    print(f"[save] JSON → {path}  ({Path(path).stat().st_size//1024} KB)")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(description='SIMPATH 5 dataset generator')
    p.add_argument('-n', '--count',      type=int,   default=2000,  help='Number of scenarios')
    p.add_argument('-g', '--grid-size',  type=int,   default=20,    help='Grid size (NxN)')
    p.add_argument('-d', '--density',    type=float, default=0.20,  help='Obstacle density 0–1')
    p.add_argument('--multi-size',       action='store_true',       help='Mix grid sizes 10/15/20/25')
    p.add_argument('--sizes',            type=int, nargs='+',       help='Custom grid sizes for --multi-size')
    p.add_argument('--seed',             type=int,   default=None,  help='Random seed')
    p.add_argument('--out',              default='../datasets/simpath5', help='Output path (no extension)')
    p.add_argument('--no-json',          action='store_true',       help='Skip JSON output')
    p.add_argument('--no-npz',           action='store_true',       help='Skip NPZ output')
    args = p.parse_args()

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)

    print(f"SIMPATH 5 Dataset Generator")
    print(f"  Scenarios : {args.count}")
    if args.multi_size:
        sizes = args.sizes or [10, 15, 20, 25]
        print(f"  Grid sizes: {sizes}")
        scenarios = generate_multi_size(args.count, sizes, args.density)
    else:
        print(f"  Grid size : {args.grid_size}×{args.grid_size}")
        print(f"  Density   : {args.density:.0%}")
        scenarios = generate(args.count, args.grid_size, args.density, args.seed)

    print()
    if not args.no_npz:  save_npz(scenarios, args.out + '.npz')
    if not args.no_json: save_json(scenarios, args.out + '.json')
    print(f"\nDone. Load {args.out}.json into the SIMPATH 5 training tool.")


if __name__ == '__main__':
    main()
