[![make.fun](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa.svg)](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa)
[![rank](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/muhammadaldy198/radix-spanning-7396/rank.svg)](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/leaderboard)
[![reward](https://make.fun/badge/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa/muhammadaldy198/radix-spanning-7396/reward.svg)](https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa)

Entry for the make.fun bounty: https://make.fun/bounty/u-hamsyh-minimum-spanning-tree-blitz-fastest-solver-0ebf78fa

# Minimum spanning tree, Kruskal with a dense-graph filter

`main.py` reads `/input/<id>.in` and writes the MST weight (or `-1`) to `/output/<id>.out`.
It uses Python 3.13's standard library only. Weights stay exact Python ints, so 62-bit
weights and answers above 2^63 are handled without floats.

## Design

- **Parse.** The input bytes get spaces and newlines translated to commas. The result is
  wrapped as a JSON array and read by the stdlib C scanner (`_json.make_scanner`). Three
  strided slices then give `U`, `V` and `W`.
- **Early exits.** `n == 1` returns 0 and `m < n - 1` returns -1. When `2.5n < m < 20n`, a
  bytearray scan looks for a vertex on no edge.
- **Dense graphs (`m > 8n`).** A 1/1024 sample of the weights sets a threshold that keeps
  about `5.2n` light edges (`compress` + `operator.le`, all C loops). Kruskal runs on those
  first. If a few vertices are still outside the big component, their edges are found by
  `list.index`. Otherwise every remaining edge is filtered by component labels. On the
  390-vertex complete graph this sorts about 2k edges instead of 78k.
- **Sparse graphs.** The edge ids are sorted with `sorted(range(m), key=W.__getitem__)`,
  then Kruskal runs with one of two union-find layouts:
  - `m >= 2n`: self-rooted parents plus a size list. Equal parents reject an edge cheaply.
  - tree-like (chain, star): roots hold `-size`, with path halving, and endpoints are
    gathered once with `itemgetter`.
  Tree edge ids are collected and summed at the end.
- **Startup.** `gc.disable()`, a raw `os.write`, and `os._exit(0)` after the output file is
  closed. Interpreter teardown is skipped.

## Benchmark

In-process `time.process_time`, median of 11 runs per kind, all solvers interleaved, on a
shared and loaded 4-core machine. Only the ratios mean anything. The inputs are replicas
built from the hidden-test descriptions (`gen2.py`, not in this repo) plus the kit's
practice test. *inc* is the earlier `_json` + Kruskal entry. *up2* is the packed-key sort
entry.

| kind | inc ms | up2 ms | this ms |
|---|---:|---:|---:|
| p1-practice | 80.6 | 91.4 | 81.3 |
| dense390 | 92.6 | 115.9 | 39.7 |
| repeated123 | 86.7 | 117.3 | 94.6 |
| chain | 137.0 | 113.7 | 115.0 |
| star | 132.3 | 108.3 | 89.5 |
| disconn1 | 25.1 | 33.0 | 25.2 |
| loops-repeat | 75.0 | 90.4 | 86.2 |
| zeros-giants | 79.0 | 98.6 | 81.6 |
| disconn-max | 162.4 | 137.3 | 118.2 |
| **total** | **870.6** | **906.1** | **731.1** |

Total: 0.84x inc and 0.81x up2. The weakest kind is loops-repeat, at 1.15x the better
of the two older entries. repeated123 is 1.09x.

A second run of the final `main.py` (median of 7) agreed on the totals: 699.9 against
831.7 (inc) and 859.6 (up2), or 0.84x and 0.81x. In that run every kind was within
about 1.07x of the better older entry: disconn1 1.07x, loops-repeat 1.05x, repeated123
1.02x, zeros-giants 0.99x. The per-kind ratios move by about 10% between runs on this
machine. On loops-repeat, repeated123 and disconn1 this entry roughly ties inc at best.
Its lead comes from dense390 (2.4x faster), star, chain and disconn-max.

## Correctness

- All kit examples match their references, the practice test included.
- More than 2,000 random small graphs were checked against a Prim oracle with 0 failures.
  The graphs include loops, repeated edges, disconnected and isolated vertices, n = 1,
  w = 0, w = 2^62 - 1, weights around 2^53, and weights 0 to 3. Each code path is covered,
  including the dense filter, both union-find layouts, and the isolated-vertex scan.

## Usage

```
MAKEFUN_INPUT_DIR=/path/in MAKEFUN_OUTPUT_DIR=/path/out python3 -P -s main.py
python3 -m unittest -v test_entry      # MST_KIT_EXAMPLES=<kit>/examples also checks the kit
```

Without the environment variables it reads `/input` and writes `/output`.

## Checklist

- [x] Reads the only file in `/input`, writes `/output/<id>.out`, one line
- [x] Exact integers: 62-bit weights, answer above 2^63
- [x] Loops, repeated edges, disconnected graphs, isolated vertex, n = 1, m = 0
- [x] Standard library only, no recursion
- [x] Kit examples and fuzz pass
- [x] MIT license
