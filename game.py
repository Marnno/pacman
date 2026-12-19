"""Main game class: window, game loop and events."""

import time

import pygame

from maze import Maze
from renderer import HUD_HEIGHT, Renderer
from enum import Enum, auto
from menu import Menu
from entities.player import Player
from maze import EAST, NORTH, SOUTH, WEST
from entities.ghost_team import GhostTeam
from config import load_config
from entities.ghost_team import EventKind
from pacgum import PacgumField
from entities.ghost_team import GhostEvent
FPS = 60
SCREEN_RATIO = 0.95
MAX_CELL = 100
MIN_CELL = 4


class GameState(Enum):
    MAIN_MENU = auto()
    INSTRUCTIONS = auto()
    HIGH_SCORES = auto()
    PLAYING = auto()
    PAUSE = auto()
    WIN = auto()
    LOSE = auto()


class Game:
    """Own the window and run the game loop."""

    def __init__(self, width: int = 15, height: int = 15,
                 seed: int = 4) -> None:
        """Generate the first level and open the window.

        Args:
            width: Maze width in cells.
            height: Maze height in cells.
            seed: Seed of the first level.

        Raises:
            MazeError: If the maze cannot be generated.
            pygame.error: If the window cannot be opened.
        """
        self.maze: Maze = Maze(width, height, seed)
        pygame.init()
        cell = self.fit_cell(width, height)
        info = pygame.display.Info()
        self.screen: pygame.Surface = pygame.display.set_mode(
            (int(info.current_w * SCREEN_RATIO),
             int(info.current_h * SCREEN_RATIO)))
        pygame.display.set_caption("Pac-Man")
        self.renderer: Renderer = Renderer(self.screen, cell)
        self.maze_surface: pygame.Surface = (
            self.renderer.build_maze_surface(self.maze))
        self.running: bool = False
        self.state = GameState.MAIN_MENU
        self.menu = Menu(self.screen)
        self.config = load_config("config/config.json")
        self.new_game()

    def new_game(self) -> None:
        """Put everything that belongs to a game back to its start state.

        New objects are created instead of resetting the old ones:
        their __init__ already knows the start state.
        """
        self.player = Player(self.maze)
        self.ghosts = GhostTeam(self.maze, self.config, 0)
        self.pacgums = PacgumField(self.maze, self.config)
        self.score = 0
        self.lives = self.config.lives
        self.time_left: float = self.config.level_max_time
        self.menu.timer = 0.0
        self.menu.hovered = None

    @staticmethod
    def fit_cell(width: int, height: int) -> int:
        """Return the biggest cell size so the maze fits on the screen.

        Must be called after pygame.init() and before set_mode(),
        otherwise pygame returns the window size instead of the screen.

        Args:
            width: Maze width in cells.
            height: Maze height in cells.

        Returns:
            The cell size in pixels, between MIN_CELL and MAX_CELL.
        """
        info = pygame.display.Info()
        screen_w = int(info.current_w * SCREEN_RATIO)
        screen_h = int(info.current_h * SCREEN_RATIO) - HUD_HEIGHT
        if screen_w <= 0 or screen_h <= 0:
            return MAX_CELL
        cell = min(screen_w // width, screen_h // height)
        return max(MIN_CELL, min(MAX_CELL, cell))

    def handle_events(self) -> None:
        """Read keyboard and window events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif (event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and self.state not in (GameState.INSTRUCTIONS,
                                           GameState.HIGH_SCORES,
                                           GameState.PLAYING,
                                           GameState.PAUSE,
                                           GameState.LOSE,
                                           GameState.WIN)):
                self.running = False
            elif (event.type == pygame.KEYDOWN
                    and event.key == pygame.K_SPACE
                    and self.state == GameState.MAIN_MENU):
                self.state = GameState.PLAYING
                print(self.state)
            elif (self.state == GameState.MAIN_MENU):
                event = self.menu.event(event, self.menu.images,
                                        self.menu.positions,
                                        self.menu.buttons)
                if event == "Start Game":
                    self.state = GameState.PLAYING
                elif event == "Instructions":
                    self.state = GameState.INSTRUCTIONS
                elif event == "Highscores":
                    self.state = GameState.HIGH_SCORES
                elif event == "Exit":
                    self.running = False
            elif (self.state == GameState.PLAYING
                  and event.type == pygame.KEYDOWN):
                if event.key == pygame.K_w:
                    self.player.player_input(NORTH)
                if event.key == pygame.K_d:
                    self.player.player_input(EAST)
                if event.key == pygame.K_s:
                    self.player.player_input(SOUTH)
                if event.key == pygame.K_a:
                    self.player.player_input(WEST)
                if event.key == pygame.K_ESCAPE:
                    self.state = GameState.PAUSE
            elif (self.state in (GameState.INSTRUCTIONS,
                                 GameState.HIGH_SCORES)
                  and event.type == pygame.KEYDOWN):
                if event.key == pygame.K_ESCAPE:
                    self.state = GameState.MAIN_MENU
            elif self.state == GameState.PAUSE:
                pause_event = self.menu.event(event, self.menu.pause_images,
                                              self.menu.pause_positions,
                                              self.menu.pause_buttons)
                if pause_event == "Resume":
                    self.state = GameState.PLAYING
                    self.menu.hovered = None
                elif pause_event == "Main Menu":
                    self.state = GameState.MAIN_MENU
                    self.new_game()
                elif (event.type == pygame.KEYDOWN
                      and event.key == pygame.K_ESCAPE):
                    self.state = GameState.PLAYING
                    self.menu.hovered = None
            elif self.state in (GameState.LOSE, GameState.WIN):
                if (event.type == pygame.KEYDOWN
                        and event.key == pygame.K_ESCAPE):
                    self.state = GameState.MAIN_MENU
                    self.new_game()

    def handle_cheat_key(self, key: int) -> None:
        """Cheat keys (only when cheat_mode is true in the config).

        F: frighten the ghosts
        G: freeze / unfreeze the ghosts

        Args:
            key: pygame key code
        """
        if key == pygame.K_f:
            self.ghosts.frighten()
        elif key == pygame.K_g:
            self.ghosts.frozen = not self.ghosts.frozen

    def update(self, dt: float) -> None:
        """Update the game logic (player, ghosts, timer...).

        Args:
            dt: Time elapsed since the last frame, in seconds.
        """
        if self.state == GameState.PLAYING:
            self.player.update(dt)
            self.eat_pacgum()
            self.ghosts.update(dt, self.player.cell,
                               self.player.current())
            self.handle_ghosts()
            self.time_left -= dt
            if self.time_left <= 0:
                self.state = GameState.LOSE
                self.menu.timer = 0.0
        elif self.state in (GameState.LOSE, GameState.WIN):
            self.menu.update(dt)

    def eat_pacgum(self) -> None:
        """Eat the pacgum under Pacman, apply its effect, detect a win."""
        result = self.pacgums.eat_at(self.player.cell)
        self.score += result.points
        if result.power_duration > 0:
            self.ghosts.frighten()
        self.ghosts.update_pacgums(self.pacgums.left, self.pacgums.total)
        if self.pacgums.cleared:
            self.state = GameState.WIN
            self.menu.timer = 0.0

    def draw(self) -> None:
        """Draw the current frame and show it."""
        if self.state == GameState.PLAYING:
            self.renderer.draw(self.maze_surface, self.pacgums, self.ghosts,
                               self.lives, self.time_left, self.score,
                               self.player)
        if self.state == GameState.MAIN_MENU:
            self.menu.draw()
        if self.state == GameState.INSTRUCTIONS:
            self.menu.draw_instructions()
        if self.state == GameState.PAUSE:
            self.menu.draw_pause()
        if self.state == GameState.LOSE:
            self.menu.draw_lose()
        if self.state == GameState.WIN:
            self.menu.draw_win()
        pygame.display.flip()

    def handle_ghosts(self) -> None:
        for event in self.ghosts.collisions(self.player.player_pos()):
            if event.kind == EventKind.PACMAN_CAUGHT:
                self.ghosts.reset()
                self.player.respawn()
                self.lives -= 1
                if self.lives <= 0:
                    self.state = GameState.LOSE
                    self.menu.timer = 0.0
            elif event.kind == EventKind.GHOST_EATEN:
                self.score += GhostEvent.points
                print(self.score)

    def run(self) -> None:
        """Run the game loop until the window is closed."""
        self.running = True
        last = time.monotonic()
        try:
            while self.running:
                now = time.monotonic()
                dt = now - last
                last = now
                self.handle_events()
                self.update(dt)
                self.draw()

                elapsed = time.monotonic() - now
                time.sleep(max(0.0, 1 / FPS - elapsed))
        finally:
            pygame.quit()
