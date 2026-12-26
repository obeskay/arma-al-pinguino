import numpy as np


def solve(tiles, n):
    N = n * n
    T = tiles.astype(np.float32)
    R, R2 = T[:, :, -1], T[:, :, -2]
    L, L2 = T[:, :, 0], T[:, :, 1]
    B, B2 = T[:, -1], T[:, -2]
    U, U2 = T[:, 0], T[:, 1]

    def costs(E1, E2, P1, P2):
        c = (np.abs(E1[:, None] - E2[None]).mean(axis=(2, 3))
             + 0.5 * np.abs(P1[:, None] - E2[None]).mean(axis=(2, 3))
             + 0.5 * np.abs(E1[:, None] - P2[None]).mean(axis=(2, 3)))
        np.fill_diagonal(c, np.inf)
        return c

    CR = costs(R, L, 2 * R - R2, 2 * L - L2)
    CB = costs(B, U, 2 * B - B2, 2 * U - U2)

    cand = []
    for i in range(N):
        for j in range(N):
            if i != j:
                cand.append((float(CR[i, j]), i, j, 1, 0))
                cand.append((float(CB[i, j]), i, j, 0, 1))
    cand.sort(key=lambda t: t[0])

    pos = [(0, 0)] * N
    seg = list(range(N))
    segs = {k: [k] for k in range(N)}
    occ = {k: {(0, 0)} for k in range(N)}
    box = {k: [0, 0, 0, 0] for k in range(N)}
    for c, i, j, dx, dy in cand:
        si, sj = seg[i], seg[j]
        if si == sj:
            continue
        sx = pos[i][0] + dx - pos[j][0]
        sy = pos[i][1] + dy - pos[j][1]
        b1, b2 = box[si], box[sj]
        x0, x1 = min(b1[0], b2[0] + sx), max(b1[1], b2[1] + sx)
        y0, y1 = min(b1[2], b2[2] + sy), max(b1[3], b2[3] + sy)
        if x1 - x0 >= n or y1 - y0 >= n:
            continue
        oi = occ[si]
        new = []
        ok = True
        for p in segs[sj]:
            q = (pos[p][0] + sx, pos[p][1] + sy)
            if q in oi:
                ok = False
                break
            new.append((p, q))
        if not ok:
            continue
        for p, q in new:
            pos[p] = q
            oi.add(q)
            seg[p] = si
            segs[si].append(p)
        box[si] = [x0, x1, y0, y1]
        del segs[sj], occ[sj], box[sj]

    x0 = min(p[0] for p in pos)
    y0 = min(p[1] for p in pos)
    G = [[-1] * n for _ in range(n)]
    for t in range(N):
        x, y = pos[t][0] - x0, pos[t][1] - y0
        if 0 <= x < n and 0 <= y < n and G[y][x] < 0:
            G[y][x] = t
    rem = [t for t in range(N) if all(t not in row for row in G)]
    for y in range(n):
        for x in range(n):
            if G[y][x] < 0:
                G[y][x] = rem.pop(0)

    CRl, CBl = CR.tolist(), CB.tolist()

    def lc(y, x):
        t = G[y][x]
        c = 0.0
        if x + 1 < n:
            c += CRl[t][G[y][x + 1]]
        if x:
            c += CRl[G[y][x - 1]][t]
        if y + 1 < n:
            c += CBl[t][G[y + 1][x]]
        if y:
            c += CBl[G[y - 1][x]][t]
        return c

    for _ in range(80):
        imp = False
        for a in range(N):
            y1, x1 = divmod(a, n)
            for b in range(a + 1, N):
                y2, x2 = divmod(b, n)
                old = lc(y1, x1) + lc(y2, x2)
                G[y1][x1], G[y2][x2] = G[y2][x2], G[y1][x1]
                new = lc(y1, x1) + lc(y2, x2)
                if new < old - 1e-6:
                    imp = True
                else:
                    G[y1][x1], G[y2][x2] = G[y2][x2], G[y1][x1]
        if not imp:
            break
    return [int(v) for row in G for v in row]