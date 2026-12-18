"""GhostTeam: the 4 ghosts, the mode timer and ghost collision.

The game only needs:

    team: GhostTeam(maze, config, level_index)
    team.update(dt, pacman_cell, pacman_direction)  # every frame
    for event in team.collitsions(pacman_position)  # after moving

    team.frighten()                                 # super-pacgum eaten
    team.update_pacgums(left, total)                # Cruise Elroy
    team.reset()                                    # after a life is lost
"""

import random
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final

from config import GameConfig
from entities.ghost import ChaseContext, Ghost
from entities.ghost_rules import GhostMode, ModeSchedule, rules_for_level
from entities.ghosts import Blinky, Pinky, Inky, Clyde
from entities.mover import Cell, Position
from maze import Maze


GHOST_COMBO: Final[bool] = False

MAX_DT: Final[float] = 0.1

HITBOX: Final[float] = 0.5
FLASH_TIME: Final[float] = 2.0


class EventKind(Enum):
    """Result of a contact between Pacman and a ghost"""

    PACMAN_CAUGHT = auto()
    GHOST_EATEN = auto()


@dataclass(frozen=True)
class GhostEvent:
    """A collision to be handled by the game.

    Attributes:
        kind: What happened
        ghost: Name of the ghost involved
        points: Score to add (GHOST_EATEN only)
    """

    kind: EventKind
    ghost: str
    points: int = 200


class GhostTeam:
    """The 4 ghosts of a level and the rules that bind them together"""

    def __init__(self, maze: Maze, config: GameConfig, level_index: int,
                 rng: random.Random | None = None) -> None:
        """Create the ghosts, one in each corner.

        Args:
            maze: Maze of the level
            config: Validated configuration
            level_index: Level index, starting at 0
            rng: Random generator (a private one by default: the maze
                generator reseeds the global "random" module)
        """
        self.rules = rules_for_level(level_index)
        self.schedule = ModeSchedule(self.rules.phases)
        self._rng = rng if rng is not None else random.Random()
        self._edible_duration = float(config.edible_duration)
        self._respawn_delay = float(config.ghost_respawn_delay)
        self._points_per_ghost = config.points_per_ghost
        right, bottom = maze.width - 1, maze.height - 1

        self.blinky = Blinky(maze, (right, 0), self.rules, self._rng)
        self.pinky = Pinky(maze, (0, 0), self.rules, self._rng)
        self.inky = Inky(maze, (right, bottom), self.rules, self._rng)
        self.clyde = Clyde(maze, (0, bottom), self.rules, self._rng)
        self.ghosts: tuple[Ghost, ...] = (
            self.blinky, self.pinky, self.inky, self.clyde
        )
        self.frightened_left = 0.0
        self.frozen = False
        self._combo = 0

    @property
    def is_frightened(self) -> bool:
        """Wether a super-pacgum effect is running"""
        return self.frightened_left > 0.0

    @property
    def is_flashing(self) -> bool:
        """Wether blue ghosts (frightened) should blink
            effect about to end)
        """
        return 0.0 < self.frightened_left <= FLASH_TIME

    def frighten(self) -> None:
        """Super-pacgum eaten: every ghost on the board turns blue"""
        self.frightened_left = self._edible_duration
        self._combo = 0
        for ghost in self.ghosts:
            ghost.frighten()

    def update_pacgums(self, left: int, total: int) -> None:
        """Tell Blinky how many pacgums remain (needed for Cruise Elroy).

        Args:
            left: Pacgums still in the maze
            total: Pacgums at the start of the level
        """
        self.blinky.update_elroy(left, total)

    def reset(self) -> None:
        """Life lost: ghosts back to their corners, timers restarted"""
        self.schedule.restart()
        self.frightened_left = 0.0
        self._combo = 0
        for ghost in self.ghosts:
            ghost.respawn(self.schedule.mode)

    def update(self, dt: float, pacman: Cell,
               pacman_direction: int | None) -> None:
        """Advance timers and move every ghost.

        Args:
            dt: Elapsed time in seconds
            pacman: Pacman's cell
            pacman_direction: Direction Pacman is moving in
        """
        if self.frozen or dt <= 0.0:
            return
        dt = min(dt, MAX_DT)
        if self.is_frightened:
            self.frightened_left = max(0.0, self.frightened_left - dt)
            if not self.is_frightened:
                for ghost in self.ghosts:
                    ghost.calm_down(self.schedule.mode)
        elif self.schedule.update(dt):
            for ghost in self.ghosts:
                ghost.set_mode(self.schedule.mode)
        context = ChaseContext(pacman, pacman_direction, self.blinky.cell)
        for ghost in self.ghosts:
            ghost.context = context
            ghost.update(dt, self.schedule.mode)

    def collisions(self, pacman: Position) -> list[GhostEvent]:
        """Check contacts with Pacman and apply their effect on ghosts.

        Args:Tell
            pacman: Pacman's exact position ("Player.position")

        Returns:
            Events for the game (lose a life, add points)
        """
        events: list[GhostEvent] = []
        for ghost in self.ghosts:
            if ghost.mode is GhostMode.EATEN:
                continue
            gx, gy = ghost.position
            if ((gx - pacman[0]) ** 2 + (gy - pacman[1]) ** 2
                    >= HITBOX ** 2):
                continue
            if ghost.mode is GhostMode.FRIGHTENED:
                factor = 2 ** self._combo if GHOST_COMBO else 1
                self._combo += 1
                ghost.eat(self._respawn_delay)
                events.append(GhostEvent(EventKind.GHOST_EATEN, ghost.name,
                                         self._points_per_ghost * factor))
            else:
                events.append(GhostEvent(EventKind.PACMAN_CAUGHT,
                                         ghost.name))
        return events
