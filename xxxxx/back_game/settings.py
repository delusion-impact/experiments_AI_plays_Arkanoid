"""
Система управления настройками игры Арканоид.
Сохраняет и загружает настройки в файл с валидацией и версионированием.

Улучшения:
- Валидация загружаемых данных
- Версионирование настроек
- Инъекция зависимостей для тестирования
- Атомарное сохранение
- Константы вместо магических чисел
- Улучшенная обработка ошибок
- Безопасная работа с путями (защита от path traversal)
- Ленивая загрузка настроек
- Кэширование путей
- Интерфейс для файловой системы (для тестирования)

Теперь поддерживает разделение на game_settings и level_settings:
- game.config.game_settings: настройки игры (скорость мяча, логи AI)
- game.config.level_settings: настройки уровней (сложность, количество кирпичей)
"""

# Реэкспорт из game.config для обратной совместимости
from .config.game_settings import (
    SettingsManager,
    SettingsConstants,
    SettingsValidator,
    get_settings_file_path,
)

# Реэкспорт константы для обратной совместимости
SETTINGS_FILE: str = get_settings_file_path()

# Для обратной совместимости также экспортируем всё из game_config

__all__ = [
    "SettingsManager",
    "SettingsConstants",
    "SettingsValidator",
    "get_settings_file_path",
    "SETTINGS_FILE",
]
