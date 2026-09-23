"""
Module: brick_utils
Утилиты для работы с геометрией блоков.

Ответственность:
- единое извлечение границ блоков (pygame.Rect или совместимые объекты);
- NumPy-представление блоков для векторной проверки столкновений;
- стабильная сигнатура (хеш) раскладки блоков для кэша траекторий.

Оптимизация P1-Medium: full simulation O(n×m) на каждый кадр заменена
векторной проверкой столкновений через NumPy и кэшированием по хешу состояния.
"""

import hashlib
from typing import Any, List, Tuple

import numpy as np

DEFAULT_BRICK_WIDTH: int = 60
DEFAULT_BRICK_HEIGHT: int = 20

# Порог, начиная с которого одиночный векторный вызов NumPy амортизирует
# накладные расходы на временные массивы лучше, чем короткий скалярный скан.
VECTORIZED_BRICK_THRESHOLD: int = 256

BrickBounds = Tuple[float, float, float, float]


def _brick_bounds(brick: Any) -> BrickBounds:
    """Извлечь (left, right, top, bottom) из Rect-совместимого объекта."""
    left = getattr(brick, "left", getattr(brick, "x", 0.0))
    width = getattr(brick, "width", DEFAULT_BRICK_WIDTH)
    height = getattr(brick, "height", DEFAULT_BRICK_HEIGHT)
    right = getattr(brick, "right", left + width)
    top = getattr(brick, "top", getattr(brick, "y", 0.0))
    bottom = getattr(brick, "bottom", top + height)
    return (float(left), float(right), float(top), float(bottom))


def extract_brick_bounds(bricks: Any) -> List[BrickBounds]:
    """Вернуть список границ блоков [(left, right, top, bottom), ...]."""
    if bricks is None:
        return []
    result: List[BrickBounds] = []
    try:
        iterator = iter(bricks)
    except TypeError:
        return result
    for brick in iterator:
        result.append(_brick_bounds(brick))
    return result


def bricks_signature(bricks: Any) -> str:
    """Стабильный короткий хеш раскладки блоков (порядок не важен).

    Используется в ключах кэша траекторий: одинаковая раскладка блоков
    даёт одинаковый хеш независимо от порядка в списке.
    """
    bounds = extract_brick_bounds(bricks)
    if not bounds:
        return "empty"
    hasher = hashlib.blake2b(digest_size=8)
    for left, right, top, bottom in sorted(bounds):
        hasher.update(
            f"{left:.1f},{right:.1f},{top:.1f},{bottom:.1f};".encode("ascii")
        )
    return hasher.hexdigest()


class BrickSimulation:
    """Представление блоков для симуляции без копирования на каждом шаге.

    Раньше на каждом из n шагов симуляции список блоков копировался
    (``sim_bricks[:]``) и один блок удалялся через ``list.remove`` — это
    давало O(n×m) Python-накладных расходов и постоянные аллокации.

    Теперь блоки хранятся один раз:
    - плоский список границ для быстрого скалярного скана (типовые поля);
    - NumPy-массивы границ (векторизованное представление) и одна векторная
      проверка для больших полей (>= VECTORIZED_BRICK_THRESHOLD);
    - булева маска «живых» блоков вместо удаления элементов списка;
    - O(1) широкофазная AABB-проверка всего поля блоков, чтобы шаги
      симуляции вне зоны блоков вообще не доходили до скана.
    """

    __slots__ = (
        "_flat",
        "_left",
        "_right",
        "_top",
        "_bottom",
        "_alive",
        "_alive_np",
        "_remaining",
        "_x_min",
        "_x_max",
        "_y_min",
        "_y_max",
    )

    def __init__(self, bricks: Any) -> None:
        flat = extract_brick_bounds(bricks)
        count = len(flat)
        self._flat = flat
        self._alive = [True] * count
        self._remaining = count

        if count:
            self._left = np.fromiter(
                (b[0] for b in flat), dtype=np.float64, count=count
            )
            self._right = np.fromiter(
                (b[1] for b in flat), dtype=np.float64, count=count
            )
            self._top = np.fromiter(
                (b[2] for b in flat), dtype=np.float64, count=count
            )
            self._bottom = np.fromiter(
                (b[3] for b in flat), dtype=np.float64, count=count
            )
            self._x_min = float(self._left.min())
            self._x_max = float(self._right.max())
            self._y_min = float(self._top.min())
            self._y_max = float(self._bottom.max())
        else:
            empty = np.empty(0, dtype=np.float64)
            self._left = empty
            self._right = empty
            self._top = empty
            self._bottom = empty
            self._x_min = self._x_max = 0.0
            self._y_min = self._y_max = 0.0

        self._alive_np = np.ones(count, dtype=bool)

    def __len__(self) -> int:
        return self._remaining

    @property
    def remaining(self) -> int:
        """Количество ещё не сбитых блоков."""
        return self._remaining

    def hit_index(self, x: float, y: float, radius: float) -> int:
        """Индекс первого столкнувшегося блока или -1.

        Полностью повторяет прежнюю скалярную логику:
        сначала проверяется расширенный на радиус AABB, затем либо центр
        мяча внутри блока, либо расстояние до ближайшей точки <= радиуса.
        Порядок обхода — исходный порядок блоков.
        """
        if self._remaining == 0:
            return -1

        if (
            x < self._x_min - radius
            or x > self._x_max + radius
            or y < self._y_min - radius
            or y > self._y_max + radius
        ):
            return -1

        if self._remaining >= VECTORIZED_BRICK_THRESHOLD:
            return self._hit_index_vectorized(x, y, radius)
        return self._hit_index_scalar(x, y, radius)

    def _hit_index_scalar(self, x: float, y: float, radius: float) -> int:
        radius_sq = radius * radius
        flat = self._flat
        alive = self._alive
        for index, (left, right, top, bottom) in enumerate(flat):
            if not alive[index]:
                continue
            if not (
                left - radius <= x <= right + radius
                and top - radius <= y <= bottom + radius
            ):
                continue
            if left <= x <= right and top <= y <= bottom:
                return index
            closest_x = left if x < left else (right if x > right else x)
            closest_y = top if y < top else (bottom if y > bottom else y)
            if (x - closest_x) ** 2 + (y - closest_y) ** 2 <= radius_sq:
                return index
        return -1

    def _hit_index_vectorized(self, x: float, y: float, radius: float) -> int:
        left = self._left
        right = self._right
        top = self._top
        bottom = self._bottom

        in_box = (
            (left - radius <= x)
            & (x <= right + radius)
            & (top - radius <= y)
            & (y <= bottom + radius)
        )
        if not bool(in_box.any()):
            return -1

        center_in = (left <= x) & (x <= right) & (top <= y) & (y <= bottom)
        closest_x = np.clip(x, left, right)
        closest_y = np.clip(y, top, bottom)
        dist_sq = (x - closest_x) ** 2 + (y - closest_y) ** 2
        hit = in_box & (center_in | (dist_sq <= radius * radius))
        hit &= self._alive_np
        if not bool(hit.any()):
            return -1
        return int(np.argmax(hit))

    def remove(self, index: int) -> None:
        """Пометить блок как сбитый (без сдвига элементов списка)."""
        if 0 <= index < len(self._alive) and self._alive[index]:
            self._alive[index] = False
            self._alive_np[index] = False
            self._remaining -= 1
