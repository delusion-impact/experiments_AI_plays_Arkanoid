"""
Генератор уровней для игры Арканоид.

Модуль отвечает за генерацию новых уровней после победы игрока.
Поддерживает различные паттерны расположения кирпичей и
сохранение расстояния от самого низкого кирпича до платформы.
"""

import random
import time
from typing import Any, List, Optional

import pygame  # type: ignore[reportMissingImports]

from .game_config import (
    BRICK_HEIGHT,
    BRICK_PADDING,
    BRICK_WIDTH,
    ENABLE_LEVEL_GENERATION,
    MAX_BRICKS_PER_LEVEL,
    MIN_BRICKS_PER_LEVEL,
    PADDLE_HEIGHT,
    SCREEN_WIDTH,
    SEPARATION_ZONE_BOTTOM,
)


class LevelGenerator:
    """
    Генератор уровней для Арканоида.

    Создает различные паттерны расположения кирпичей с сохранением
    постоянного расстояния от самого низкого кирпича до платформы.
    """

    def __init__(
        self,
        seed: Optional[int] = None,
        difficulty: int = 1,
    ) -> None:
        """
        Инициализирует генератор уровней.

        Args:
            seed: Seed для генератора случайных чисел.
                  Если None, используется значение из конфигурации.
            difficulty: Сложность уровня (1-10).
        """
        if seed is None:
            seed = int(time.time() * 1000)
        self._rng = random.Random(seed)
        self._difficulty = max(1, min(10, difficulty))

    def _select_weighted_pattern(self) -> int:
        """
        Выбирает паттерн генерации с весами, зависящими от сложности.

        Returns:
            Индекс паттерна (0-4).
        """
        if self._difficulty <= 3:
            # Низкая сложность: больше grid/rows
            weights = [40, 35, 10, 10, 5]
        elif self._difficulty <= 7:
            # Средняя сложность: смешанные
            weights = [20, 20, 20, 20, 20]
        else:
            # Высокая сложность: больше diagonal/scattered
            weights = [5, 10, 15, 35, 35]

        return self._rng.choices(range(5), weights=weights)[0]

    def generate_level(
        self,
        target_brick_count: Optional[int] = None,
        min_distance_to_paddle: int = 325,
    ) -> List[pygame.Rect]:
        """
        Генерирует новый уровень с указанным количеством кирпичей.

        Args:
            target_brick_count: Желаемое количество кирпичей.
                                Если None, выбирается случайно в диапазоне.
            min_distance_to_paddle: Минимальное расстояние от низа самого
                                    низкого кирпича до платформы.

        Returns:
            Список pygame.Rect объектов, представляющих кирпичи.
        """
        if not ENABLE_LEVEL_GENERATION:
            return self._generate_default_grid()

        if target_brick_count is None:
            scale = max(5, self._difficulty * 4)
            target_brick_count = self._rng.randint(
                MIN_BRICKS_PER_LEVEL,
                min(MAX_BRICKS_PER_LEVEL, MIN_BRICKS_PER_LEVEL + scale),
            )

        target_brick_count = max(
            MIN_BRICKS_PER_LEVEL,
            min(target_brick_count, MAX_BRICKS_PER_LEVEL),
        )

        pattern = self._select_weighted_pattern()

        if pattern == 0:
            return self._generate_grid_pattern(
                target_brick_count, min_distance_to_paddle
            )
        elif pattern == 1:
            return self._generate_rows_pattern(
                target_brick_count, min_distance_to_paddle
            )
        elif pattern == 2:
            return self._generate_columns_pattern(
                target_brick_count, min_distance_to_paddle
            )
        elif pattern == 3:
            return self._generate_diagonal_pattern(
                target_brick_count, min_distance_to_paddle
            )
        else:
            return self._generate_scattered_pattern(
                target_brick_count, min_distance_to_paddle
            )

    def _calculate_brick_offset_top(self, min_distance_to_paddle: int) -> int:
        """
        Вычисляет BRICK_OFFSET_TOP для сохранения нужного расстояния до платформы.

        Args:
            min_distance_to_paddle: Расстояние от низа кирпича до платформы.

        Returns:
            Значение BRICK_OFFSET_TOP для заданного расстояния.
        """
        paddle_top = SEPARATION_ZONE_BOTTOM - PADDLE_HEIGHT
        default_offset = 60
        default_lowest_y = (
            default_offset + 4 * (BRICK_HEIGHT + BRICK_PADDING) + BRICK_HEIGHT
        )
        default_distance = paddle_top - default_lowest_y

        new_distance = min_distance_to_paddle
        offset_adjustment = new_distance - default_distance

        return max(30, default_offset + offset_adjustment)

    def _generate_default_grid(self) -> List[pygame.Rect]:
        """
        Генерирует стандартную сетку кирпичей (5x10).

        Returns:
            Список pygame.Rect кирпичей.
        """
        from .game_config import (
            BRICK_COLS,
            BRICK_OFFSET_TOP,
            BRICK_ROWS,
        )

        bricks = []
        start_x = (
            SCREEN_WIDTH
            - (BRICK_COLS * BRICK_WIDTH + (BRICK_COLS - 1) * BRICK_PADDING)
        ) // 2
        for row in range(BRICK_ROWS):
            for col in range(BRICK_COLS):
                x = start_x + col * (BRICK_WIDTH + BRICK_PADDING)
                y = BRICK_OFFSET_TOP + row * (BRICK_HEIGHT + BRICK_PADDING)
                bricks.append(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))
        return bricks

    def _generate_grid_pattern(
        self, target_count: int, min_distance_to_paddle: int
    ) -> List[pygame.Rect]:
        """Генерирует сетку с указанным количеством кирпичей."""
        offset_top = self._calculate_brick_offset_top(min_distance_to_paddle)

        max_cols = (SCREEN_WIDTH - 40) // (BRICK_WIDTH + BRICK_PADDING)
        cols = min(max_cols, target_count)

        start_x = (
            SCREEN_WIDTH - (cols * BRICK_WIDTH + (cols - 1) * BRICK_PADDING)
        ) // 2
        rows = (target_count + cols - 1) // cols
        rows = min(rows, 5)

        bricks = []
        for row in range(rows):
            for col in range(cols):
                if len(bricks) >= target_count:
                    break
                x = start_x + col * (BRICK_WIDTH + BRICK_PADDING)
                y = offset_top + row * (BRICK_HEIGHT + BRICK_PADDING)
                bricks.append(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))
        return bricks

    def _generate_rows_pattern(
        self, target_count: int, min_distance_to_paddle: int
    ) -> List[pygame.Rect]:
        """Генерирует уровень с неполными рядами (ступенчатый узор)."""
        offset_top = self._calculate_brick_offset_top(min_distance_to_paddle)

        bricks = []
        cols = 10
        start_x = (
            SCREEN_WIDTH - (cols * BRICK_WIDTH + (cols - 1) * BRICK_PADDING)
        ) // 2
        row_lengths = self._distribute_bricks_across_rows(target_count, 5)

        for row, length in enumerate(row_lengths):
            if length == 0:
                continue
            row_start = (cols - length) // 2
            for col in range(row_start, row_start + length):
                x = start_x + col * (BRICK_WIDTH + BRICK_PADDING)
                y = offset_top + row * (BRICK_HEIGHT + BRICK_PADDING)
                bricks.append(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))
        return bricks

    def _generate_columns_pattern(
        self, target_count: int, min_distance_to_paddle: int
    ) -> List[pygame.Rect]:
        """Генерирует вертикальные столбцы с пробелами."""
        offset_top = self._calculate_brick_offset_top(min_distance_to_paddle)

        bricks = []
        cols = 10
        available_cols = [i for i in range(cols) if self._rng.random() > 0.3]
        if len(available_cols) < 3:
            available_cols = list(range(cols))

        start_x = (
            SCREEN_WIDTH - (cols * BRICK_WIDTH + (cols - 1) * BRICK_PADDING)
        ) // 2

        for col_idx in available_cols:
            if len(bricks) >= target_count:
                break
            x = start_x + col_idx * (BRICK_WIDTH + BRICK_PADDING)

            bricks_in_col = self._rng.randint(2, 5)
            col_start = self._rng.randint(0, 5 - bricks_in_col)

            for row in range(col_start, col_start + bricks_in_col):
                if len(bricks) >= target_count:
                    break
                y = offset_top + row * (BRICK_HEIGHT + BRICK_PADDING)
                bricks.append(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))
        return bricks

    def _generate_diagonal_pattern(
        self, target_count: int, min_distance_to_paddle: int
    ) -> List[pygame.Rect]:
        """Генерирует диагональный узор."""
        offset_top = self._calculate_brick_offset_top(min_distance_to_paddle)

        cols = 10
        start_x = (
            SCREEN_WIDTH - (cols * BRICK_WIDTH + (cols - 1) * BRICK_PADDING)
        ) // 2
        bricks = []

        diagonal_offset = self._rng.randint(0, 3)

        for i in range(target_count):
            row = (i + diagonal_offset) % 5
            col = i % cols
            if col >= cols or len(bricks) >= target_count:
                break

            x = start_x + col * (BRICK_WIDTH + BRICK_PADDING)
            y = offset_top + row * (BRICK_HEIGHT + BRICK_PADDING)

            if not any(
                b.colliderect(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))
                for b in bricks
            ):
                bricks.append(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))

        return bricks

    def _generate_scattered_pattern(
        self, target_count: int, min_distance_to_paddle: int
    ) -> List[pygame.Rect]:
        """Генерирует хаотично расположенные кирпичи."""
        offset_top = self._calculate_brick_offset_top(min_distance_to_paddle)

        cols = 10
        start_x = (
            SCREEN_WIDTH - (cols * BRICK_WIDTH + (cols - 1) * BRICK_PADDING)
        ) // 2

        positions = []
        for row in range(5):
            for col in range(cols):
                x = start_x + col * (BRICK_WIDTH + BRICK_PADDING)
                y = offset_top + row * (BRICK_HEIGHT + BRICK_PADDING)
                positions.append((x, y))

        self._rng.shuffle(positions)

        bricks = []
        for x, y in positions[:target_count]:
            bricks.append(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))

        return bricks

    def _distribute_bricks_across_rows(
        self, total_bricks: int, num_rows: int
    ) -> List[int]:
        """
        Распределяет кирпичи по рядам.

        Args:
            total_bricks: Общее количество кирпичей.
            num_rows: Количество рядов.

        Returns:
            Список с количеством кирпичей в каждом ряду.
        """
        if total_bricks <= 0:
            return [0] * num_rows

        base = total_bricks // num_rows
        remainder = total_bricks % num_rows

        distribution = [base] * num_rows

        indices = list(range(num_rows))
        self._rng.shuffle(indices)

        for i in range(remainder):
            distribution[indices[i]] += 1

        return distribution


def get_level_generator(
    seed: Optional[int] = None,
    difficulty: int = 1,
) -> LevelGenerator:
    """
    Получает экземпляр генератора уровней (всегда создается новый экземпляр).

    Args:
        seed: Seed для генератора случайных чисел.
        difficulty: Сложность уровня (1-10).

    Returns:
        Экземпляр LevelGenerator.
    """
    return LevelGenerator(seed=seed, difficulty=difficulty)


def generate_new_level(
    target_brick_count: Optional[int] = None,
    min_distance_to_paddle: int = 325,
    level_settings: Any = None,
    settings_manager: Any = None,
) -> List[pygame.Rect]:
    """
    Генерирует новый уровень.

    Args:
        target_brick_count: Желаемое количество кирпичей.
        min_distance_to_paddle: Минимальное расстояние до платформы.
        level_settings: LevelSettingsManager для получения параметров.
        settings_manager: SettingsManager для получения max_blocks.

    Returns:
        Список кирпичей (pygame.Rect).
    """
    seed = None
    difficulty = 1
    if level_settings is not None:
        if target_brick_count is None:
            target_brick_count = level_settings.get_brick_count()
        if min_distance_to_paddle is None or min_distance_to_paddle == 325:
            min_distance_to_paddle = (
                level_settings.get_min_distance_to_paddle()
            )
        ls_seed = level_settings.get_level_seed()
        seed = ls_seed if ls_seed != 0 else None
        difficulty = level_settings.get_difficulty()

    # Применяем max_blocks из settings.json как верхнюю границу
    max_blocks = MAX_BRICKS_PER_LEVEL
    if settings_manager is not None and hasattr(
        settings_manager, "get_max_blocks"
    ):
        max_blocks = settings_manager.get_max_blocks()
    if target_brick_count is not None:
        target_brick_count = max(
            MIN_BRICKS_PER_LEVEL, min(target_brick_count, max_blocks)
        )

    generator = get_level_generator(seed=seed, difficulty=difficulty)
    if target_brick_count is None:
        target_brick_count = generator._rng.randint(
            MIN_BRICKS_PER_LEVEL, max_blocks
        )
    return generator.generate_level(target_brick_count, min_distance_to_paddle)


def generate_default_bricks() -> List[pygame.Rect]:
    """
    Генерирует кирпичи по умолчанию (стандартная сетка).

    Returns:
        Список кирпичей (pygame.Rect).
    """
    generator = LevelGenerator()
    return generator._generate_default_grid()


def handle_level_generation(new_bricks):
    """Обработка генерации нового уровня при победе"""
    if new_bricks is not None and len(new_bricks) == 0:
        try:
            from .game_config import ENABLE_LEVEL_GENERATION
        except ImportError:
            try:
                from game.game_config import ENABLE_LEVEL_GENERATION
            except ImportError:
                ENABLE_LEVEL_GENERATION = False

        if ENABLE_LEVEL_GENERATION and generate_new_level is not None:
            print(
                f"[DEBUG] Генерация уровня: "
                f"ENABLE={ENABLE_LEVEL_GENERATION}, "
                f"func={generate_new_level}"
            )
            new_bricks = generate_new_level()
            print(
                f"[DEBUG] Сгенерировано кирпичей: "
                f"{len(new_bricks) if new_bricks else 0}"
            )
    return new_bricks
