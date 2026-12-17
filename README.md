[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/febry10/futoshiki-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/febry10/futoshiki-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz Solver

Fast exact Futoshiki puzzle solver in pure Python (standard library only),
written for the [make.fun](https://make.fun) bounty
**Futoshiki Blitz: Fastest Inequality Grid Solver**.

## Usage

The program reads a batch of puzzles from `/input/<id>.in` (when run under
the make.fun harness) and writes the solved grids to `/output/<id>.out`.
Run by hand it reads from stdin and writes to stdout:

```sh
python3 main.py < sample.txt
```

## Input format

```
T
N K
< N lines of N integers, 0 = empty, 1..N = given >
< K lines: r1 c1 r2 c2 (0-based), meaning grid[r1][c1] < grid[r2][c2] >
... (repeated T times)
```

`1 <= T <= 32`, `4 <= N <= 8`. Every puzzle has a unique solution.

## Output format

For each puzzle, in input order, its solved grid as N lines of N
space-separated integers.

## Method

Bitmask domains + queue-driven arc consistency + MRV search:

- Each cell's possible values are a bitmask.
- A work queue propagates every domain shrink: a singleton value leaves
  its row and column, and each inequality pushes the other cell's bound
  (`a < b` trims `a` below `b`'s maximum and `b` above `a`'s minimum),
  carrying bounds through empty cells.
- Hidden singles: a value that fits in only one cell of a row or column
  is forced there.
- Branching picks the cell with the fewest remaining values (MRV) and
  tries its values smallest-first, with forward checking.

Deterministic, no network, no randomness. Correctness first (a wrong
grid scores zero), speed second.

## License

MIT — see `LICENSE`.
