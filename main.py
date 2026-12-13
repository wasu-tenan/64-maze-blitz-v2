"""64-Maze Blitz solver: bit-parallel breadth-first search.

Each maze is packed into one Python int, one bit per cell, with a zero
separator bit after every row (stride = columns + 1).  The whole BFS
frontier is a single int, so expanding one level is four shifts and a
few AND/OR operations on big ints, which run in C and process every
frontier cell at once instead of one cell at a time in Python.

One case defeats that: corridor mazes (serpentines, perfect mazes)
keep a frontier of one or two cells for thousands of levels, and every
level still pays big-int operations across the whole grid width.  For
those, a plain per-cell BFS that pays per visited cell is faster, so
after 64 levels a maze whose frontier is still at most two cells and
whose open density is corridor-like is restarted with the per-cell
search.  Measured on synthetic batches, that halves serpentine and
perfect-maze batches while leaving open, random and braided batches
(whose frontiers grow wide) on the bit-parallel path.

Input is the batch file in MAKEFUN_INPUT_DIR (or /input), answers go to
the matching .out file in MAKEFUN_OUTPUT_DIR (or /output).  With no
input file present, the batch is read from stdin and answers are
printed, which is how the public sample check runs.
"""

import os
import sys

# Map grid characters to binary digits: walls and row separators become
# '0', open cells (including S and E) become '1'.  After this translate,
# a whole maze is a string of '0'/'1' that int(..., 2) parses in C.
TABLE = bytes.maketrans(b"#\n.SE", b"00111")


def per_cell_distance(data, rows, cols, start, start_offset, exit_offset):
    """Plain BFS over a wall-padded byte grid, for corridor mazes.

    Visited cells are overwritten with '#', so the neighbour test is a
    single byte comparison and no separate visited set is needed.
    """
    stride = cols + 2
    grid = bytearray(b"#" * (stride * (rows + 2)))
    for row in range(rows):
        base = (row + 1) * stride + 1
        source = start + row * (cols + 1)
        grid[base:base + cols] = data[source:source + cols]
    start_row, start_col = divmod(start_offset, cols + 1)
    exit_row, exit_col = divmod(exit_offset, cols + 1)
    first = (start_row + 1) * stride + start_col + 1
    target = (exit_row + 1) * stride + exit_col + 1
    grid[first] = 35  # '#'
    queue = [first]
    head = 0
    distance = 0
    while head < len(queue):
        distance += 1
        level_end = len(queue)
        while head < level_end:
            cell = queue[head]
            head += 1
            neighbour = cell - 1
            if grid[neighbour] != 35:
                if neighbour == target:
                    return distance
                grid[neighbour] = 35
                queue.append(neighbour)
            neighbour = cell + 1
            if grid[neighbour] != 35:
                if neighbour == target:
                    return distance
                grid[neighbour] = 35
                queue.append(neighbour)
            neighbour = cell - stride
            if grid[neighbour] != 35:
                if neighbour == target:
                    return distance
                grid[neighbour] = 35
                queue.append(neighbour)
            neighbour = cell + stride
            if grid[neighbour] != 35:
                if neighbour == target:
                    return distance
                grid[neighbour] = 35
                queue.append(neighbour)
    return -1


def solve(data):
    """Return the list of answers for one batch of mazes (bytes)."""
    if not data:
        return []

    # Positions of every S and E, in maze order.  bytes.find scans in C,
    # so locating them up front is cheaper than searching row by row.
    starts = []
    pos = data.find(83)  # 'S'
    while pos >= 0:
        starts.append(pos)
        pos = data.find(83, pos + 1)
    exits = []
    pos = data.find(69)  # 'E'
    while pos >= 0:
        exits.append(pos)
        pos = data.find(69, pos + 1)

    digits = data.translate(TABLE)
    newline = data.find(10)
    count = int(data[:newline])
    pos = newline + 1
    answers = []

    for index in range(count):
        newline = data.find(10, pos)
        header = data[pos:newline].split()
        rows = int(header[0])
        cols = int(header[1])
        stride = cols + 1  # cells per row plus the separator bit
        start = newline + 1
        length = rows * stride - 1  # grid bytes, without the last newline
        start_offset = starts[index] - start
        exit_offset = exits[index] - start
        pos = start + rows * stride

        # Orient the packed grid so S sits in the low half of the int:
        # frontier ints then stay small while the search is near S, and
        # big-int operations cost in proportion to their digit length.
        # Either way the separator bit at the end of each row is zero in
        # the open mask, so a left/right shift can never wrap a frontier
        # cell into the neighbouring row.
        if start_offset * 2 <= length:
            open_mask = int(digits[start + length - 1:start - 1:-1], 2)
            frontier = 1 << start_offset
            exit_bit = 1 << exit_offset
        else:
            open_mask = int(digits[start:start + length], 2)
            frontier = 1 << (length - 1 - start_offset)
            exit_bit = 1 << (length - 1 - exit_offset)

        # Level-by-level BFS.  `unvisited` holds every open cell not yet
        # reached; one expansion step moves the frontier to all of its
        # unvisited neighbours at once.  The first 64 levels run before
        # the corridor check below, by which point a wide-frontier maze
        # has shown itself and a corridor maze has not.
        unvisited = open_mask ^ frontier
        distance = 0
        answer = -1
        settled = False
        for _ in range(64):
            if not frontier:
                settled = True
                break
            distance += 1
            frontier = ((frontier << 1) | (frontier >> 1)
                        | (frontier << stride) | (frontier >> stride)) & unvisited
            if frontier & exit_bit:
                answer = distance
                settled = True
                break
            unvisited ^= frontier

        if not settled:
            if (frontier and frontier.bit_count() <= 2
                    and rows * cols > 1500
                    and open_mask.bit_count() * 100 < 54 * rows * cols):
                # Corridor maze: restart per-cell, which pays per
                # visited cell instead of per level across the grid.
                answer = per_cell_distance(data, rows, cols, start,
                                           start_offset, exit_offset)
            else:
                while frontier:
                    distance += 1
                    frontier = ((frontier << 1) | (frontier >> 1)
                                | (frontier << stride)
                                | (frontier >> stride)) & unvisited
                    if frontier & exit_bit:
                        answer = distance
                        break
                    unvisited ^= frontier
        answers.append(answer)

    return answers


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    if os.path.isdir(input_dir):
        names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
        if names:
            name = names[0]
            with open(os.path.join(input_dir, name), "rb") as handle:
                data = handle.read()
            text = "\n".join(map(str, solve(data))) + "\n"
            output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
            if not os.path.isdir(output_dir):
                os.makedirs(output_dir, exist_ok=True)
            with open(os.path.join(output_dir, name[:-3] + ".out"), "wb") as handle:
                handle.write(text.encode())
            return

    data = sys.stdin.buffer.read()
    if data:
        sys.stdout.write("\n".join(map(str, solve(data))) + "\n")


if __name__ == "__main__":
    main()
