from __future__ import annotations

import random
import time
from typing import ClassVar

from src.antfarm.sim import ant, colony, food
from src.antfarm.ui import canvas

# Potentail spaces for Ants or Food
_PASSABLE: frozenset[int] = frozenset({canvas.GRASS, canvas.DIRT})


class Simulation:
    """Owns all mutable simulation state and drives each tick.

    The class is the single source of truth for ant positions, food positions,
    and spawn timers.  ``main.py`` calls :meth:`step` once per rendered frame
    and the reconcile helpers whenever a slider value changes.
    """

    # Frames between automatic single-item spawns (~5 s / ~10 s at 60 fps).
    FOOD_SPAWN_INTERVAL: ClassVar[int] = 300
    ANT_SPAWN_INTERVAL: ClassVar[int] = 600

    def __init__(
        self,
        home: colony.Colony,
        ants: list[ant.Ant],
        foods: list[food.Food],
        grid: list[list[int]],
        rng: random.Random,
    ) -> None:
        self.colony: colony.Colony = home
        self.ants: list[ant.Ant] = ants
        self.foods: list[food.Food] = foods
        self.grid: list[list[int]] = grid
        self.rng: random.Random = rng
        self._frame_counter: int = 0
        self._food_spawn_timer: int = 0
        self._ant_spawn_timer: int = 0

    def step(self, speed: int, fps: int = canvas.FPS) -> None:
        """Advance the simulation by one rendered frame.

        Ants move at ``speed`` steps per second; spawn timers tick every frame
        regardless of speed.
        """
        self._frame_counter += 1
        ticks_per_step = max(1, fps // max(1, speed))
        if self._frame_counter % ticks_per_step == 0:
            self._step_ants()

        self._food_spawn_timer += 1
        self._ant_spawn_timer += 1
        if self._food_spawn_timer >= self.FOOD_SPAWN_INTERVAL:
            self._food_spawn_timer = 0
            self._spawn_food()
        if self._ant_spawn_timer >= self.ANT_SPAWN_INTERVAL:
            self._ant_spawn_timer = 0
            self._spawn_ant()

    def reconcile_ants(self, target: int) -> None:
        """Add or remove ants so ``len(self.ants) == target``.

        New ants are placed near the colony.  Surplus ants are trimmed from
        the tail of the list (most-recently added removed first).
        """
        while len(self.ants) < target:
            if not self._spawn_ant():
                break  # no passable cell found — grid is saturated
        if len(self.ants) > target:
            self.ants = self.ants[:target]

    def reconcile_food(self, target: int) -> None:
        """Add or remove food items so ``len(self.foods) == target``."""
        while len(self.foods) < target:
            if not self._spawn_food():
                break  # grid is full
        if len(self.foods) > target:
            self.foods = self.foods[:target]

    def _step_ants(self) -> None:
        """Advance every ant one cell according to its movement policy."""
        for a in self.ants:
            a.step(self.grid, _PASSABLE, self.rng)

    def _spawn_food(self) -> bool:
        """Place one food item on a random open passable cell.

        Returns ``True`` if a cell was found and food was added, ``False``
        when the grid has no remaining open passable cells.

        TODO: bias placement toward the edges of the map to reward exploration.
        """
        occupied: set[tuple[int, int]] = {(f.col, f.row) for f in self.foods}
        occupied.add((self.colony.col, self.colony.row))
        candidates: list[tuple[int, int]] = [
            (c, r)
            for r in range(canvas.GRID_ROWS)
            for c in range(canvas.GRID_COLS)
            if self.grid[r][c] in _PASSABLE and (c, r) not in occupied
        ]
        if not candidates:
            return False
        c, r = self.rng.choice(candidates)
        self.foods.append(food.Food(c, r))
        return True

    def _spawn_ant(self) -> bool:
        """Place one ant on a random passable cell within 5 cells of the colony.

        Returns ``True`` if a placement was found, ``False`` after 100 failed
        attempts (colony neighbourhood is fully occupied).

        TODO: implement a proper birth-rate model tied to food returned.
        """
        for _ in range(100):
            dc = self.rng.randint(-5, 5)
            dr = self.rng.randint(-5, 5)
            nc = self.colony.col + dc
            nr = self.colony.row + dr
            if (
                0 <= nc < canvas.GRID_COLS
                and 0 <= nr < canvas.GRID_ROWS
                and self.grid[nr][nc] in _PASSABLE
            ):
                self.ants.append(ant.Ant(nc, nr))
                return True
        return False


def seed_world(
    seed: int,
    grid: list[list[int]],
    num_ants: int,
    num_food: int,
) -> Simulation:
    """Place a colony, initial ants, and initial food; return a :class:`Simulation`."""
    rng = random.Random(seed * time.time())

    passable_inner: list[tuple[int, int]] = [
        (c, r)
        for r in range(5, canvas.GRID_ROWS - 5)
        for c in range(5, canvas.GRID_COLS - 5)
        if grid[r][c] in (canvas.GRASS, canvas.DIRT)
    ]
    col_c, col_r = rng.choice(passable_inner)
    home = colony.Colony(col_c, col_r)
    grid[col_r][col_c] = canvas.DIRT  # colony occupies bare earth

    ants: list[ant.Ant] = []
    for _ in range(num_ants):
        for _ in range(100):
            dc, dr = rng.randint(-5, 5), rng.randint(-5, 5)
            nc, nr = home.col + dc, home.row + dr
            if (
                0 <= nc < canvas.GRID_COLS
                and 0 <= nr < canvas.GRID_ROWS
                and grid[nr][nc] in (canvas.GRASS, canvas.DIRT)
            ):
                ants.append(ant.Ant(nc, nr))
                break

    open_cells: list[tuple[int, int]] = [
        (c, r)
        for r in range(canvas.GRID_ROWS)
        for c in range(canvas.GRID_COLS)
        if grid[r][c] in (canvas.GRASS, canvas.DIRT)
    ]
    rng.shuffle(open_cells)
    foods: list[food.Food] = [food.Food(c, r) for c, r in open_cells[:num_food]]

    return Simulation(home, ants, foods, grid, rng)
