import os

from game.settings import SettingsManager


def test_env_override_ball_speed(monkeypatch, tmp_path):
    """Переменная окружения GAME_BALL_SPEED должна переопределять значение в settings."""
    # Устанавливаем временный settings file чтобы не трогать реальный
    settings_file = tmp_path / "settings.json"

    # Убедимся что файл создаётся из дефолтов
    manager = SettingsManager(settings_file=str(settings_file), lazy_load=False)
    assert manager.get_ball_speed() == manager._settings.get("ball_speed")

    # Теперь задаём env override и создаём новый менеджер
    monkeypatch.setenv("GAME_BALL_SPEED", "9")
    m2 = SettingsManager(settings_file=str(settings_file), lazy_load=True)

    assert m2.settings["ball_speed"] == 9


def test_cli_args_override_env(monkeypatch, tmp_path):
    """CLI аргументы имеют приоритет над переменными окружения."""
    settings_file = tmp_path / "settings.json"

    # Сначала сохраняем дефолтный файл
    manager = SettingsManager(settings_file=str(settings_file), lazy_load=False)

    # Устанавливаем env
    monkeypatch.setenv("GAME_BALL_SPEED", "8")

    # Передаём cli_args, они должны иметь приоритет
    cli = {"ball_speed": 11}
    m_cli = SettingsManager(settings_file=str(settings_file), lazy_load=True, cli_args=cli)

    assert m_cli.settings["ball_speed"] == 11

