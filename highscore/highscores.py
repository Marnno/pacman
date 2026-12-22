"""Persistent top 10 highscores, stored in a json file."""

import json
import logging
import string
from pathlib import Path

MAX_ENTRIES = 10
MAX_NAME_LENGTH = 10
NAME_CHARS = frozenset(string.ascii_letters + string.digits + " ")

logger = logging.getLogger("highscores")


def is_valid_name(name: object) -> bool:
    """Return True if name is 1 to 10 letters, digits or spaces."""
    return (isinstance(name, str)
            and 0 < len(name) <= MAX_NAME_LENGTH
            and bool(name.strip())
            and set(name) <= NAME_CHARS)


class Highscores:
    """Keep the best scores, sorted from the highest to the lowest."""

    def __init__(self, path: str) -> None:
        """Load the scores stored at path.

        Args:
            path: JSON file of the highscores.
        """
        self.path: Path = Path(path)
        self.entries: list[tuple[str, int]] = []
        self.load()

    def load(self) -> None:
        """Read the file. A missing or borken file never crashes."""
        self.entries = []
        try:
            with self.path.open(encoding='utf-8') as file:
                data: object = json.load(file)
        except FileNotFoundError:
            return
        except (OSError, ValueError, RecursionError) as e:
            logger.warning("cannot read %s: %s", self.path, e)
            return
        if not isinstance(data, list):
            logger.warning("%s: expected a list, ignored", self.path)
            return
        for item in data:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            score = item.get("score")
            if (isinstance(name, str) and is_valid_name(name)
                    and type(score) is int and score >= 0):
                self.entries.append((name, score))
        self._trim()

    def add(self, name: str, score: int) -> None:
        """Insert a score and keep the top 10.

        Args:
            name : Player name, checked with is_valid_name.
            score: Non-negative score.
        """
        if not is_valid_name(name) or score < 0:
            return
        self.entries.append((name, score))
        self._trim()

    def save(self) -> None:
        """Write the file. An error is logged, never raised."""
        data = [{"name": n, "score": s} for n, s in self.entries]
        try:
            with self.path.open("w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except OSError as e:
            logger.warning("cannot write %s: %s", self.path, e)

    def _trim(self) -> None:
        """Sort by score and drop everything after the 10th entry."""
        self.entries.sort(key=lambda entry: entry[1], reverse=True)
        del self.entries[MAX_ENTRIES:]
