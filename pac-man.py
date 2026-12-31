"""Entry point: python3 pac-man.py config.json."""

import sys

import pygame

from config import ConfigError, load_config
from game import Game
from maze import MazeError


def main() -> int:
    """Start the game and handle fatal errors without traceback.

    Returns:
        The exit status of the program.
    """
    if len(sys.argv) != 2:
        print("Usage: python3 pac-man.py config.json", file=sys.stderr)
        return 1
    try:
        Game(load_config(sys.argv[1])).run()
    except ConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except MazeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except pygame.error as e:
        print(f"Error: pygame: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
