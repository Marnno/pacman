from entities.ghost_rules import rules_for_level
from entities.mover import OPPOSITE, Cell, Mover, Position
from maze import EAST, Maze


MOUTH = [0, 1, 2, 3, 2, 1]
FRAME_TIME = 0.1
DEFAULT_SPEED = rules_for_level(0).player_speed()


def spawn_cell(maze: Maze) -> Cell:
    """Open cell closest to the middle of the maze.

    With an even width or heightthe exact middle can be inside the
    '42' pattern, so the nearest open cell is used instead.

    Args:
        maze: The maze

    Returns:
        The spawn cell (x, y)
    """
    cx, cy = maze.width // 2, maze.height // 2
    cells = [(x, y) for y in range(maze.height) for x in range(maze.width)
             if not maze.is_blocked(x, y)]
    return min(cells, key=lambda c: (abs(c[0] - cx) + abs(c[1] - cy), c))


class Player(Mover):
    """The player-controlled Pacman"""

    def __init__(self, maze: Maze, speed: float = DEFAULT_SPEED) -> None:
        """Create Pacman in the middle of the maze

        Args:
            maze: Maze of the level
            speed: Speed in cells per second
        """
        super().__init__(maze, spawn_cell(maze))
        self._speed = speed
        self.boost: float = 1.0
        self.wanted: int | None = None
        self.facing = EAST
        self.anim_timer = 0.0

    def speed(self) -> float:
        """Speed in cells per second, multiplied by the speed cheat"""
        return self._speed * self.boost

    def respawn(self) -> None:
        """Put Pacman back in the middle of the maze, without direction."""
        self.place(spawn_cell(self.maze))
        self.wanted = None

    def current(self) -> int | None:
        """Direction Pacman is moving in (None when stopped)"""
        return self.direction

    def player_pos(self) -> Position:
        """Exact position in cells, for drawing"""
        return self.position

    def player_input(self, direction: int) -> None:
        """Remember the requested direction, turn back at once if asked

        Args:
            direction: NORTH, EAST, SOUTH, or WEST
        """
        self.wanted = direction
        if (self.direction is not None and self.progress > 0.0
                and direction == OPPOSITE[self.direction]):
            self.reverse()

    def choose_direction(self) -> int | None:
        """On a cell center: the wanted turn if possible, else go on"""
        if self.wanted is not None and self.can_move(self.tile, self.wanted):
            return self.wanted
        if (self.direction is not None
                and self.can_move(self.tile, self.direction)):
            return self.direction
        return None

    def frame(self) -> tuple[int, int]:
        """Direction to face and mouth image index, for drawing"""
        i = int(self.anim_timer / FRAME_TIME) % len(MOUTH)
        return self.facing, MOUTH[i]

    def update(self, dt: float) -> None:
        """Move for 'dt' seconds and animate the mouth moving.

        Args:
            dt: Elapsed time in seconds
        """
        self.move(dt)
        if self.direction is not None:
            self.facing = self.direction
            self.anim_timer += dt
