from game.settings import SettingsManager

from .conftest import create_minimal_settings


def test_env_override_music(monkeypatch, tmp_path):
    settings_file = create_minimal_settings(tmp_path)
    manager = SettingsManager(settings_file=settings_file, lazy_load=False)
    assert manager.get_music_on_start() is False

    monkeypatch.setenv("GAME_MUSIC_ON_START", "1")
    m2 = SettingsManager(settings_file=settings_file, lazy_load=True)
    assert m2.settings["music_on_start"] is True


def test_cli_args_override_env(monkeypatch, tmp_path):
    settings_file = create_minimal_settings(tmp_path)

    monkeypatch.setenv("GAME_MUSIC_ON_START", "0")
    cli = {"music_on_start": True}
    m_cli = SettingsManager(
        settings_file=settings_file, lazy_load=True, cli_args=cli
    )
    assert m_cli.settings["music_on_start"] is True
