"""Configuration package: ``load_config`` is the only entry point needed.
"""

from pathlib import Path
from config.errors import ConfigError
from config.models import GameConfig, LevelConfig
from config.json_handler import read_config_file
from config.validator import build_config

__all__ = ["ConfigError", "GameConfig", "LevelConfig", "load_config"]


CONFIG_PATH = Path(__file__).parent / "config.json"


def load_config(path: str | Path = CONFIG_PATH) -> GameConfig:
    """Read, clean and validate a configuration file.

    Args:
        path: Path to the JSON (with comments) configuration file.

    Returns:
        A validated GameConfig.

    Raises:
        ConfigError: Only if the file itself is unusable.
    """
    return build_config(read_config_file(path))
