"""Adaptive paddle movement constants extracted from paddle_movement_adaptive."""

from typing import Dict, Optional

# Constants extracted from paddle_movement_adaptive.py
DEFAULT_BALL_RADIUS: int = 8
PROTECTED_SOURCE_MAX_DIFF: int = 80
MIN_RESET_INTERVAL: int = 50
WALL_BOUNCE_THRESHOLD: float = 3.0
CRITICAL_DISTANCE_PX: int = 15
CRITICAL_PROXIMITY_PX: int = 50
EDGE_THRESHOLD_PX: int = 100
TIME_CRITICAL_STOP: float = 3.0
HYSTERESIS_MULT: float = 2.0
TARGET_QUANTUM: int = 4
TARGET_STABILITY_THRESHOLD: int = 5
FINAL_INTERCEPT_DISTANCE_PX: int = 140
