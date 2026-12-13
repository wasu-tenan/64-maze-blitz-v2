# 64-Maze Blitz v2

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/wasu-tenan/64-maze-blitz-v2/rank.svg)](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/wasu-tenan/64-maze-blitz-v2/reward.svg)](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty [64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142): exact shortest path (4-directional steps from `S` to `E`, or `-1`) for a batch of up to 64 grid mazes, ranked by least CPU time.

Design: each maze is packed into a single Python int, one bit per cell with a zero separator bit per row, and the BFS frontier is one int expanded a whole level at a time with big-int shifts (`<<1`, `>>1`, `<<stride`, `>>stride`) masked by the unvisited open cells. Parsing is also C-speed: one `bytes.translate` turns the grid into `0`/`1` digits and `int(..., 2)` packs a whole maze at once. Corridor mazes (serpentine/perfect), whose frontier stays at one or two cells for thousands of levels, are detected after 64 levels and restarted with a per-cell BFS over a wall-padded byte grid, which is about twice as fast there.

Run: `python3 main.py` reads the batch from `$MAKEFUN_INPUT_DIR/<id>.in` (or `/input/<id>.in`) and writes answers to the matching `.out` file; with no input file it reads stdin and prints answers, e.g. `python3 main.py < sample.txt`.
