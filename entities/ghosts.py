"""The four ghosts and their original Chase algorithms.

Blinky (red)    "Shadow" targets Pacman's cell.
Pinky  (pink)   "Speedy" targets 4 cells in front of Pacman.
Inky   (cyan)   "Bashful" uses Blinky: target = Blinky' position mirrored
                          around the cell 2 cells in front of Pacman.

Clyde  (orange) "Pokey" chases Pacman when farther than 8 cells,
                        otherwise runs back to his corner.
"""

import random
from typing import ClassVar, Final

from entities.ghost import ChaseContext, Color, Ghost, line_distance
from entities.ghost_rules import GhostMode, LevelRules
from entities.mover import Cell, step_cell
from maze import NORTH, Maze


# O.G game has an overflow bug: when Pacman faces up, the cell
# "in front" is also shifted left by the same amount. False = logical behavior
OG_UP_BUG: Final[bool] = True
CLYDE_SHY_DISTANCE: Final[int] = 8


def cell_ahead(cell: Cell, direction: int | None, n: int) -> Cell:
    """Cell "n" cells in front of Pacman, with the original bug.

    Args:
        cell: Pacman's cell
        direction: Direction Pacman is moving in
        n: Number of cells

    Returns:
        The cell in front (may be outside the maze, which is fine)
    """
    if direction is None:
        return cell
    ahead = step_cell(cell, direction, n)
    if OG_UP_BUG and direction == NORTH:
        ahead = (ahead[0] - n, ahead[1])
    return ahead


class Blinky(Ghost):
    """Red Ghost: direct pursuer, speeds up when few pacgums remain"""
    name: ClassVar[str] = "Blinky"
    color: ClassVar[Color] = (255, 0, 0)

    def __init__(self, maze: Maze, home: Cell, rules: LevelRules,
                 rng: random.Random) -> None:
        super().__init__(maze, home, rules, rng)
        self.elroy = 0

    def chase_target(self, ctx: ChaseContext) -> Cell:
        """Pacman's own cell"""
        return ctx.pacman

    def target(self) -> Cell:
        """In Cruise"""
