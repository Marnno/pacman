"""Smooth, real-time movement shared by the player and the ghosts.

An entity always travel form the center of a tile towards the center
of the next tile in 'direction'; 'progress' goes from 0.0 (on 'tile')
to 1.0 (arrived). Speeds are in cells per second,
so the movement does not depend on the frame rate.

A new direction is only chosen on a cell center:
this keeps entities aligned on the corridors.
"""

from abc import ABC, abstractmethod
from typing import Final

from maze import DIRECTIONS, EAST, NORTH, SOUTH, WEST, Maze


Cell = tuple[int, int]
Position = tuple[float, float]

EPSILON: Final[float] = 1e-9
OPPOSITE: Final[dict[int, int]] = {
    NORTH: SOUTH, SOUTH: NORTH, EAST: WEST, WEST: EAST
}


def step_cell(cell: Cell, direction: int, n: int = 1) -> Cell:
    """Cell reached by moving 'n' cells in a direction.

    Args:
        cell: Starting cell (x, y)
        direction: NORTH, EAST, SOUTH or WEST
        n: Number of cells

    Returns:
        The resulting cell (may be outside the maze)
    """
    dx, dy = DIRECTIONS[direction]
    return cell[0] + dx * n, cell[1] + dy * n


class Mover(ABC):
    """Base class for anything that moves smoothly in the maze"""

    def __init__(self, maze: Maze, start: Cell) -> None:
        """Place the entity on a cell center, not moving.

        Args:
            maze: Maze the entity moves in.
            start: Starting cell.
        """
        self.maze = maze
        self.tile: Cell = start
        self.direction: int | None = None
        self.progress = 0.0
        self._reverse_pending = False

    @abstractmethod
    def speed(self) -> float:
        """Current speed, in cells per second"""

    @abstractmethod
    def choose_direction(self) -> int | None:
        """Direction to take from the current cell center (None = stop)"""

    def can_move(self, cell: Cell, direction: int) -> bool:
        """Wether a step from 'cell' in 'direction' is allowed.

        Args:
            cell: Starting cell
            direction: Direction of the step

        Returns:
            False if a wall, the border or a '42' cell is in the way
        """
        nx, ny = step_cell(cell, direction)
        return (not self.maze.has_wall(cell[0], cell[1], direction)
                and self.maze.in_bounds(nx, ny)
                and not self.maze.is_blocked(nx, ny))

    @property
    def next_tile(self) -> Cell:
        """Cell the entity is heading to"""
        if self.direction is None:
            return self.tile
        return step_cell(self.tile, self.direction)

    @property
    def cell(self) -> Cell:
        """Cell the entity is mostly on (for targets and pacgums)"""
        return self.tile if self.progress < 0.5 else self.next_tile

    @property
    def position(self) -> Position:
        """Exact position in cells (x, y), for drawing and collisions."""
        if self.direction is None:
            return float(self.tile[0]), float(self.tile[1])
        dx, dy = DIRECTIONS[self.direction]
        return (self.tile[0] + dx * self.progress,
                self.tile[1] + dy * self.progress)

    def place(self, cell: Cell) -> None:
        """Teleport on a cell center and stop.

        Args:
            cell: Destination cell.
        """
        self.tile = cell
        self.direction = None
        self.progress = 0.0
        self._reverse_pending = False

    def reverse(self) -> None:
        """Trun back. Between two cells the U-turn is immediate; on a cell
        center it is applied at the next decision."""
        if self.direction is None:
            return
        if self.progress > 0.0:
            self.tile = self.next_tile
            self.progress = 1.0 - self.progress
            self.direction = OPPOSITE[self.direction]
        else:
            self._reverse_pending = True

    def _decide(self) -> int | None:
        """Pending U-turn first, otherwise 'choose_direction'"""
        if self._reverse_pending and self.direction is not None:
            self._reverse_pending = False
            back = OPPOSITE[self.direction]
            if self.can_move(self.tile, back):
                return back
        return self.choose_direction()

    def move(self, dt: float) -> None:
        """Advance for 'dt' seconds, possibly across several cells.

        Args:
            dt: Elapsed time in seconds
        """
        distance = self.speed() * max(dt, 0.0)
        while distance > EPSILON:
            if self.progress == 0.0:
                self.direction = self._decide()
                if (self.direction is None
                        or not self.can_move(self.tile, self.direction)):
                    self.direction = None
                    return
            length = min(distance, 1.0 - self.progress)
            self.progress += length
            distance -= length
            if self.progress >= 1.0 - EPSILON:
                self.tile = self.next_tile
                self.progress = 0.0
