"""
Utility functions and classes for AI performance logging.
"""

import json
from typing import Any

import pygame

from ..game_state import Point
from ..platform_utils import get_ai_directory as _get_ai_directory


def get_ai_directory() -> str:
    return _get_ai_directory()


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
