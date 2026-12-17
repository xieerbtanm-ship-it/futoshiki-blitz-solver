[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/xieerbtanm-ship-it/futoshiki-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/xieerbtanm-ship-it/futoshiki-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz Solver

A fast pure-Python Futoshiki solver: each puzzle is a Latin square
(every row and column contains 1..N once) with some given digits and
inequality constraints between side-by-side cells, and has exactly
one solution. Speed comes from per-cell candidate bitmasks with
queue-driven propagation — singleton elimination across row/column
peers, inequality bound-pushing through empty cells, and hidden
singles — plus branching on the fewest-candidates cell (MRV).
Python 3.13 standard library only, deterministic output.

## Run

Grading mode: reads the single `<id>.in` file in `/input` and writes
the solved grids to `/output/<id>.out`.

```sh
python3 -P -s main.py
```

For local testing, when `/input` has no `.in` file it reads puzzles
from stdin and writes solutions to stdout (`INPUT_DIR` / `OUTPUT_DIR`
environment variables can override the grading directories). Input
format: first line `T`, then per puzzle a line `N K`, N rows of N
integers (0 = empty), then K lines `r1 c1 r2 c2` (0-based) meaning
cell (r1, c1) < cell (r2, c2). Output: for each puzzle, N lines of N
space-separated numbers.
