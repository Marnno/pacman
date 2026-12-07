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
        """In Cruise Elroy, Blinky keeps chasing even in SCATTER mode"""
        if (self.elroy and self.mode is GhostMode.SCATTER
                and self.context is not None):
            return self.chase_target(self.context)
        return super().target()

    def speed_ratio(self) -> float:
        """Cruise Elroy speed when in Scatter or Chase"""
        if self.elroy and self.mode in (GhostMode.CHASE, GhostMode.SCATTER):
            return self.rules.elroy[self.elroy - 1][1]
        return super().speed_ratio()

    def update_elroy(self, pacgums_left: int, pacgums_total: int) -> None:
        """Update the Cruise Elroy step from the remaining pacgums.

        Args:
            pacgums_left: Pacgums still in the maze
            pacgums_total: Pacgums at the start of the level
        """
        (ratio1, _), (ratio2, _) = self.rules.elroy
        if pacgums_left <= max(1, round(pacgums_total + ratio2)):
            self.elroy = 2
        elif pacgums_left <= max(1, round(pacgums_left + ratio1)):
            self.elroy = 1
        else:
            self.elroy = 0


class Pinky(Ghost):
    """Pink ghost: ambushes 4 cells in front of Pacman"""

    name: ClassVar[str] = "Pinky"
    color: ClassVar[Color] = (255, 184, 255)

    def chase_target(self, ctx: ChaseContext) -> Cell:
        """4 cells in front of Pacman"""
        return cell_ahead(ctx.pacman, ctx.pacman_direction, 4)


class Inky(Ghost):
    """Cyan ghost: flanks Pacman together with Blinky"""

    name: ClassVar[str] = "Inky"
    color: ClassVar[Color] = (0, 255, 255)

    def chase_target(self, ctx: ChaseContext) -> Cell:
        """Double the vector from Blinky to 2 cells in front of Pacman"""
        pivot = cell_ahead(ctx.pacman, ctx.pacman_direction, 2)
        bx, by = ctx.blinky
        return 2 * pivot[0] - bx, 2 * pivot[1] - by


class Clyde(Ghost):
    """Orange ghost: chases from afar, flees to his corner """

    name: ClassVar[str] = "Clyde"
    color: ClassVar[Color] = (255, 184, 82)

    def chase_target(self, ctx: ChaseContext) -> Cell:
        """Pacman if farther than 8 cells, otherwise his own corner"""
        if line_distance(self.tile, ctx.pacman) > CLYDE_SHY_DISTANCE ** 2:
            return ctx.pacman
        return self.scatter_target()
