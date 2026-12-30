"""Image loading that never crashes the game.

If an asset is missing, unreadable (no permission) or corrupted, a
placeholder of the expected size is returned instead and a warning is
printed, so the game keeps running and the menus keep their layout.
"""

import os
import sys

import pygame

Size = tuple[int, int]

MISSING_COLOR = (255, 0, 255)
MISSING_TEXT = (0, 0, 0)
DEFAULT_SIZE: Size = (32, 32)


def placeholder(path: str, size: Size) -> pygame.Surface:
    """Magenta image with the file name written on it.

    Args:
        path: Path of the image that could not be loaded.
        size: Width and height of the placeholder in pixels.
    """
    image = pygame.Surface(size, pygame.SRCALPHA)
    image.fill(MISSING_COLOR)
    try:
        font = pygame.font.Font(None, 24)
        label = font.render(os.path.basename(path), False, MISSING_TEXT)
        image.blit(label, ((size[0] - label.get_width()) // 2,
                           (size[1] - label.get_height()) // 2))
    except pygame.error:
        pass
    return image


def load_image(path: str, size: Size = DEFAULT_SIZE) -> pygame.Surface:
    """Load an image, or return a placeholder if it cannot be loaded.

    Args:
        path: Path of the image file.
        size: Size of the placeholder, should be the real image size so
            that positions computed from it stay correct.

    Returns:
        The loaded image, or a magenta placeholder of 'size'.
    """
    try:
        return pygame.image.load(path)
    except (OSError, pygame.error) as e:
        print(f"Warning: cannot load '{path}': {e}", file=sys.stderr)
        return placeholder(path, size)
