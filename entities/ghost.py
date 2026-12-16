"""Common behavior of the four ghosts.

Decision rule, applied on every cell center:
    1. a ghost never turns back by itself (only on a mode change)
    2. among the open directions, it takes the one whose next cell is
        closest to its target cell (straight-line distance)
    3. ties are broken in the order Up, Left, Down, Right.
Only the target cell differs from one ghost to another.

Ghosts move smoothly between cells, like Player (see Mover).
"""

import random
from abc import abstractmethod
from dataclasses import dataclass
from typing import ClassVar, Final

from entities.ghost_rules import EYES_SPEED, MAX_SPEED, GhostMode, LevelRules
from entities.mover import OPPOSITE, Cell, Mover, Position, step_cell
from maze import EAST, NORTH, SOUTH, WEST, Maze

Color = tuple[int, int, int]

PRIORITY: Final[tuple[int, ...]] = (NORTH, WEST, SOUTH, EAST)
TONGUE_FRAMES: Final[int] = 2
FRAME_TIME: Final[float] = 0.15


def line_distance(a: Cell, b: Cell) -> int:
    """Squared straight-line distance"""
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


@dataclass(frozen=True)
class ChaseContext:
    """What ghosts need to know about the others before moving.

    Attributes:
        pacman: Pacman's cell
        pacman_direction: Direction Pacman is moving in
        blinky: Blinky's cell (needed by Inky)
    """

    pacman: Cell
    pacman_direction: int | None
    blinky: Cell


class Ghost(Mover):
    """Abstract ghost: subclasses only define their chase target"""

    name: ClassVar[str] = "ghost"
    color: ClassVar[Color] = (255, 255, 255)

    def __init__(self, maze: Maze, home: Cell, rule: LevelRules,
                 rng: random.Random) -> None:
        """Create a ghost in its home corner.

        Args:
            maze: Maze of the level
            home: Corner where it starts, scatters and respawns
            rules: Speeds and timings of the level
            rng: Random generator used in frightened mode
        """
        super().__init__(maze, home)
        self.home = home
        self.rules = rule
        self.rng = rng
        self.mode = GhostMode.SCATTER
        self.context: ChaseContext | None = None
        self.respawn_timer = 0.0
        self.facing = NORTH
        self.anim_timer = 0.0

    def ghost_pos(self) -> Position:
        """Exact position in cells, for drawing"""
        return self.position

    def frame(self) -> tuple[int, int]:
        """Direction to face and tongue image index, for drawing"""
        i = int(self.anim_timer / FRAME_TIME) % TONGUE_FRAMES
        return self.facing, i

    @abstractmethod
    def chase_target(self, ctx: ChaseContext) -> Cell:
        """Personal target cell in Chase mode"""

    def scatter_target(self) -> Cell:
        """Target in Scatter mode: the ghost's own corner"""
        return self.home

    def target(self) -> Cell:
        """Target cell for the current mode"""
        if self.mode is GhostMode.EATEN:
            return self.home
        if self.mode is GhostMode.SCATTER or self.context is None:
            return self.scatter_target()
        return self.chase_target(self.context)

    def speed_ratio(self) -> float:
        """Speed as a fraction of MAX_SPEED for the current mode"""
        if self.mode is GhostMode.EATEN:
            return EYES_SPEED
        if self.mode is GhostMode.FRIGHTENED:
            return self.rules.frightened_speed
        return self.rules.ghost_speed

    def speed(self) -> float:
        """Speed in cells per second"""
        return MAX_SPEED * self.speed_ratio()

    def choose_direction(self) -> int | None:
        """Apply the original decision rule on a cell center"""
        if self.mode is GhostMode.EATEN and self.tile == self.home:
            return None
        open_dirs = [d for d in PRIORITY if self.can_move(self.tile, d)]
        if not open_dirs:
            return None
        back = OPPOSITE[self.direction] if self.direction else None
        options = [d for d in open_dirs if d != back] or open_dirs
        if self.mode is GhostMode.FRIGHTENED:
            return self._random_direction(options)
        goal = self.target()
        return min(options,
                   key=lambda d: line_distance(step_cell(self.tile, d), goal))

    def _random_direction(self, options: list[int]) -> int:
        """Original frightened rule: draw a random direction; if it is not
        allowed, try the next ones in the order Up, Left, Down, Right"""
        start = self.rng.randrange(len(PRIORITY))
        for i in range(len(PRIORITY)):
            candidate = PRIORITY[(start + i) % len(PRIORITY)]
            if candidate in options:
                return candidate
        return options[0]

    def set_mode(self, mode: GhostMode) -> None:
        """Switch between Scatter and Chase (forces a U-turn).

        Args:
            mode: SCATTER or CHASE
        """
        if (self.mode in (GhostMode.SCATTER, GhostMode.CHASE)
                and mode is not self.mode):
            self.mode = mode
            self.reverse()

    def frighten(self) -> None:
        """Turn blue and make a U-turn (eaten ghosts are not affected)"""
        if self.mode is GhostMode.EATEN:
            return
        if self.mode is not GhostMode.FRIGHTENED:
            self.reverse()
        self.mode = GhostMode.FRIGHTENED

    def calm_down(self, mode: GhostMode) -> None:
        """End of frightened mode: back to Scatter/Chase, no U-turn.

        Args:
            mode: Current global mode
        """
        if self.mode is GhostMode.FRIGHTENED:
            self.mode = mode

    def eat(self, respawn_delay: float) -> None:
        """Pacman ate this ghost: eyes go home, respawn after a delay.

        Args:
            respawn_delay: Seconds before respaswning in its corner
        """
        self.place(self.home)
        self.mode = self.mode
        self.respawn_timer = 0.0

    def respawn(self, mode: GhostMode) -> None:
        """Reappear in the home corner.

        Args:
            mode: Current global mode (SCATTER or CHASE)
        """
        self.place(self.home)
        self.mode = mode
        self.respawn_timer = 0.0

    def update(self, dt: float, mode: GhostMode) -> None:
        """Advance one frame.

        Args:
            dt: Elapsed time in seconds
            mode: Current global mode, used when respawning
        """
        self.anim_timer += dt
        if self.direction is not None:
            self.facing = self.direction
        if self.mode is GhostMode.EATEN:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0.0:
                self.respawn(mode)
                return
        self.move(dt)
