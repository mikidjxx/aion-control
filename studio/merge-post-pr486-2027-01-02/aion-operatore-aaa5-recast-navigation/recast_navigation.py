"""AION Recast/Detour-like navigation, original implementation.

Mechanisms inspired by the public role of Recast Navigation (zlib licence,
recastnavigation/recastnavigation): voxelize -> walkable slope filter ->
regions -> contours -> polygon navmesh -> Detour A* -> funnel smoothing ->
crowd steering with separation. No external code copied; stdlib+numpy only.
Arena canon: diameter 42 m, platform r13, moat r13-17 (1 megalodon),
tribune ring r18-21.
"""
import heapq, math
import numpy as np

CELL = 0.5            # metres per voxel column
N = 84                # 84*0.5 = 42 m
ORIGIN = -21.0
PILLARS = [(-6.0, -3.0, 1.2), (5.0, 4.0, 1.4), (0.0, -8.0, 1.0), (-9.0, 6.0, 1.0)]

def heightfield():
    xs = ORIGIN + (np.arange(N) + .5) * CELL
    X, Z = np.meshgrid(xs, xs)
    R = np.hypot(X, Z)
    H = np.zeros((N, N), np.float32)
    H[R <= 13] = 0.0                       # battle platform
    H[(R > 13) & (R <= 17)] = -2.5         # turquoise moat
    trib = (R > 17) & (R <= 21)
    H[trib] = 1.0 + (R[trib] - 17) * 0.9   # rising tribunes
    H[R > 21] = -6.0
    for px, pz, pr in PILLARS:             # obstacle columns
        H[np.hypot(X - px, Z - pz) <= pr] = 6.0
    return H, R

def build_navmesh(max_slope_deg=42.0):
    """Recast stages: voxelize, slope filter, erode agent radius, regions."""
    H, R = heightfield()
    gy, gx = np.gradient(H, CELL)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    walk = (slope <= max_slope_deg) & (H > -2.0) & (R <= 20.8)
    for px, pz, pr in PILLARS:
        xs = ORIGIN + (np.arange(N) + .5) * CELL
        X, Z = np.meshgrid(xs, xs)
        walk &= np.hypot(X - px, Z - pz) > pr + 0.45   # agent radius erosion
    # regions: flood fill connected components (4-neighbour)
    region = -np.ones((N, N), np.int32); sizes = []
    for sy in range(N):
        for sx in range(N):
            if not walk[sy, sx] or region[sy, sx] >= 0: continue
            rid = len(sizes); stack = [(sy, sx)]; region[sy, sx] = rid; cnt = 0
            while stack:
                y, x = stack.pop(); cnt += 1
                for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                    ny, nx = y+dy, x+dx
                    if 0 <= ny < N and 0 <= nx < N and walk[ny, nx] and region[ny, nx] < 0:
                        region[ny, nx] = rid; stack.append((ny, nx))
            sizes.append(cnt)
    # contours: boundary edges between walkable and non-walkable
    pad = np.pad(walk, 1)
    contour_edges = int(np.sum(pad[1:-1,1:-1] != pad[:-2,1:-1]) +
                        np.sum(pad[1:-1,1:-1] != pad[1:-1,:-2]))
    polys = int(walk.sum())                # one quad poly per voxel column
    return dict(H=H, walk=walk, region=region, region_sizes=sizes,
                contour_edges=contour_edges, polys=polys, tris=polys*2)

def cell_of(x, z):
    return (int((z-ORIGIN)//CELL), int((x-ORIGIN)//CELL))
def centre(y, x):
    return (ORIGIN+(x+.5)*CELL, ORIGIN+(y+.5)*CELL)

def astar(nav, start, goal):
    """Detour-style A* over navmesh polys (8-neighbour, corner-cut guard)."""
    walk = nav['walk']; s, g = cell_of(*start), cell_of(*goal)
    assert walk[s] and walk[g], (s, g)
    openh = [(0.0, s)]; came = {s: None}; cost = {s: 0.0}
    while openh:
        _, cur = heapq.heappop(openh)
        if cur == g: break
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dy == dx == 0: continue
                nb = (cur[0]+dy, cur[1]+dx)
                if not (0 <= nb[0] < N and 0 <= nb[1] < N) or not walk[nb]: continue
                if dy and dx and not (walk[cur[0]+dy, cur[1]] and walk[cur[0], cur[1]+dx]):
                    continue
                nc = cost[cur] + CELL*math.hypot(dx, dy)
                if nb not in cost or nc < cost[nb]:
                    cost[nb] = nc; came[nb] = cur
                    heapq.heappush(openh, (nc + CELL*math.hypot(g[0]-nb[0], g[1]-nb[1]), nb))
    path, cur = [], g
    while cur is not None:
        path.append(centre(*cur)); cur = came[cur]
    return path[::-1], cost[g]

def los(nav, a, b):
    steps = max(2, int(math.hypot(b[0]-a[0], b[1]-a[1]) / 0.15))
    for i in range(steps+1):
        x = a[0]+(b[0]-a[0])*i/steps; z = a[1]+(b[1]-a[1])*i/steps
        y, xx = cell_of(x, z)
        if not (0 <= y < N and 0 <= xx < N) or not nav['walk'][y, xx]: return False
    return True

def funnel(nav, path):
    """String-pulling simplification of the corridor path."""
    out = [path[0]]; i = 0
    while i < len(path)-1:
        j = len(path)-1
        while j > i+1 and not los(nav, path[i], path[j]): j -= 1
        out.append(path[j]); i = j
    return out

def crowd_step(pos, vel, targets, dt, max_speed=2.2, radius=0.45):
    """DetourCrowd-lite: seek + separation (ORCA-style reciprocal push)."""
    new_v = np.zeros_like(vel)
    for i in range(len(pos)):
        to = targets[i]-pos[i]; d = np.linalg.norm(to)
        desired = to/d*min(max_speed, d/max(dt,1e-6)) if d > 1e-6 else np.zeros(2)
        sep = np.zeros(2)
        for j in range(len(pos)):
            if i == j: continue
            diff = pos[i]-pos[j]; dist = np.linalg.norm(diff)
            if 1e-6 < dist < radius*2.4:
                sep += diff/dist * (radius*2.4-dist) * 3.0
        v = desired + sep
        sp = np.linalg.norm(v)
        if sp > max_speed: v *= max_speed/sp
        new_v[i] = v
    return pos + new_v*dt, new_v
