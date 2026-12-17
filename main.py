#!/usr/bin/env python3
"""Futoshiki solver: Latin square + inequality constraints.

Strategy (pure Python, tuned for speed):
  * Per-cell candidate bitmasks (bit v set <=> value v still possible).
  * Queue-driven propagation:
      - a singleton cell removes its value from all row/column peers;
      - an inequality a < b prunes a to values below max(b) and b to
        values above min(a) -- this pushes bounds through empty cells
        and along inequality chains via the queue;
      - hidden singles in every row/column (a value that fits in only
        one cell of a unit is forced there), detected with a
        seen/twice bit trick, plus naked-pair elimination.
  * Branching on the fewest-candidates cell (MRV, ties broken toward
    the most inequality-constrained cell), values ascending,
    so output is deterministic.  Every puzzle has a unique solution.

I/O: grading mode reads the single ``<id>.in`` file in /input and
writes /output/<id>.out.  INPUT_DIR / OUTPUT_DIR environment
variables override those directories (for local simulation).  When no
``.in`` file is present, it falls back to stdin -> stdout.
"""

import os
import sys

# peers/units depend only on N; cache them across puzzles in a batch.
_STRUCTURE_CACHE = {}


def _structure(n):
    cached = _STRUCTURE_CACHE.get(n)
    if cached is not None:
        return cached
    peers = []
    for r in range(n):
        for c in range(n):
            ps = [r * n + cc for cc in range(n) if cc != c]
            ps += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(ps))
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    cached = (tuple(peers), tuple(units))
    _STRUCTURE_CACHE[n] = cached
    return cached


def _solve(n, givens, inequalities, limit=1):
    """Return up to ``limit`` solutions as lists of candidate masks.

    givens: flat list of n*n ints (0 = empty).
    inequalities: list of (a, b) flat cell indices meaning cell a < cell b.
    """
    peers, units = _structure(n)
    m_cells = n * n
    full = (1 << (n + 1)) - 2  # bits 1..n

    # Inequality adjacency: for each cell, (other, self_is_smaller).
    ineq_adj = [[] for _ in range(m_cells)]
    for a, b in inequalities:
        ineq_adj[a].append((b, True))
        ineq_adj[b].append((a, False))
    ineq_adj = [tuple(x) for x in ineq_adj]

    solutions = []

    def propagate(masks, initial):
        """Propagate constraints in place; return masks or None."""
        stack = list(initial)
        in_queue = bytearray(m_cells)
        for cell in stack:
            in_queue[cell] = 1

        while True:
            while stack:
                cell = stack.pop()
                in_queue[cell] = 0
                mask = masks[cell]
                if mask == 0:
                    return None

                if mask & (mask - 1) == 0:  # singleton: clear peers
                    for peer in peers[cell]:
                        pm = masks[peer]
                        if pm & mask:
                            if pm == mask:
                                return None
                            pm &= ~mask
                            if pm == 0:
                                return None
                            masks[peer] = pm
                            if not in_queue[peer]:
                                in_queue[peer] = 1
                                stack.append(peer)

                for other, self_is_smaller in ineq_adj[cell]:
                    if self_is_smaller:
                        a, b = cell, other
                    else:
                        a, b = other, cell
                    ma = masks[a]
                    mb = masks[b]
                    # a < b  =>  a <= max(b) - 1,  b >= min(a) + 1
                    max_b = mb.bit_length() - 1
                    min_a = (ma & -ma).bit_length() - 1
                    na = ma & ((1 << max_b) - 2)
                    nb = mb & ~((1 << (min_a + 1)) - 1)
                    if na != ma:
                        if na == 0:
                            return None
                        masks[a] = na
                        if not in_queue[a]:
                            in_queue[a] = 1
                            stack.append(a)
                    if nb != mb:
                        if nb == 0:
                            return None
                        masks[b] = nb
                        if not in_queue[b]:
                            in_queue[b] = 1
                            stack.append(b)

            # Queue drained: look for hidden singles and naked pairs
            # in rows/columns.
            forced_any = False
            for unit in units:
                seen = 0
                twice = 0
                pair_counts = {}
                for cell in unit:
                    cm = masks[cell]
                    twice |= seen & cm
                    seen |= cm
                    if cm.bit_count() == 2:
                        pair_counts[cm] = pair_counts.get(cm, 0) + 1
                if seen != full:
                    return None  # some value has nowhere to go
                singles = seen & ~twice  # values fitting in exactly one cell
                if singles:
                    for cell in unit:
                        hit = masks[cell] & singles
                        if hit and hit != masks[cell]:
                            if hit & (hit - 1):
                                return None  # two forced values in one cell
                            masks[cell] = hit
                            forced_any = True
                            if not in_queue[cell]:
                                in_queue[cell] = 1
                                stack.append(cell)
                # Naked pair: two cells sharing the same two candidates
                # claim those values, so no other cell in the unit may
                # take them.
                for pair_mask, count in pair_counts.items():
                    if count > 2:
                        return None
                    if count != 2:
                        continue
                    for cell in unit:
                        cm = masks[cell]
                        if cm != pair_mask and cm & pair_mask:
                            cm &= ~pair_mask
                            if cm == 0:
                                return None
                            masks[cell] = cm
                            forced_any = True
                            if not in_queue[cell]:
                                in_queue[cell] = 1
                                stack.append(cell)
            if not forced_any:
                return masks

    def search(masks, initial):
        masks = propagate(masks, initial)
        if masks is None:
            return
        # MRV: branch on the non-singleton cell with fewest candidates;
        # break ties toward the cell carrying the most inequalities,
        # since fixing it propagates furthest.
        best = -1
        best_size = n + 1
        best_degree = -1
        for cell in range(m_cells):
            size = masks[cell].bit_count()
            if size > 1:
                degree = len(ineq_adj[cell])
                if size < best_size or (size == best_size
                                        and degree > best_degree):
                    best_size = size
                    best_degree = degree
                    best = cell
        if best < 0:
            solutions.append(masks)
            return
        remaining = masks[best]
        while remaining:
            bit = remaining & -remaining
            remaining ^= bit
            child = masks[:]
            child[best] = bit
            search(child, (best,))
            if len(solutions) >= limit:
                return

    masks = [full] * m_cells
    initial = []
    for cell, value in enumerate(givens):
        if value:
            masks[cell] = 1 << value
            initial.append(cell)
    # Cells touched by inequalities also need a first bounds pass.
    touched = set(initial)
    for a, b in inequalities:
        for cell in (a, b):
            if cell not in touched:
                touched.add(cell)
                initial.append(cell)
    search(masks, initial)
    return solutions


def solve_batch(data):
    """Parse the whole input (bytes) and return the output text."""
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 0
    t = nums[pos]
    pos += 1
    out_lines = []
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        givens = nums[pos:pos + n * n]
        pos += n * n
        inequalities = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            inequalities.append((r1 * n + c1, r2 * n + c2))
        solutions = _solve(n, givens, inequalities, limit=1)
        if not solutions:
            raise ValueError("puzzle has no solution")
        masks = solutions[0]
        for r in range(n):
            row = masks[r * n:(r + 1) * n]
            out_lines.append(" ".join(str(m.bit_length() - 1) for m in row))
    return "\n".join(out_lines) + "\n"


def main():
    input_dir = os.environ.get("INPUT_DIR", "/input")
    output_dir = os.environ.get("OUTPUT_DIR", "/output")
    in_name = None
    try:
        for name in sorted(os.listdir(input_dir)):
            if name.endswith(".in"):
                in_name = name
                break
    except OSError:
        in_name = None

    if in_name is None:
        # Local testing fallback: stdin -> stdout.
        sys.stdout.write(solve_batch(sys.stdin.buffer.read()))
        return

    with open(os.path.join(input_dir, in_name), "rb") as fh:
        result = solve_batch(fh.read())
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, in_name[:-3] + ".out")
    with open(out_path, "w") as fh:
        fh.write(result)


if __name__ == "__main__":
    main()
