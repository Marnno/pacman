"""Main menu of the game."""

import pygame

from image_loader import load_image
from renderer import BACKGROUND, DIGIT_SIZE
FONT_SIZE = 48
TEXT_COLOR = (255, 255, 0)
BUTTON_GAP = 30
TITLE_GAP = 50
FRAME_TIME = 0.12
BUTTON_SIZE = (600, 120)
FULL_SIZE = (1280, 720)
TITLE_SIZE = (650, 140)
PAUSE_TITLE_SIZE = (568, 140)
PAUSE_FRAME_SIZE = (760, 600)
# "FINAL SCORE" box of the end screens (x, y, w, h), inside the image
SCORE_BOX = (440, 330, 400, 76)
# "ENTER YOUR NAME" box of the end screens (x, y, w, h), inside the image
NAME_BOX = (340, 490, 600, 76)


class Menu:
    """Main menu: clickable image buttons drawn on the game window."""

    def __init__(self, window: pygame.Surface) -> None:
        """Load the buttons and centre them in the window.

        Args:
            window: The game window, opened by Game.
        """
        self.screen: pygame.Surface = window
        self.buttons: list[str] = [
            "Start Game",
            "Highscores",
            "Instructions",
            "Exit",
        ]
        self.selected: int = 0
        self.font: pygame.font.Font = pygame.font.Font(None, FONT_SIZE)
        self.images: list[pygame.Surface] = [
            load_image("./assets/menu/btn_start.png", BUTTON_SIZE),
            load_image("./assets/menu/btn_highscores.png", BUTTON_SIZE),
            load_image("./assets/menu/btn_instructions.png", BUTTON_SIZE),
            load_image("./assets/menu/btn_exit.png", BUTTON_SIZE),
        ]
        self.images_hoover: list[pygame.Surface] = [
            load_image("./assets/menu/btn_start_hover.png", BUTTON_SIZE),
            load_image("./assets/menu/btn_highscores_hover.png", BUTTON_SIZE),
            load_image("./assets/menu/btn_instructions_hover.png",
                       BUTTON_SIZE),
            load_image("./assets/menu/btn_exit_hover.png", BUTTON_SIZE),
        ]
        self.lose_images: list[pygame.Surface] = [
            load_image(f"./assets/end/lose_{i}.png", FULL_SIZE)
            for i in range(8)
        ]
        self.win_images: list[pygame.Surface] = [
            load_image(f"./assets/end/win_{i}.png", FULL_SIZE)
            for i in range(8)
        ]
        self.digits: list[pygame.Surface] = [
            load_image(f"./assets/hud/digit_{i}.png", DIGIT_SIZE)
            for i in range(10)
        ]
        self.instructions: pygame.Surface = load_image(
            "./assets/menu/controls.png", FULL_SIZE)
        self.instructions_pos: tuple[int, int] = (
            (self.screen.get_width() - self.instructions.get_width()) // 2,
            (self.screen.get_height() - self.instructions.get_height()) // 2)
        self.title: pygame.Surface = load_image(
            "./assets/menu/title.png", TITLE_SIZE)
        self.pause_buttons: list[str] = [
            "Resume",
            "Main Menu",
        ]
        self.pause_title: pygame.Surface = load_image(
            "./assets/pause/title.png", PAUSE_TITLE_SIZE)
        self.pause_frame: pygame.Surface = load_image(
            "./assets/pause/frame.png", PAUSE_FRAME_SIZE)
        self.pause_frame_pos: tuple[int, int] = (
            (self.screen.get_width() - self.pause_frame.get_width()) // 2,
            (self.screen.get_height() - self.pause_frame.get_height()) // 2)
        self.pause_images: list[pygame.Surface] = [
            load_image("./assets/pause/btn_resume.png", BUTTON_SIZE),
            load_image("./assets/pause/btn_main_menu.png", BUTTON_SIZE),
        ]
        self.pause_images_hover: list[pygame.Surface] = [
            load_image("./assets/pause/btn_resume_hover.png", BUTTON_SIZE),
            load_image("./assets/pause/btn_main_menu_hover.png", BUTTON_SIZE),
        ]
        self.hovered: int | None = None
        self.positions: list[tuple[int, int]] = []
        total_h = (self.title.get_height() + TITLE_GAP
                   + sum(img.get_height() for img in self.images)
                   + BUTTON_GAP * (len(self.images) - 1))
        y = (self.screen.get_height() - total_h) // 2
        title_x = (self.screen.get_width() - self.title.get_width()) // 2
        self.title_pos: tuple[int, int] = (title_x, y)
        y += self.title.get_height() + TITLE_GAP
        for img in self.images:
            x = (self.screen.get_width() - img.get_width()) // 2
            self.positions.append((x, y))
            y += img.get_height() + BUTTON_GAP

        self.pause_positions: list[tuple[int, int]] = []
        total_h = (self.pause_title.get_height() + TITLE_GAP
                   + sum(img.get_height() for img in self.pause_images)
                   + BUTTON_GAP * (len(self.pause_images) - 1))
        y = (self.screen.get_height() - total_h) // 2
        title_x = ((self.screen.get_width() - self.pause_title.get_width())
                   // 2)
        self.pause_title_pos: tuple[int, int] = (title_x, y)
        y += self.pause_title.get_height() + TITLE_GAP
        for img in self.pause_images:
            x = (self.screen.get_width() - img.get_width()) // 2
            self.pause_positions.append((x, y))
            y += img.get_height() + BUTTON_GAP

        self.timer = 0.0

    def button_at(self, mx: int, my: int,
                  images: list[pygame.Surface],
                  positions: list[tuple[int, int]]) -> int | None:
        """Return the index of the button under (mx, my), or None.

        Args:
            mx: Mouse x position in the window.
            my: Mouse y position in the window.
            images: Button images of the menu to test.
            positions: Top-left corner of each button, same order.
        """
        for i in range(len(images)):
            x, y = positions[i]
            w = images[i].get_width()
            h = images[i].get_height()
            if x <= mx < x + w and y <= my < y + h:
                return i
        return None

    def event(self, event: pygame.event.Event,
              images: list[pygame.Surface],
              positions: list[tuple[int, int]],
              names: list[str]) -> str | None:
        """Update the hovered button and return the clicked one.

        Works for any menu: pass the lists of the main menu
        (self.images, self.positions, self.buttons) or of the pause
        menu (self.pause_images, self.pause_positions, self.pause_buttons).

        Args:
            event: A pygame event forwarded by Game.
            images: Button images of the menu.
            positions: Top-left corner of each button, same order.
            names: Label returned for each button, same order.

        Returns:
            The label of the clicked button, or None.
        """
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.button_at(*event.pos, images, positions)
            return None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self.button_at(*event.pos, images, positions)
            if i is not None:
                return names[i]
        return None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self.button_at(*event.pos)
            if i is not None:
                return self.buttons[i]
        return None

    def update(self, dt):
        self.timer += dt

    def draw(self) -> None:
        """Draw the background and every button, hovered one highlighted."""
        self.screen.fill(BACKGROUND)
        self.screen.blit(self.title, self.title_pos)
        for i in range(len(self.images)):
            if i == self.hovered:
                self.screen.blit(self.images_hoover[i], self.positions[i])
            else:
                self.screen.blit(self.images[i], self.positions[i])

    def draw_instructions(self) -> None:
        self.screen.fill(BACKGROUND)
        self.screen.blit(self.instructions, self.instructions_pos)

    def draw_pause(self) -> None:
        self.screen.blit(self.pause_frame, self.pause_frame_pos)
        self.screen.blit(self.pause_title, self.pause_title_pos)
        for i in range(len(self.pause_buttons)):
            if i == self.hovered:
                self.screen.blit(
                    self.pause_images_hover[i], self.pause_positions[i])
            else:
                self.screen.blit(self.pause_images[i], self.pause_positions[i])

    def draw_score(self, score: int) -> None:
        """Write the score centred in the FINAL SCORE box of an end screen.

        Args:
            score: Final score of the game.
        """
        images = [self.digits[int(char)] for char in str(score)]
        width = sum(image.get_width() for image in images)
        box_x, box_y, box_w, box_h = SCORE_BOX
        x = self.instructions_pos[0] + box_x + (box_w - width) // 2
        y = (self.instructions_pos[1] + box_y
             + (box_h - images[0].get_height()) // 2)
        for image in images:
            self.screen.blit(image, (x, y))
            x += image.get_width()

    def draw_name(self, name: str) -> None:
        """Write the name centred in the ENTER YOUR NAME box of an end screen.

        Args:
            name: Name typed by the player so far.
        """
        text = self.font.render(name, True, TEXT_COLOR)
        box_x, box_y, box_w, box_h = NAME_BOX
        x = self.instructions_pos[0] + box_x + (box_w - text.get_width()) // 2
        y = (self.instructions_pos[1] + box_y
             + (box_h - text.get_height()) // 2)
        self.screen.blit(text, (x, y))

    def draw_lose(self, score: int, name: str) -> None:
        index = int(self.timer / FRAME_TIME) % len(self.lose_images)
        self.screen.fill(BACKGROUND)
        self.screen.blit(self.lose_images[index], self.instructions_pos)
        self.draw_score(score)
        self.draw_name(name)

    def draw_win(self, score: int, name: str) -> None:
        index = int(self.timer / FRAME_TIME) % len(self.win_images)
        self.screen.fill(BACKGROUND)
        self.screen.blit(self.win_images[index], self.instructions_pos)
        self.draw_score(score)
        self.draw_name(name)
