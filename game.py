"""Main game class: window, game loop and events."""

import time

import pygame

from maze import Maze
from renderer import CHEAT_PANEL_SPACE, HUD_HEIGHT, Renderer
from enum import Enum, auto
from menu import Menu
from entities.player import Player
from maze import EAST, NORTH, SOUTH, WEST
from entities.ghost_team import GhostTeam
from config import GameConfig
from entities.ghost_team import EventKind
from pacgum import PacgumField
from highscore.highscores import MAX_NAME_LENGTH, NAME_CHARS, Highscores
FPS = 60
SCREEN_RATIO = 0.95
MAX_CELL = 100
MIN_CELL = 4
SPEED_BOOST = 1.5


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

    def __init__(self, config: GameConfig) -> None:
        """Generate the first level and open the window.

        Args:
            config: Validated configuration of the game.

        Raises:
            MazeError: If the maze cannot be generated.
            pygame.error: If the window cannot be opened.
        """
        pygame.init()
        info = pygame.display.Info()
        self.screen: pygame.Surface = pygame.display.set_mode(
            (int(info.current_w * SCREEN_RATIO),
             int(info.current_h * SCREEN_RATIO)))
        pygame.display.set_caption("Pac-Man")
        self.running: bool = False
        self.state = GameState.MAIN_MENU
        self.menu = Menu(self.screen)
        self.config: GameConfig = config
        self.scoreboard = Highscores(self.config.highscore_filename)
        self.cheats_on: bool = False
        self.new_game()

    def load_level(self, index: int) -> None:
        """Build everything that belongs to one level.

        The first level uses the seed of the config, the next ones are
        random (seed 0 means random for Maze).

        Args:
            index: Index of the level in config.levels, 0 for the first.

        Raises:
            MazeError: If the maze cannot be generated.
        """
        level = self.config.levels[index]
        seed = self.config.seed if index == 0 else 0
        self.maze: Maze = Maze(level.width, level.height, seed)
        side = CHEAT_PANEL_SPACE if self.config.cheat_mode else 0
        cell = self.fit_cell(level.width, level.height, side)
        self.renderer: Renderer = Renderer(self.screen, cell)
        self.maze_surface: pygame.Surface = (
            self.renderer.build_maze_surface(self.maze))
        self.player = Player(self.maze)
        self.player.boost = SPEED_BOOST if self.speed_boost else 1.0
        self.ghosts = GhostTeam(self.maze, self.config, index)
        self.pacgums = PacgumField(self.maze, self.config)
        self.time_left: float = self.config.level_max_time

    def new_game(self) -> None:
        """Put everything that belongs to a game back to its start state.

        New objects are created instead of resetting the old ones:
        their __init__ already knows the start state.
        """
        self.level = 0
        self.score = 0
        self.lives = self.config.lives
        self.invincible: bool = False
        self.speed_boost: bool = False
        self.menu.timer = 0.0
        self.menu.hovered = None
        self.load_level(0)
        self.player_name = ""

    @staticmethod
    def fit_cell(width: int, height: int, side: int = 0) -> int:
        """Return the biggest cell size so the maze fits on the screen.

        Must be called after pygame.init() and before set_mode(),
        otherwise pygame returns the window size instead of the screen.

        Args:
            width: Maze width in cells.
            height: Maze height in cells.
            side: Pixels to keep free on each side of the maze.

        Returns:
            The cell size in pixels, between MIN_CELL and MAX_CELL.
        """
        info = pygame.display.Info()
        screen_w = int(info.current_w * SCREEN_RATIO) - 2 * side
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

            elif (self.state == GameState.MAIN_MENU):
                clicked = self.menu.event(event, self.menu.images,
                                          self.menu.positions,
                                          self.menu.buttons)
                if clicked == "Start Game":
                    self.state = GameState.PLAYING
                elif clicked == "Instructions":
                    self.state = GameState.INSTRUCTIONS
                elif clicked == "Highscores":
                    self.state = GameState.HIGH_SCORES
                elif clicked == "Exit":
                    self.running = False
            elif (self.state == GameState.PLAYING
                  and event.type == pygame.KEYDOWN):
                if event.key in (pygame.K_w, pygame.K_UP):
                    self.player.player_input(NORTH)
                if event.key in (pygame.K_d, pygame.K_RIGHT):
                    self.player.player_input(EAST)
                if event.key in (pygame.K_s, pygame.K_DOWN):
                    self.player.player_input(SOUTH)
                if event.key in (pygame.K_a, pygame.K_LEFT):
                    self.player.player_input(WEST)
                if event.key == pygame.K_ESCAPE:
                    self.state = GameState.PAUSE
                if event.key == pygame.K_c and self.config.cheat_mode:
                    self.toggle_cheats()
                elif self.cheats_on:
                    self.handle_cheat_key(event.key)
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
                if (event.type == pygame.KEYDOWN):
                    if event.key == pygame.K_ESCAPE:
                        self.state = GameState.MAIN_MENU
                        self.new_game()
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.submit_name()
                    elif event.key == pygame.K_BACKSPACE:
                        self.player_name = self.player_name[:-1]
                    elif (event.unicode in NAME_CHARS
                          and len(self.player_name) < MAX_NAME_LENGTH):
                        self.player_name += event.unicode.upper()

    def submit_name(self) -> None:
        """ENTER on an end screen: save the score, back to the menu.

        Does nothing while the name is empty (or only spaces), so that
        ENTER pressed by mistake does not skip the name entry.
        """
        if not self.player_name.strip():
            return
        self.scoreboard.add(self.player_name.strip(), self.score)
        self.scoreboard.save()
        self.state = GameState.MAIN_MENU
        self.new_game()

    def toggle_cheats(self) -> None:
        """C key: turn cheat mode on or off.

        Turning it off also cancels the cheats that last in time.
        """
        self.cheats_on = not self.cheats_on
        if not self.cheats_on:
            self.invincible = False
            self.speed_boost = False
            self.player.boost = 1.0

    def handle_cheat_key(self, key: int) -> None:
        """Cheat keys (only when cheat mode is on).

        I: invincibility on / off
        N: skip the level
        F: frighten the ghosts
        G: freeze / unfreeze the ghosts
        L: one more life
        B: speed boost on / off

        Args:
            key: pygame key code
        """
        if key == pygame.K_i:
            self.invincible = not self.invincible
        elif key == pygame.K_n:
            self.next_level()
        elif key == pygame.K_b:
            self.speed_boost = not self.speed_boost
            self.player.boost = SPEED_BOOST if self.speed_boost else 1.0
        elif key == pygame.K_f:
            self.ghosts.frighten()
        elif key == pygame.K_g:
            self.ghosts.frozen = not self.ghosts.frozen
        elif key == pygame.K_l:
            self.lives += 1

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
            self.next_level()

    def next_level(self) -> None:
        """Go to the next level, or win the game after the last one.

        Score and lives are kept: only the level is rebuilt.
        """
        if self.level == len(self.config.levels) - 1:
            self.state = GameState.WIN
            self.menu.timer = 0.0
        else:
            self.level += 1
            self.load_level(self.level)

    def draw(self) -> None:
        """Draw the current frame and show it."""
        if self.state == GameState.PLAYING:
            self.renderer.draw(self.maze_surface, self.pacgums, self.ghosts,
                               self.lives, self.level + 1, self.time_left,
                               self.score, self.cheats_on, self.player)
        if self.state == GameState.MAIN_MENU:
            self.menu.draw()
        if self.state == GameState.INSTRUCTIONS:
            self.menu.draw_instructions()
        if self.state == GameState.HIGH_SCORES:
            self.menu.draw_highscores(self.scoreboard.entries)
        if self.state == GameState.PAUSE:
            self.menu.draw_pause()
        if self.state == GameState.LOSE:
            self.menu.draw_lose(self.score, self.player_name)
        if self.state == GameState.WIN:
            self.menu.draw_win(self.score, self.player_name)
        pygame.display.flip()

    def handle_ghosts(self) -> None:
        """Apply the contacts with the ghosts: life lost or ghost eaten."""
        for event in self.ghosts.collisions(self.player.player_pos()):
            if event.kind == EventKind.PACMAN_CAUGHT:
                if self.invincible:
                    continue
                self.ghosts.reset()
                self.player.respawn()
                self.lives -= 1
                if self.lives <= 0:
                    self.state = GameState.LOSE
                    self.menu.timer = 0.0
            elif event.kind == EventKind.GHOST_EATEN:
                self.score += event.points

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
