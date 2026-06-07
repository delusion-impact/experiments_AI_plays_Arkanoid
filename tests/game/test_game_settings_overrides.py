import json
import os

from game.settings import SettingsManager


def _create_minimal_settings(tmp_path):
    """Создаёт минимальный settings.json со всеми обязательными ключами."""
    settings = {
        "version": 1,
        "ball_speed": 5,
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
        "emergency_loop_exit_enabled": True,
    }
    settings_file = tmp_path / "settings.json"
    with open(settings_file, "w") as f:
        json.dump(settings, f)
    return str(settings_file)


def test_env_override_ball_speed(monkeypatch, tmp_path):
    settings_file = _create_minimal_settings(tmp_path)
    manager = SettingsManager(settings_file=settings_file, lazy_load=False)
    assert manager.get_ball_speed() == manager._settings.get("ball_speed")

    monkeypatch.setenv("GAME_BALL_SPEED", "9")
    m2 = SettingsManager(settings_file=settings_file, lazy_load=True)
    assert m2.settings["ball_speed"] == 9


def test_cli_args_override_env(monkeypatch, tmp_path):
    settings_file = _create_minimal_settings(tmp_path)
    manager = SettingsManager(settings_file=settings_file, lazy_load=False)

    monkeypatch.setenv("GAME_BALL_SPEED", "8")
    cli = {"ball_speed": 11}
    m_cli = SettingsManager(
        settings_file=settings_file, lazy_load=True, cli_args=cli
    )
    assert m_cli.settings["ball_speed"] == 11
