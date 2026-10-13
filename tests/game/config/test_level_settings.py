"""
Тесты для модуля game/config/level_settings.py
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

from game.config.level_settings import LevelSettingsManager
from game.config.level_settings_data import (
    LevelFileSystemInterface,
    LevelSettingsConstants,
    LevelSettingsValidator,
    get_level_file_path,
    get_levels_directory,
)


class TestLevelSettingsConstants:
    """Тесты для LevelSettingsConstants."""

    def test_default_values(self):
        assert LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY == 1
        assert LevelSettingsConstants.MIN_LEVEL_DIFFICULTY == 1
        assert LevelSettingsConstants.MAX_LEVEL_DIFFICULTY == 10
        assert LevelSettingsConstants.DEFAULT_BRICK_COUNT == 30
        assert LevelSettingsConstants.MIN_BRICK_COUNT == 10
        assert LevelSettingsConstants.MAX_BRICK_COUNT == 50

    def test_validate_difficulty_valid(self):
        assert LevelSettingsConstants.validate_difficulty(1) is True
        assert LevelSettingsConstants.validate_difficulty(5) is True
        assert LevelSettingsConstants.validate_difficulty(10) is True

    def test_validate_difficulty_invalid(self):
        assert LevelSettingsConstants.validate_difficulty(0) is False
        assert LevelSettingsConstants.validate_difficulty(11) is False
        assert LevelSettingsConstants.validate_difficulty(-1) is False

    def test_get_max_difficulty(self):
        assert LevelSettingsConstants.get_max_difficulty() == 10


class TestLevelSettingsValidator:
    """Тесты для LevelSettingsValidator."""

    def test_validate_difficulty_valid(self):
        assert LevelSettingsValidator.validate_difficulty(5) == 5

    def test_validate_difficulty_invalid_type(self):
        result = LevelSettingsValidator.validate_difficulty("abc")
        assert result == LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY

    def test_validate_difficulty_out_of_range(self):
        result = LevelSettingsValidator.validate_difficulty(20)
        assert result == LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY

    def test_validate_brick_count_valid(self):
        assert LevelSettingsValidator.validate_brick_count(30) == 30

    def test_validate_brick_count_invalid_type(self):
        result = LevelSettingsValidator.validate_brick_count("abc")
        assert result == LevelSettingsConstants.DEFAULT_BRICK_COUNT

    def test_validate_brick_count_out_of_range(self):
        result = LevelSettingsValidator.validate_brick_count(200)
        assert result == LevelSettingsConstants.DEFAULT_BRICK_COUNT

    def test_validate_level_settings_full(self):
        settings = {
            "version": 1,
            "difficulty": 7,
            "brick_count": 40,
            "min_distance_to_paddle": 300,
            "level_seed": 12345,
        }
        validated = LevelSettingsValidator.validate_level_settings(settings)
        assert validated["version"] == 1
        assert validated["difficulty"] == 7
        assert validated["brick_count"] == 40
        assert validated["min_distance_to_paddle"] == 300
        assert validated["level_seed"] == 12345

    def test_validate_level_settings_invalid_difficulty(self):
        settings = {"difficulty": 99, "brick_count": 200}
        validated = LevelSettingsValidator.validate_level_settings(settings)
        assert (
            validated["difficulty"]
            == LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY
        )
        assert (
            validated["brick_count"]
            == LevelSettingsConstants.DEFAULT_BRICK_COUNT
        )


class TestLevelSettingsManager:
    """Тесты для LevelSettingsManager."""

    def _make_manager(self, mock_fs=None):
        if mock_fs is None:
            mock_fs = MagicMock(spec=LevelFileSystemInterface)
            mock_fs.exists.return_value = False
        return LevelSettingsManager(fs=mock_fs)

    def test_default_settings(self):
        manager = self._make_manager()
        assert (
            manager.get_difficulty()
            == LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY
        )
        assert (
            manager.get_brick_count()
            == LevelSettingsConstants.DEFAULT_BRICK_COUNT
        )
        assert (
            manager.get_min_distance_to_paddle()
            == LevelSettingsConstants.DEFAULT_MIN_DISTANCE_TO_PADDLE
        )
        assert (
            manager.get_level_seed()
            == LevelSettingsConstants.DEFAULT_LEVEL_SEED
        )

    def test_set_and_get_difficulty(self):
        manager = self._make_manager()
        manager._settings["difficulty"] = 8
        manager._dirty = True
        assert manager.get_difficulty() == 8

    def test_set_and_get_brick_count(self):
        manager = self._make_manager()
        manager._settings["brick_count"] = 45
        manager._dirty = True
        assert manager.get_brick_count() == 45

    def test_set_and_get_min_distance_to_paddle(self):
        manager = self._make_manager()
        manager._settings["min_distance_to_paddle"] = 350
        manager._dirty = True
        assert manager.get_min_distance_to_paddle() == 350

    def test_set_and_get_level_seed(self):
        manager = self._make_manager()
        manager._settings["level_seed"] = 99999
        manager._dirty = True
        assert manager.get_level_seed() == 99999

    def test_load_settings_from_json(self):
        mock_fs = MagicMock(spec=LevelFileSystemInterface)
        mock_fs.exists.return_value = True
        mock_fs.get_size.return_value = 500
        mock_fs.read_json.return_value = {
            "version": 1,
            "difficulty": 5,
            "brick_count": 35,
            "min_distance_to_paddle": 310,
            "level_seed": 42,
        }
        manager = self._make_manager(mock_fs)
        manager.load_settings()
        assert manager.get_difficulty() == 5
        assert manager.get_brick_count() == 35
        assert manager.get_min_distance_to_paddle() == 310
        assert manager.get_level_seed() == 42

    def test_load_settings_file_not_found(self):
        mock_fs = MagicMock(spec=LevelFileSystemInterface)
        mock_fs.exists.return_value = False
        manager = self._make_manager(mock_fs)
        manager.load_settings()
        assert (
            manager.get_difficulty()
            == LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY
        )

    def test_load_settings_file_too_large(self):
        mock_fs = MagicMock(spec=LevelFileSystemInterface)
        mock_fs.exists.return_value = True
        mock_fs.get_size.return_value = 10 * 1024 * 1024
        manager = self._make_manager(mock_fs)
        manager.load_settings()
        assert (
            manager.get_difficulty()
            == LevelSettingsConstants.DEFAULT_LEVEL_DIFFICULTY
        )

    def test_save_settings_atomic(self):
        mock_fs = MagicMock(spec=LevelFileSystemInterface)
        mock_fs.exists.return_value = False
        manager = self._make_manager(mock_fs)
        manager._settings["difficulty"] = 9
        manager._dirty = True
        with patch.object(Path, "replace"):
            manager.save_settings()
        mock_fs.write_json.assert_called_once()
        args, _ = mock_fs.write_json.call_args
        temp_path = args[0]
        assert temp_path.suffix == ".tmp"

    def test_settings_property_lazy_loads(self):
        mock_fs = MagicMock(spec=LevelFileSystemInterface)
        mock_fs.exists.return_value = True
        mock_fs.get_size.return_value = 200
        mock_fs.read_json.return_value = {"difficulty": 6}
        manager = self._make_manager(mock_fs)
        _ = manager.settings
        mock_fs.read_json.assert_called_once()


class TestLevelFilePaths:
    """Тесты для get_levels_directory и get_level_file_path."""

    def test_get_level_file_path_default(self):
        path = get_level_file_path()
        assert path.endswith("level_default.json")

    def test_get_level_file_path_custom_id(self):
        path = get_level_file_path("test123")
        assert path.endswith("level_test123.json")

    def test_get_level_file_path_contains_levels_dir(self):
        path = get_level_file_path()
        levels_dir = get_levels_directory()
        assert levels_dir in path
