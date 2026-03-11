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
    SettingsConstants,
    SettingsValidator,
    FileSystemInterface,
    RealFileSystem,
    safe_join_path,
    get_game_directory,
    get_settings_file_path,
    SettingsManager,
)

# Реэкспорт константы для обратной совместимости
SETTINGS_FILE: str = get_settings_file_path()

# Для обратной совместимости также экспортируем всё из game_config
from .game_config import (
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MIN,
    BALL_SPEED_MAX,
    BALL_SIZE,
    PADDLE_WIDTH,
    PADDLE_HEIGHT,
    PADDLE_SPEED,
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FPS,
    BRICK_ROWS,
    BRICK_COLS,
    BRICK_WIDTH,
    BRICK_HEIGHT,
    BRICK_PADDING,
    BRICK_OFFSET_TOP,
    MAX_LIVES,
    SEPARATION_ZONE_TOP,
    SEPARATION_ZONE_BOTTOM,
    BRICK_COLORS,
    BACKGROUND_COLOR,
    BRICK_BORDER_COLOR,
    TEXT_COLOR,
    FONT_NAME,
    FONT_SIZE,
    BIG_FONT_SIZE,
    MONO_FONT_SIZE,
    SOUND_DEFAULT_VOLUME,
    MUSIC_DEFAULT_VOLUME,
    PADDLE_SOUND_FREQUENCY,
    PADDLE_SOUND_DURATION,
    PADDLE_SOUND_VOLUME,
    USE_DIRTY_RECTS,
    DIRTY_RECT_BUFFER,
    RANDOM_BALL_START_DIRECTION,
    ENABLE_LEVEL_GENERATION,
    MIN_BRICKS_PER_LEVEL,
    MAX_BRICKS_PER_LEVEL,
    LEVEL_GENERATION_SEED,
)
