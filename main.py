"""Minimum spanning tree weight: Kruskal with a light-edge filter for dense graphs."""
import os
import _json
from itertools import compress, repeat
from _operator import ne, le, itemgetter

_T = bytes.maketrans(b" \n", b",,")
DENSE = 8    # m > DENSE*n: Kruskal on a light sample first, then filter the rest
SCAN = 4     # few stragglers after the light pass: find their edges by list.index
SELF = 2     # m >= SELF*n: self-rooted union-find (more rejects); else -size roots


class _Cfg:
    # Minimal context for the stdlib C JSON scanner: integers stay exact ints.
    strict = True
    object_hook = object_pairs_hook = None
    parse_int = int
    parse_float = parse_constant = float
    memo = {}


def parse(data):
    # "n m\nu v w\n..." -> [n, m, u, v, w, ..., 0]; the 0 absorbs the last comma.
    return _json.make_scanner(_Cfg())((b"[" + data.translate(_T) + b"0]").decode(), 0)[0]


def gather(idx, L):
    if len(idx) == 1:
        return (L[idx[0]],)
    return itemgetter(*idx)(L)


def kruskal_neg(o, U, V, p, left, acc):
    """Union-find where a root holds -size; path halving. Appends tree edge ids."""
    ap = acc.append
    for i, a, b in zip(o, gather(o, U), gather(o, V)):
        pa = p[a]
        while pa >= 0:
            ga = p[pa]
            if ga < 0:
                a = pa
                break
            p[a] = ga
            a = ga
            pa = p[ga]
        pb = p[b]
        while pb >= 0:
            gb = p[pb]
            if gb < 0:
                b = pb
                break
            p[b] = gb
            b = gb
            pb = p[gb]
        if a == b:
            continue
        if p[a] < p[b]:
            a, b = b, a
        p[b] += p[a]
        p[a] = b
        ap(i)
        left -= 1
        if not left:
            return 0
    return left


def kruskal_self(o, U, V, p, left, acc):
    """Union-find where a root points to itself; cheap reject when parents agree."""
    s = [1] * len(p)
    ap = acc.append
    for i in o:
        u = U[i]
        v = V[i]
        a = p[u]
        b = p[v]
        if a == b:
            continue
        if a != u:
            while p[a] != a:
                p[a] = a = p[p[a]]
            p[u] = a
        if b != v:
            while p[b] != b:
                p[b] = b = p[p[b]]
            p[v] = b
        if a != b:
            if s[a] > s[b]:
                a, b = b, a
            p[a] = b
            s[b] += s[a]
            ap(i)
            left -= 1
            if not left:
                return 0
    return left


def find(p, x):
    while p[x] >= 0:
        x = p[x]
    return x


def labels(p):
    L = [x if y < 0 else y for x, y in enumerate(p)]
    while True:
        L2 = list(itemgetter(*L)(L))
        if L2 == L:
            return L
        L = L2


def solve(z):
    n = z[0]
    m = z[1]
    if n == 1:
        return 0
    if m < n - 1:
        return -1
    e = 3 * m + 2
    U = z[2:e:3]
    V = z[3:e:3]
    if 2.5 * n < m < 20 * n:
        # A vertex on no edge makes the graph disconnected; cheap C-level-ish scan.
        seen = bytearray(n)
        for x in U:
            seen[x] = 1
        for x in V:
            seen[x] = 1
        if 0 in seen:
            return -1
    W = z[4:e:3]
    key = W.__getitem__
    left = n - 1
    acc = []
    if m > DENSE * n:
        p = [-1] * n
        k = int(n * 4.2) + n   # about n ln n edges connect a random dense graph
        step = m // 1024 + 1
        smp = sorted(W[::step])
        t = smp[min(len(smp) - 1, len(smp) * k // m)]
        light = list(compress(range(m), map(le, W, repeat(t))))
        left = kruskal_neg(sorted(light, key=key), U, V, p, left, acc)
        if left:
            big = min(range(n), key=p.__getitem__)  # root of the largest component
            out = [x for x in range(n) if (p[x] < 0 and x != big) or (p[x] >= 0 and find(p, x) != big)]
            if len(out) <= SCAN:
                # Every edge still useful touches a vertex outside the big component.
                I = set()
                for x in out:
                    for L in (U, V):
                        j = -1
                        try:
                            while True:
                                j = L.index(x, j + 1)
                                I.add(j)
                        except ValueError:
                            pass
                I = [j for j in I if W[j] > t]
            else:
                g = labels(p).__getitem__
                I = list(compress(range(m), map(ne, map(g, U), map(g, V))))
            if I:
                left = kruskal_neg(sorted(I, key=key), U, V, p, left, acc)
    elif m >= SELF * n:
        left = kruskal_self(sorted(range(m), key=key), U, V, list(range(n)), left, acc)
    else:
        # Tree-like graphs (chain, star): almost every edge is accepted.
        left = kruskal_neg(sorted(range(m), key=key), U, V, [-1] * n, left, acc)
    if left:
        return -1
    return sum(gather(acc, W))


def main():
    ind = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outd = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = [x for x in os.listdir(ind) if x.endswith(".in")][0]
    with open(os.path.join(ind, name), "rb") as f:
        data = f.read()
    ans = solve(parse(data))
    fd = os.open(os.path.join(outd, name[:-3] + ".out"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, b"%d\n" % ans)
    os.close(fd)
    # Answer is written and closed: skip teardown of ~300k ints.
    os._exit(0)


if __name__ == "__main__":
    import gc
    gc.disable()  # only a few large containers are allocated
    main()
