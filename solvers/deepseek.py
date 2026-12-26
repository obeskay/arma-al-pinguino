import numpy as np

def _edge_cost(A, B, axis, side):
    # cost of placing B after A along axis (0=rows,1=cols); side of B to compare
    if axis == 0:
        slA = A[-1] if side == 'B' else A[0]
        slB = B[0] if side == 'B' else B[-1]
        # A is above B
        d = slA.astype(np.float32) - slB.astype(np.float32)
        return float(np.mean(d*d))
    else:
        slA = A[:, -1] if side == 'L' else A[:, 0]
        slB = B[:, 0] if side == 'L' else B[:, -1]
        d = slA.astype(np.float32) - slB.astype(np.float32)
        return float(np.mean(d*d))

def _pair_costs(tiles):
    m = tiles.shape[0]
    t = tiles.astype(np.float32)
    # rows: i on top of j -> compare tiles[i][-1] vs tiles[j][0]
    top = t[:, -1, :, :].reshape(m, -1)   # last row of each tile
    bot = t[:, 0, :, :].reshape(m, -1)    # first row
    # ||top_i - bot_j||^2
    R = (top**2).sum(1)[:, None] + (bot**2).sum(1)[None, :] - 2 * top @ bot.T
    R /= top.shape[1]
    # cols: i left of j -> tiles[i][:,-1] vs tiles[j][:,0]
    lft = t[:, :, -1, :].reshape(m, -1)
    rgt = t[:, :, 0, :].reshape(m, -1)
    C = (lft**2).sum(1)[:, None] + (rgt**2).sum(1)[None, :] - 2 * lft @ rgt.T
    C /= lft.shape[1]
    return R, C

def _solve_row_col(R, C, n, rng):
    m = n * n
    # Greedy nearest neighbor with degree constraints to make n chains of length n in each direction
    # Use assignment heuristic: Hungarian-like greedy matching for left-right and top-bottom
    # Horizontal chains: each tile has at most 1 successor; choose n*n - n edges
    # Approximate via: assign each tile a "next" minimizing cost, break into chains.
    # Do it multiple times with noise, pick best.
    best = None
    best_score = np.inf
    for trial in range(3):
        noise = 0.0 if trial == 0 else 0.5 * trial
        # horizontal successor assignment using Hungarian on augmented matrix: each row-> col, wanting n-1 ...
        # Simpler: greedy global edges sorted by cost respecting outdegree<=1, indegree<=1, no cycles (until length n)
        out_r = -np.ones(m, int); in_r = -np.ones(m, int)
        # rows: i above j
        cost_edges = []
        for i in range(m):
            for j in range(m):
                if i != j:
                    cost_edges.append((R[i, j], 0, i, j))
                    cost_edges.append((C[i, j], 1, i, j))
        cost_edges.sort(key=lambda x: x[0])
        # Assign row-successor (down edges) and col-successor (right edges) separately
        def build_chains(score_mat):
            succ = -np.ones(m, int)
            pred = -np.ones(m, int)
            order = np.argsort(score_mat, axis=1)
            # greedy with per-row best then fix
            edges = []
            for i in range(m):
                for j in order[i][:n]:
                    if i != j:
                        edges.append((score_mat[i, j], i, j))
            edges.sort()
            parent = list(range(m))
            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            for c, i, j in edges:
                if succ[i] == -1 and pred[j] == -1 and find(i) != find(j):
                    # check chain length constraint
                    # walk from i back
                    length = 1
                    x = i
                    while pred[x] != -1:
                        x = pred[x]; length += 1
                    y = j
                    while succ[y] != -1:
                        y = succ[y]; length += 1
                    if length <= n:
                        succ[i] = j; pred[j] = i
                        parent[find(i)] = find(j)
                        if sum(succ != -1) >= m - n:
                            break
            return succ, pred
        succ_r, pred_r = build_chains(R)
        succ_c, pred_c = build_chains(C)
        # assemble grid: find leftmost-topmost tiles (pred_r==-1 and pred_c==-1)
        # Build vertical and horizontal chains then intersect
        # Actually combine: cell(r,c) determined by horizontal chain & vertical chain index.
        # Walk each horizontal chain to get row index, each vertical for column.
        row_id = -np.ones(m, int)
        col_id = -np.ones(m, int)
        # find chain heads in horizontal
        heads = np.where(pred_c == -1)[0]
        for ri, h in enumerate(heads):
            x = h; ci = 0
            while x != -1:
                col_id[x] = ci; ci += 1; x = succ_c[x]
        heads = np.where(pred_r == -1)[0]
        for ci, h in enumerate(heads):
            x = h; ri = 0
            while x != -1:
                row_id[x] = ri; ri += 1; x = succ_r[x]
        if (row_id >= 0).all() and (col_id >= 0).all():
            grid = -np.ones((n, n), int)
            ok = True
            for i in range(m):
                r, c = row_id[i], col_id[i]
                if r >= n or c >= n or grid[r, c] != -1:
                    ok = False; break
                grid[r, c] = i
            if ok and (grid >= 0).all():
                score = 0.0
                for r in range(n):
                    for c in range(n):
                        if r + 1 < n: score += R[grid[r, c], grid[r+1, c]]
                        if c + 1 < n: score += C[grid[r, c], grid[r, c+1]]
                if score < best_score:
                    best_score = score; best = grid.copy()
    return best if best is not None else np.arange(m).reshape(n, n)

def _refine(grid, R, C, iters=200):
    n = grid.shape[0]
    g = grid.copy()
    def total():
        s = 0.0
        for r in range(n):
            for c in range(n):
                if r + 1 < n: s += R[g[r, c], g[r+1, c]]
                if c + 1 < n: s += C[g[r, c], g[r, c+1]]
        return s
    cur = total()
    for _ in range(iters):
        r1 = np.random.randint(n); c1 = np.random.randint(n)
        r2 = np.random.randint(n); c2 = np.random.randint(n)
        if r1 == r2 and c1 == c2: continue
        g[r1, c1], g[r2, c2] = g[r2, c2], g[r1, c1]
        new = total()
        if new < cur:
            cur = new
        else:
            g[r1, c1], g[r2, c2] = g[r2, c2], g[r1, c1]
    return g

def solve(tiles, n):
    tiles = np.asarray(tiles, dtype=np.uint8)
    m = tiles.shape[0]
    assert m == n * n
    R, C = _pair_costs(tiles)
    np.random.seed(0)
    rng = np.random.RandomState(0)
    grid = _solve_row_col(R, C, n, rng)
    grid = _refine(grid, R, C, iters=30 * n * n)
    return [int(x) for x in grid.flatten()]
