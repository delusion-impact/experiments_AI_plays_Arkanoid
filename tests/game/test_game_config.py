"""
Тесты для модуля game_config.py
"""

from game.game_config import (
    BACKGROUND_COLOR,
    BALL_SIZE,
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MAX,
    BALL_SPEED_MIN,
    BIG_FONT_SIZE,
    BRICK_BORDER_COLOR,
    BRICK_COLORS,
    BRICK_COLS,
    BRICK_HEIGHT,
    BRICK_OFFSET_TOP,
    BRICK_PADDING,
    BRICK_ROWS,
    BRICK_WIDTH,
    DIRTY_RECT_BUFFER,
    FONT_NAME,
    FONT_SIZE,
    FPS,
    MAX_LIVES,
    MONO_FONT_NAMES,
    MONO_FONT_SIZE,
    MUSIC_DEFAULT_VOLUME,
    PADDLE_HEIGHT,
    PADDLE_SOUND_DURATION,
    PADDLE_SOUND_FREQUENCY,
    PADDLE_SOUND_VOLUME,
    PADDLE_SPEED,
    PADDLE_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SEPARATION_ZONE_BOTTOM,
    SEPARATION_ZONE_TOP,
    SOUND_DEFAULT_VOLUME,
    TEXT_COLOR,
    USE_DIRTY_RECTS,
)


class TestGameConfig:
    """Тесты для конфигурации игры."""

    def test_screen_dimensions(self):
        """Тест размеров экрана."""
        assert SCREEN_WIDTH == 800
        assert SCREEN_HEIGHT == 600
        assert FPS == 60

    def test_paddle_config(self):
        """Тест конфигурации платформы."""
        assert PADDLE_WIDTH == 120
        assert PADDLE_HEIGHT == 15
        assert PADDLE_SPEED == 45

    def test_ball_config(self):
        """Тест конфигурации мяча."""
        assert BALL_SIZE == 16
        # Значения соответствуют game/game_config.py (единый источник
        # скорости мяча с v2.3.162)
        assert BALL_SPEED_DEFAULT == 10
        assert BALL_SPEED_MIN == 1
        assert BALL_SPEED_MAX == 100
        assert BALL_SPEED_MIN <= BALL_SPEED_DEFAULT <= BALL_SPEED_MAX

    def test_brick_config(self):
        assert isinstance(BRICK_ROWS, int)
        assert BRICK_ROWS > 0
        assert isinstance(BRICK_COLS, int)
        assert BRICK_COLS > 0
        assert BRICK_WIDTH == 60
        assert BRICK_HEIGHT == 20
        assert isinstance(BRICK_PADDING, int)
        assert isinstance(BRICK_OFFSET_TOP, int)

    def test_game_constants(self):
        """Тест игровых констант."""
        assert MAX_LIVES == 3
        assert SEPARATION_ZONE_TOP == 226
        assert SEPARATION_ZONE_BOTTOM == 540

    def test_colors(self):
        """Тест цветов."""
        assert len(BRICK_COLORS) == 5
        assert all(
            isinstance(color, tuple) and len(color) == 3
            for color in BRICK_COLORS
        )
        assert isinstance(BACKGROUND_COLOR, tuple)
        assert len(BACKGROUND_COLOR) == 3
        assert isinstance(BRICK_BORDER_COLOR, tuple)
        assert len(BRICK_BORDER_COLOR) == 3
        assert isinstance(TEXT_COLOR, tuple)
        assert len(TEXT_COLOR) == 3

    def test_font_config(self):
        """Тест конфигурации шрифтов."""
        assert isinstance(FONT_NAME, str)
        assert FONT_SIZE == 20
        assert BIG_FONT_SIZE == 42
        assert MONO_FONT_SIZE == 18
        assert isinstance(MONO_FONT_NAMES, list)
        assert len(MONO_FONT_NAMES) > 0

    def test_sound_config(self):
        """Тест конфигурации звука."""
        assert 0.0 <= SOUND_DEFAULT_VOLUME <= 1.0
        assert 0.0 <= MUSIC_DEFAULT_VOLUME <= 1.0
        assert isinstance(PADDLE_SOUND_FREQUENCY, int)
        assert PADDLE_SOUND_FREQUENCY > 0
        assert PADDLE_SOUND_DURATION > 0
        assert 0.0 <= PADDLE_SOUND_VOLUME <= 1.0

    def test_optimization_config(self):
        """Тест конфигурации оптимизации."""
        assert isinstance(USE_DIRTY_RECTS, bool)
        assert isinstance(DIRTY_RECT_BUFFER, int)
        assert DIRTY_RECT_BUFFER >= 0
