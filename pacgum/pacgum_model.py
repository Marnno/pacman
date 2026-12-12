"""Basic model of a pacgum"""

from typing import ClassVar
from dataclasses import dataclass
from ..config import load_config


# Default config file is "config.json".
# If another file is passed as an argument, it must exists beforehand
CONFIG = load_config()


@dataclass
class Pacgum:
    points: ClassVar[int] = CONFIG.points_per_pacgum
    
