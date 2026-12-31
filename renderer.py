"""Drawing of the game with pygame.

Only pygame functions that have an MLX equivalent are used:
Surface (mlx_new_image), get_at (pixel read), set_at (pixel write),
fill (mlx_clear_window) and blit (mlx_put_image_to_window).
"""
# from entities.ghosts import Blinky, Pinky, Inky, Clyde
import pygame
import colorsys
import math

from image_loader import load_image
from maze import Maze, NORTH, EAST, SOUTH, WEST
from entities.player import Player
from entities.ghost_team import GhostTeam
from pacgum import PacgumField, SuperPacgum
from entities.ghost_team import GhostMode

Color = tuple[int, int, int]

BACKGROUND: Color = (0, 0, 0)
BLOCKED: Color = (255, 255, 0)
WALL_INNER: Color = (0, 0, 0)
WALL_RATIO = 8
GHOST_NAMES = ("blinky", "pinky", "inky", "clyde")
GHOST_DIRECTIONS: dict[int, str] = {
    NORTH: "up", EAST: "right", SOUTH: "down", WEST: "left"}
GHOST_FRAMES = 2
HUD_HEIGHT = 64
HUD_GAP = 12
HUD_SPACING = 40           # smallest space between two HUD elements
# real sizes of the HUD images, used if a file cannot be loaded
DIGIT_SIZE = (33, 45)
LABEL_SIZE = (195, 45)
CHEAT_PANEL_SIZE = (220, 490)
CHEAT_PANEL_GAP = 20       # space between the cheat panel and the maze
# width to keep free on each side of the maze for the cheat panel
CHEAT_PANEL_SPACE = CHEAT_PANEL_SIZE[0] + CHEAT_PANEL_GAP
PACGUM_IMAGE = "./assets/pacgums/pacgum.png"
PACGUM_SCALE = 0.5
SUPER_PACGUM_SCALE = 1.0


class Renderer:
    """Draw the game on a pygame surface. Contains no game loop."""

    def __init__(self, screen: pygame.Surface, cell: int) -> None:
        """Store the target surface and the cell size.

        Args:
            screen: Surface to draw on (the window).
            cell: Size of one maze cell in pixels.
        """
        self.screen: pygame.Surface = screen
        self.cell: int = cell
        self.wall: int = max(1, cell // WALL_RATIO)
        self.sprite_size: int = max(1, cell - 2 * self.wall)
        pacman: list[pygame.Surface] = [
            self.resize(load_image(f"./assets/player/player{i}.png"),
                        self.sprite_size)
            for i in range(1, 5)]
        self.pac_man: dict[int, list[pygame.Surface]] = {
            direction: [self.orient(image, direction) for image in pacman]
            for direction in (NORTH, EAST, SOUTH, WEST)}
        pacgum_image = load_image(PACGUM_IMAGE)
        self.pacgum_sprite: pygame.Surface = self.resize(
            pacgum_image, max(1, int(cell * PACGUM_SCALE))
        )
        self.super_pacgum_sprite: pygame.Surface = self.resize(
            pacgum_image, max(1, int(cell * SUPER_PACGUM_SCALE))
        )
        self.ghost: dict[str, dict[int, list[pygame.Surface]]] = {}
        for name in GHOST_NAMES:
            self.ghost[name] = {}
            for direction, word in GHOST_DIRECTIONS.items():
                self.ghost[name][direction] = [
                    self.resize(load_image(
                        f"./assets/ghost/{name}_{word}_{frame}.png"),
                        self.sprite_size)
                    for frame in range(GHOST_FRAMES)]
        self.frightened: list[pygame.Surface] = [
            self.resize(load_image(
                f"./assets/ghost/frightened_{frame}.png"), self.sprite_size)
            for frame in range(GHOST_FRAMES)]
        self.frightened_flash: list[pygame.Surface] = [
            self.resize(load_image(
                f"./assets/ghost/frightened_flash_{frame}.png"),
                self.sprite_size)
            for frame in range(GHOST_FRAMES)]
        self.eyes: dict[int, pygame.Surface] = {
            direction: self.resize(load_image(
                f"./assets/ghost/eyes_{word}.png"), self.sprite_size)
            for direction, word in GHOST_DIRECTIONS.items()}
        self.digits: list[pygame.Surface] = [
            load_image(f"./assets/hud/digit_{i}.png", DIGIT_SIZE)
            for i in range(10)
        ]
        self.lives_label: pygame.Surface = load_image(
            "./assets/hud/lives.png", LABEL_SIZE)
        self.level_label: pygame.Surface = load_image(
            "./assets/hud/level.png", LABEL_SIZE)
        self.timer_label: pygame.Surface = load_image(
            "./assets/hud/timer.png", LABEL_SIZE)
        self.score_label: pygame.Surface = load_image(
            "./assets/hud/score.png", LABEL_SIZE)
        self.cheat_panel: pygame.Surface = load_image(
            "./assets/hud/cheats.png", CHEAT_PANEL_SIZE)

    @staticmethod
    def resize(image: pygame.Surface, size: int) -> pygame.Surface:
        """Return a square copy of an image, resized pixel by pixel.

        Args:
            image: Image to resize.
            size: Width and height of the copy in pixels.
        """
        width, height = image.get_size()
        resized = pygame.Surface((size, size), pygame.SRCALPHA)
        for py in range(size):
            for px in range(size):
                src = ((2 * px + 1) * width // (2 * size),
                       (2 * py + 1) * height // (2 * size))
                resized.set_at((px, py), image.get_at(src))
        return resized

    @staticmethod
    def orient(image: pygame.Surface, direction: int) -> pygame.Surface:
        """Return a copy of a square image that looks right, turned.

        West is a mirror, not a 180 degrees rotation, to keep the eye on top.

        Args:
            image: Square image looking to the east.
            direction: One of NORTH, EAST, SOUTH, WEST.
        """
        size = image.get_width()
        last = size - 1
        turned = pygame.Surface((size, size), pygame.SRCALPHA)
        for py in range(size):
            for px in range(size):
                if direction == NORTH:
                    src = (last - py, px)
                elif direction == SOUTH:
                    src = (py, last - px)
                elif direction == WEST:
                    src = (last - px, py)
                else:
                    src = (px, py)
                turned.set_at((px, py), image.get_at(src))
        return turned

    def draw_pacgums(self, pacgums: PacgumField, x: int, y: int) -> None:
        """Blit every pacgum, centred in its cell.

        Args:
            pacgums: Pacgums of the level.
            x: Left of the maze on the screen, in pixels.
            y: Top of the maze on the screen, in pixels.
        """
        for pacgum in pacgums.remaining():
            sprite = (self.super_pacgum_sprite
                      if isinstance(pacgum, SuperPacgum)
                      else self.pacgum_sprite)
            offset = (self.cell - sprite.get_width()) // 2
            cx, cy = pacgum.pos
            self.screen.blit(sprite, (x + cx * self.cell + offset,
                                      y + cy * self.cell + offset))

    @staticmethod
    def draw_rect(surface: pygame.Surface, x: int, y: int,
                  w: int, h: int, color: Color) -> None:
        """Fill a rectangle pixel by pixel.

        Args:
            surface: Surface to draw on.
            x: Left position in pixels.
            y: Top position in pixels.
            w: Width in pixels.
            h: Height in pixels.
            color: RGB color.
        """
        for py in range(y, y + h):
            for px in range(x, x + w):
                surface.set_at((px, py), color)

    @staticmethod
    def rainbow(x: int, y: int) -> Color:
        """Pastel colour of the pixel (x, y), changing along the diagonal.

        Args:
            x: Column of the pixel.
            y: Row of the pixel.
        """
        rainbow_period = 3200
        color = x + y
        hsv = (color / rainbow_period) % 1
        r, g, b = colorsys.hsv_to_rgb(hsv, 0.5, 1.0)
        return (int(r * 255), int(g * 255), int(b * 255))

    def build_maze_surface(self, maze: Maze) -> pygame.Surface:
        """Draw the maze once on its own surface.

        The maze does not change during a level, so it is drawn once
        and then blitted every frame.

        Args:
            maze: The maze to draw.

        Returns:
            A surface containing the drawn maze.
        """
        c = self.cell
        surface = pygame.Surface((maze.width * c, maze.height * c))
        surface.fill(BACKGROUND)
        for cy in range(maze.height):
            for cx in range(maze.width):
                x, y = cx * c, cy * c
                if maze.is_blocked(cx, cy):
                    self.draw_rect(surface, x, y, c, c, BLOCKED)
                if maze.has_wall(cx, cy, NORTH):
                    self.draw_rect(surface, x, y, c, self.wall,
                                   self.rainbow(x, y))
                if maze.has_wall(cx, cy, WEST):
                    self.draw_rect(surface, x, y, self.wall,
                                   c, self.rainbow(x, y))
                if maze.has_wall(cx, cy, SOUTH):
                    self.draw_rect(surface, x, y + c - self.wall,
                                   c, self.wall, self.rainbow(x, y))
                if maze.has_wall(cx, cy, EAST):
                    self.draw_rect(surface, x + c - self.wall, y,
                                   self.wall, c, self.rainbow(x, y))
        self.draw_wall_corners(surface, maze)
        self.draw_wall_inner(surface, maze)
        return surface

    @staticmethod
    def _h_wall(maze: Maze, cx: int, gy: int) -> bool:
        """Return True if a wall lies on grid line y=gy above cell cx.

        Args:
            maze: The maze.
            cx: Column of the cell.
            gy: Horizontal grid line, from 0 to maze.height.
        """
        if not 0 <= cx < maze.width:
            return False
        return ((gy < maze.height and maze.has_wall(cx, gy, NORTH))
                or (gy > 0 and maze.has_wall(cx, gy - 1, SOUTH)))

    @staticmethod
    def _v_wall(maze: Maze, gx: int, cy: int) -> bool:
        """Return True if a wall lies on grid line x=gx left of cell cy.

        Args:
            maze: The maze.
            gx: Vertical grid line, from 0 to maze.width.
            cy: Row of the cell.
        """
        if not 0 <= cy < maze.height:
            return False
        return ((gx < maze.width and maze.has_wall(gx, cy, WEST))
                or (gx > 0 and maze.has_wall(gx - 1, cy, EAST)))

    def _walls_at(self, maze: Maze, gx: int, gy: int) -> int:
        """Count the walls that touch the grid point (gx, gy).

        A grid point is a corner shared by up to 4 cells.

        Args:
            maze: The maze.
            gx: Vertical grid line, from 0 to maze.width.
            gy: Horizontal grid line, from 0 to maze.height.
        """
        return (self._h_wall(maze, gx, gy) + self._h_wall(maze, gx - 1, gy)
                + self._v_wall(maze, gx, gy) + self._v_wall(maze, gx, gy - 1))

    def draw_wall_corners(self, surface: pygame.Surface, maze: Maze) -> None:
        """Fill the blue square where 2 walls or more meet.

        Each cell only draws the half of a wall that is inside it. In an
        L-shaped corner, the cell on the outer side of the L has no wall,
        so its little corner square stays empty: this method fills it.

        Args:
            surface: Surface where the blue walls are already drawn.
            maze: The maze.
        """
        c, w = self.cell, self.wall
        for gy in range(maze.height + 1):
            for gx in range(maze.width + 1):
                if self._walls_at(maze, gx, gy) >= 2:
                    self.draw_rect(surface, gx * c - w, gy * c - w,
                                   2 * w, 2 * w, self.rainbow(gx * c, gy * c))

    def draw_wall_inner(self, surface: pygame.Surface, maze: Maze) -> None:
        """Draw a black line in the middle of the blue walls.

        Redraws every wall on top of the blue one, thinner and
        shortened by k pixels at each end. Then fills the grid points
        where 2 walls or more meet, so the black line stays continuous
        in corners and straight lines, but stays closed by blue at the
        end of a wall.

        Args:
            surface: Surface where the blue walls are already drawn.
            maze: The maze.
        """
        if self.wall < 2:
            return
        c = self.cell
        k = self.wall // 2
        for cy in range(maze.height):
            for cx in range(maze.width):
                x, y = cx * c, cy * c
                if maze.has_wall(cx, cy, NORTH):
                    self.draw_rect(surface, x + k, y, c - 2 * k, k,
                                   WALL_INNER)
                if maze.has_wall(cx, cy, SOUTH):
                    self.draw_rect(surface, x + k, y + c - k, c - 2 * k, k,
                                   WALL_INNER)
                if maze.has_wall(cx, cy, WEST):
                    self.draw_rect(surface, x, y + k, k, c - 2 * k,
                                   WALL_INNER)
                if maze.has_wall(cx, cy, EAST):
                    self.draw_rect(surface, x + c - k, y + k, k, c - 2 * k,
                                   WALL_INNER)
        for gy in range(maze.height + 1):
            for gx in range(maze.width + 1):
                if self._walls_at(maze, gx, gy) >= 2:
                    self.draw_rect(surface, gx * c - k, gy * c - k,
                                   2 * k, 2 * k, WALL_INNER)

    def hud_width(self, label: pygame.Surface, value: int) -> int:
        """Width in pixels of a label followed by a number.

        Args:
            label: Image of the label (e.g. "LIVES:").
            value: Number written after the label.
        """
        width = label.get_width() + HUD_GAP
        for char in str(value):
            width += self.digits[int(char)].get_width()
        return width

    def draw_hud(self, label: pygame.Surface, value: int,
                 x: int, y: int) -> None:
        """Draw a label followed by a number, top-left corner at (x, y).

        Args:
            label: Image of the label (e.g. "LIVES:").
            value: Number written after the label.
            x: Left of the label, in pixels.
            y: Top of the label, in pixels.
        """
        self.screen.blit(label, (x, y))
        x += label.get_width() + HUD_GAP
        for char in str(value):
            digit = self.digits[int(char)]
            self.screen.blit(digit, (x, y))
            x += digit.get_width()

    def draw_hud_row(self, items: list[tuple[pygame.Surface, int]],
                     maze_width: int, y: int) -> None:
        """Draw the HUD elements on one line, with equal spaces between.

        The line is as wide as the maze, or wider when the maze is too
        narrow to hold every element. It is centred in the window.

        Args:
            items: (label, value) of each element, from left to right.
            maze_width: Width of the maze in pixels.
            y: Top of the line, in pixels.
        """
        widths = [self.hud_width(label, value) for label, value in items]
        gaps = len(items) - 1
        screen_width = self.screen.get_width()
        row_width = min(screen_width,
                        max(maze_width, sum(widths) + gaps * HUD_SPACING))
        space = (row_width - sum(widths)) // gaps
        x = (screen_width - row_width) // 2
        for (label, value), width in zip(items, widths):
            self.draw_hud(label, value, x, y)
            x += width + space

    def draw_cheats(self, maze_x: int, maze_y: int) -> None:
        """Draw the cheat keys panel on the left of the maze.

        Args:
            maze_x: Left of the maze on the screen, in pixels.
            maze_y: Top of the maze on the screen, in pixels.
        """
        panel_x = maze_x - CHEAT_PANEL_GAP - self.cheat_panel.get_width()
        self.screen.blit(self.cheat_panel, (panel_x, maze_y))

    def draw(self, maze_surface: pygame.Surface, pacgums: PacgumField,
             ghosts: GhostTeam, lives: int, level: int, time_left: float,
             score: int, cheats: bool, *players: Player) -> None:
        """Draw one frame.

        Args:
            maze_surface: Surface returned by build_maze_surface.
            pacgums: Pacgums of the level.
            ghosts: The ghost team to draw.
            lives: Lives left, shown in the HUD.
            level: Current level, starting at 1, shown in the HUD.
            time_left: Seconds left in the level, shown in the HUD.
            score: Current score, shown in the HUD.
            cheats: Whether cheat mode is on (shows the cheat keys panel).
            players: The players to draw, the last one on top.
        """
        self.screen.fill(BACKGROUND)
        x = (self.screen.get_width() - maze_surface.get_width()) // 2
        y = HUD_HEIGHT + (self.screen.get_height() - HUD_HEIGHT
                          - maze_surface.get_height()) // 2
        self.screen.blit(maze_surface, (x, y))
        self.draw_pacgums(pacgums, x, y)
        offset = (self.cell - self.sprite_size) // 2
        for player in players:
            cell_x, cell_y = player.player_pos()
            direction, index = player.frame()
            image = self.pac_man[direction][index]
            self.screen.blit(image, (x + cell_x * self.cell + offset,
                                     y + cell_y * self.cell + offset))
        for ghost in ghosts.ghosts:
            ghost_x, ghost_y = ghost.ghost_pos()
            direction, index = ghost.frame()

            if ghost.mode == GhostMode.FRIGHTENED:
                image = self.frightened[index]
                self.screen.blit(image, (x + ghost_x * self.cell + offset,
                                         y + ghost_y * self.cell + offset))
            elif ghost.mode == GhostMode.EATEN:
                image = self.eyes[direction]
                self.screen.blit(image, (x + ghost_x * self.cell + offset,
                                         y + ghost_y * self.cell + offset))
            else:
                image = self.ghost[ghost.name.lower()][direction][index]
                self.screen.blit(image, (x + ghost_x * self.cell + offset,
                                         y + ghost_y * self.cell + offset))
        hud_y = y - HUD_HEIGHT + (HUD_HEIGHT
                                  - self.lives_label.get_height()) // 2
        self.draw_hud_row([
            (self.lives_label, lives),
            (self.level_label, level),
            (self.score_label, score),
            (self.timer_label, max(0, math.ceil(time_left))),
        ], maze_surface.get_width(), hud_y)
        if cheats:
            self.draw_cheats(x, y)
