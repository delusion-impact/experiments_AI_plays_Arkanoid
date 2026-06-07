"""
Utility functions and classes for AI performance logging.
"""

import json
import os
import sys
from typing import Any

import pygame

from ..game_state import Point
from ..platform_utils import is_frozen


def get_ai_directory() -> str:
    if not is_frozen():
        current_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        ai_dir = os.path.join(current_dir, "ai")
        return ai_dir

    try:
        localappdata = os.environ.get("LOCALAPPDATA")
        if localappdata:
            game_dir = os.path.join(localappdata, "Games", "Arkanoid")
            ai_dir = os.path.join(game_dir, "ai")
            try:
                os.makedirs(ai_dir, exist_ok=True)
            except (OSError, PermissionError):
                pass
            return ai_dir
    except:
        pass

    exe_dir = os.path.dirname(sys.executable)
    ai_dir = os.path.join(exe_dir, "ai")
    try:
        os.makedirs(ai_dir, exist_ok=True)
    except (OSError, PermissionError):
        pass
    return ai_dir


class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj: Any) -> Any:
        if isinstance(obj, Point):
            return {"x": obj.x, "y": obj.y}
        elif isinstance(obj, pygame.Rect):
            return {
                "x": obj.x,
                "y": obj.y,
                "width": obj.width,
                "height": obj.height,
                "centerx": obj.centerx,
                "centery": obj.centery,
            }
        return super().default(obj)
