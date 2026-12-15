"""Tests: brief examples, edge cases and a small fuzz against a plain Prim oracle."""
import os
import random
import subprocess
import sys
import tempfile
import unittest

import main

HERE = os.path.dirname(os.path.abspath(__file__))
M = 1 << 62


def run(text):
    return main.solve(main.parse(text.encode()))


def prim(n, edges):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        if u != v:
            adj[u].append((v, w))
            adj[v].append((u, w))
    seen = [False] * n
    dist = [None] * n
    dist[0] = 0
    total = 0
    for _ in range(n):
        x = -1
        for y in range(n):
            if not seen[y] and dist[y] is not None and (x < 0 or dist[y] < dist[x]):
                x = y
        if x < 0:
            return -1
        seen[x] = True
        total += dist[x]
        for y, w in adj[x]:
            if not seen[y] and (dist[y] is None or w < dist[y]):
                dist[y] = w
    return total


class Examples(unittest.TestCase):
    def test_brief(self):
        self.assertEqual(run("4 5\n0 1 1\n1 2 2\n2 3 3\n0 3 4\n1 3 5\n"), 6)

    def test_one_vertex(self):
        self.assertEqual(run("1 0\n"), 0)
        self.assertEqual(run("1 2\n0 0 5\n0 0 7\n"), 0)

    def test_no_edges(self):
        self.assertEqual(run("3 0\n"), -1)

    def test_big_weights(self):
        text = "6 11\n0 0 5\n0 1 4611686018427387903\n1 0 4611686018427387902\n2 2 0\n" \
               "1 2 4611686018427387903\n2 3 0\n3 4 9007199254740993\n4 3 9007199254740995\n" \
               "4 5 4611686018427387903\n3 5 4611686018427387903\n5 5 1\n"
        self.assertEqual(run(text), 4611686018427387902 + 4611686018427387903 * 2 + 9007199254740993)

    def test_isolated_vertex(self):
        edges = [(u, v, 1) for u in range(5) for v in range(u + 1, 5)]
        text = "6 %d\n" % len(edges) + "".join("%d %d %d\n" % e for e in edges)
        self.assertEqual(run(text), -1)

    def test_dense_path(self):
        rng = random.Random(1)
        n = 40
        edges = [(u, v, rng.randrange(M)) for u in range(n) for v in range(u + 1, n)]
        edges += [(u, v, rng.randrange(M)) for u, v in [rng.sample(range(n), 2) for _ in range(300)]]
        rng.shuffle(edges)
        text = "%d %d\n" % (n, len(edges)) + "".join("%d %d %d\n" % e for e in edges)
        self.assertEqual(run(text), prim(n, edges))

    def test_kit_examples(self):
        kit = os.environ.get("MST_KIT_EXAMPLES")
        if not kit:
            self.skipTest("set MST_KIT_EXAMPLES to the kit's examples directory")
        for name in sorted(os.listdir(os.path.join(kit, "input"))):
            with open(os.path.join(kit, "input", name), "rb") as f:
                got = main.solve(main.parse(f.read()))
            with open(os.path.join(kit, "reference", name[:-3] + ".out")) as f:
                self.assertEqual(str(got), f.read().strip(), name)


class Fuzz(unittest.TestCase):
    def test_random(self):
        rng = random.Random(2026)
        for _ in range(400):
            n = rng.choice([1, 2, 3, 5, 8, 12, 20])
            m = rng.choice([rng.randint(0, 3 * n), rng.randint(8 * n + 1, 10 * n + 4), n - 1])
            mode = rng.randrange(4)
            edges = []
            for _ in range(max(0, m)):
                u = rng.randrange(n)
                v = u if rng.random() < 0.1 else rng.randrange(n)
                if mode == 0:
                    w = rng.randrange(M)
                elif mode == 1:
                    w = rng.randint(0, 3)
                elif mode == 2:
                    w = rng.choice([0, M - 1, 1 << 53, (1 << 53) + 1])
                else:
                    w = rng.randrange(10 ** rng.randint(0, 18))
                edges.append((u, v, w))
            text = "%d %d\n" % (n, len(edges)) + "".join("%d %d %d\n" % e for e in edges)
            exp = 0 if n == 1 else prim(n, edges)
            self.assertEqual(run(text), exp, text)


class FileIO(unittest.TestCase):
    def test_reads_and_writes_files(self):
        with tempfile.TemporaryDirectory() as d:
            ind = os.path.join(d, "in")
            outd = os.path.join(d, "out")
            os.mkdir(ind)
            os.mkdir(outd)
            with open(os.path.join(ind, "f01.in"), "w") as f:
                f.write("3 3\n0 1 5\n1 2 4611686018427387903\n0 2 4611686018427387903\n")
            env = dict(os.environ, MAKEFUN_INPUT_DIR=ind, MAKEFUN_OUTPUT_DIR=outd)
            subprocess.run([sys.executable, "-P", "-s", os.path.join(HERE, "main.py")],
                           cwd="/", env=env, check=True, stdin=subprocess.DEVNULL)
            with open(os.path.join(outd, "f01.out")) as f:
                self.assertEqual(f.read(), "4611686018427387908\n")


if __name__ == "__main__":
    unittest.main()
