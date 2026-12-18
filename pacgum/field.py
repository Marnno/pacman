"""All the pacgums of a level: placement, eating and counting.

Placement rule: every open cell of the maze (not part of the '42') holds
one pacgum, except the 4 corners, which hold a super-pacgum. The ghosts
start on those corners too.
"""

from __future__ import annotations

from collections.abc import Iterator

from config import GameConfig
from entities.mover import Cell
from maze import Maze
from pacgum.pacgums import NOTHING, EatResult, Pacgum, SuperPacgum


class PacgumField:
    """The pacgums of a level.

    Attributes:
        total: Number of (super-)pacgums at the start of the level.
        left: Number not eaten yet.
    """

    def __init__(self, maze: Maze, config: GameConfig) -> None:
        """Place the pacgums of a new level.

        Args:
            maze: Maze of the level.
            config: Validated configuration (points of each pacgum).
        """
        corners = set(maze.corners())
        self._pacgums: dict[Cell, Pacgum] = {
            cell: (SuperPacgum.from_config(cell, config) if cell in corners
                   else Pacgum.from_config(cell, config))
            for cell in maze.open_cells()
        }
        self.total: int = len(self._pacgums)
        self.left: int = self.total

    @property
    def cleared(self) -> bool:
        """Whether every pacgum has been eaten (level won)."""
        return self.left == 0

    def eat_at(self, cell: Cell) -> EatResult:
        """Eat the pacgum lying on "cell", if there is one.

        Args:
            cell: Cell the player is on.

        Returns:
            The reward, or "NOTHING" if the cell holds no uneaten pacgum.
        """
        pacgum = self._pacgums.get(cell)
        if pacgum is None or pacgum.eaten:
            return NOTHING
        self.left -= 1
        return pacgum.eat()

    def remaining(self) -> Iterator[Pacgum]:
        """The pacgums still in the maze (for drawing)."""
        return (p for p in self._pacgums.values() if not p.eaten)
