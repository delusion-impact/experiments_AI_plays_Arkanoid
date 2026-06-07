import os

from game.settings import SettingsManager

from .conftest import create_minimal_settings


def test_env_override_ball_speed(monkeypatch, tmp_path):
    settings_file = create_minimal_settings(tmp_path)
    manager = SettingsManager(settings_file=settings_file, lazy_load=False)
    assert manager.get_ball_speed() == manager._settings.get("ball_speed")

    monkeypatch.setenv("GAME_BALL_SPEED", "9")
    m2 = SettingsManager(settings_file=settings_file, lazy_load=True)
    assert m2.settings["ball_speed"] == 9


def test_cli_args_override_env(monkeypatch, tmp_path):
    settings_file = create_minimal_settings(tmp_path)
    manager = SettingsManager(settings_file=settings_file, lazy_load=False)

    monkeypatch.setenv("GAME_BALL_SPEED", "8")
    cli = {"ball_speed": 11}
    m_cli = SettingsManager(
        settings_file=settings_file, lazy_load=True, cli_args=cli
    )
    assert m_cli.settings["ball_speed"] == 11
