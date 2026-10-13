"""
Shared test utilities for game module tests.
"""

import json
from typing import Any, Dict


def create_minimal_settings(tmp_path: Any) -> str:
    """Creates a minimal settings.json with all required keys."""
    settings: Dict[str, Any] = {
        "version": 1,
        "delete_ai_logs_on_start": False,
        "music_on_start": False,
        "loop_detection_enabled": True,
        "loop_detector_big_swing": True,
        "loop_detector_movement_pattern": True,
        "loop_detector_small_oscillations": True,
        "loop_detector_corner_oscillator": True,
        "loop_detector_vertical_trajectories": True,
        "loop_detector_ceiling_bounces": True,
        "loop_detector_y_position_loop": True,
        "loop_detector_vertical_bounce_loop": True,
        "loop_detector_no_brick_hit_timeout": True,
        "loop_detector_paddle_oscillation": True,
        "loop_detector_bounce_without_brick": True,
        "emergency_loop_exit_enabled": True,
        "ai_console_log_enabled": True,
    }
    settings_file = tmp_path / "settings.json"
    with open(settings_file, "w", encoding="utf-8") as f:
        json.dump(settings, f)
    return str(settings_file)
