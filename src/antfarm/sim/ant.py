from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass
class Ant:
    col: int
    row: int

    def step(
        self,
        grid: list[list[int]],
        passable: frozenset[int],
        rng: random.Random,
    ) -> None:
        """Move one cell in a random passable cardinal direction (random-walk stub).

        Tries all four directions in a shuffled order and moves to the first
        one that is in-bounds and whose tile ID is in `passable`.  If no
        direction is valid the ant stays in place.
        """
        rows = len(grid)
        cols = len(grid[0])
        directions: list[tuple[int, int]] = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        rng.shuffle(directions)
        for dc, dr in directions:
            nc, nr = self.col + dc, self.row + dr
            if 0 <= nc < cols and 0 <= nr < rows and grid[nr][nc] in passable:
                self.col, self.row = nc, nr
                return
