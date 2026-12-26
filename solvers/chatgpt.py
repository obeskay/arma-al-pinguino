import numpy as np

def solve(tiles, n):
    m = n*n
    if m == 1:
        return [0]
    x = tiles.astype(np.float32)
    x = np.stack((x.mean(-1), (x[...,0]-x[...,1])*.55,
                  (x[...,2]-x[...,1])*.55), -1)

    def scores(t):
        a,b = t[:,:,-1],t[:,:,0]
        u,v = a-t[:,:,-2],t[:,:,1]-b
        da,db = np.diff(a,axis=1),np.diff(b,axis=1)
        c = np.empty((m,m))
        for i in range(0,m,12):
            s = slice(i,i+12)
            d = b[None]-a[s,None]
            def norm(z):
                return np.sqrt(np.abs(z)+.35).mean((2,3))
            c[s] = (.44*norm(d)+.23*norm(d-u[s,None])
                    +.23*norm(d-v[None])+.10*norm(db[None]-da[s,None]))
        np.fill_diagonal(c,np.inf)
        c = 2*np.log(c)
        r = np.partition(c,1,axis=1)[:,1]
        q = np.partition(c,1,axis=0)[1]
        z = (r[:,None]+q[None,:])*.5-c
        np.fill_diagonal(z,0)
        return z

    h,w = scores(x),scores(x.swapaxes(1,2))
    S = np.array([h,w,h.T,w.T])
    D = np.array([[0,1],[1,0],[0,-1],[-1,0]])
    p = np.zeros((m,2),int)
    g = np.arange(m)
    L = 2*n+1
    I,J = np.where(~np.eye(m,dtype=bool))
    I,J = np.tile(I,2),np.tile(J,2)
    T = np.repeat([0,1],m*(m-1))
    E = S[T,I,J]
    restarts = set()
    while np.any(g != g[0]):
        a,b = g[I],g[J]
        mask = a != b
        a,b = a[mask],b[mask]
        d = p[I[mask]]+D[T[mask]]-p[J[mask]]
        d[a>b] *= -1
        k = ((np.minimum(a,b)*m+np.maximum(a,b))*L
             +d[:,0]+n)*L+d[:,1]+n
        keys,inv = np.unique(k,return_inverse=True)
        val = np.bincount(inv.ravel(),np.maximum(E[mask],-.65)+.32)
        groups = {i:np.where(g==i)[0] for i in np.unique(g)}
        for j in np.argsort(-val):
            z,y = divmod(int(keys[j]),L)
            z,x0 = divmod(z,L)
            a,b = divmod(z,m)
            A,B = groups[a],groups[b]
            if len(A)+len(B)>m:
                continue
            q = np.concatenate((p[A],p[B]+[x0-n,y-n]))
            q -= q.min(0)
            if q.max()>=n:
                continue
            if len(np.unique(q[:,0]*n+q[:,1]))<len(q):
                continue
            p[np.r_[A,B]] = q
            g[B] = a
            break
        else:
            a = max(groups,key=lambda i:len(groups[i]))
            rest = g!=a
            g[rest] = np.where(rest)[0]
            p[rest] = 0
            # Browser guard: an identical restart repeats forever on some pictures.
            state = (g.tobytes(), p.tobytes())
            if state in restarts:
                raise RuntimeError('Repeated tile assembly state')
            restarts.add(state)

    board = np.empty((n,n),int)
    board[p[:,0],p[:,1]] = np.arange(m)
    S = np.pad(S,((0,0),(0,1),(0,1)))
    for _ in range(40):
        for axis,M in enumerate((w,h)):
            q = board if axis==0 else board.T
            cuts = M[np.roll(q,1,axis=0),q].sum(1)
            j = cuts.argmin()
            if cuts[j]<cuts[0]-1e-8:
                q[:] = np.roll(q,-j,axis=0)
        f = board.ravel()
        pad = np.pad(board,1,constant_values=m)
        gain = np.zeros((m,m))
        for t,(dy,dx) in enumerate(D):
            nb = pad[1+dy:n+1+dy,1+dx:n+1+dx].ravel()
            gain += S[t,f[None,:],nb[:,None]]
        gain -= gain.diagonal().copy()[:,None]
        gain = gain+gain.T
        ids = np.arange(m).reshape(n,n)
        for t,q in enumerate((ids,ids.T)):
            a,b = q[:,:-1].ravel(),q[:,1:].ravel()
            z = S[t,f[a],f[b]]+S[t,f[b],f[a]]
            gain[a,b] += z
            gain[b,a] += z
        i,j = divmod(int(gain.argmax()),m)
        if gain[i,j]<1e-8:
            break
        f[i],f[j] = f[j],f[i]
    return board.ravel().tolist()