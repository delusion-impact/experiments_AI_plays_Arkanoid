"""
Module: trajectory_cache
Логика кэширования результатов расчётов траекторий.
Ответственность: хранение и управление LRU кэшем для всех типов расчётов.

Оптимизация P1-Medium: ключи кэша строятся по полному хешу состояния,
включая раскладку блоков и позицию платформы. Это исключает повторный
запуск полной O(n×m) симуляции для уже посчитанного состояния.
"""

import hashlib
from typing import Any, Dict, List, Optional

from ..game_state import GameState, Point
from .brick_utils import bricks_signature


class TrajectoryCache:
    """Кэш для результатов расчётов траекторий с LRU стратегией очистки"""

    def __init__(self, max_size: int = 200) -> None:
        self._max_size: int = max_size

        # Кэши для разных типов расчётов
        self._trajectory_cache: Dict[str, List[Point]] = {}
        self._intersection_cache: Dict[str, Optional[Point]] = {}
        self._after_bounce_cache: Dict[str, List[Point]] = {}

        # Порядок доступа для LRU стратегии
        self._cache_access_order: Dict[str, List[str]] = {
            "trajectory": [],
            "intersection": [],
            "after_bounce": [],
        }

    def get_trajectory(self, key: str) -> Optional[List[Point]]:
        """Получить траекторию из кэша"""
        if key in self._trajectory_cache:
            self._update_access_order("trajectory", key)
            return self._trajectory_cache[key]
        return None

    def get_intersection(self, key: str) -> Optional[Optional[Point]]:
        """Получить точку пересечения из кэша"""
        if key in self._intersection_cache:
            self._update_access_order("intersection", key)
            return self._intersection_cache[key]
        return None

    def get_after_bounce(self, key: str) -> Optional[List[Point]]:
        """Получить траекторию после отскока из кэша"""
        if key in self._after_bounce_cache:
            self._update_access_order("after_bounce", key)
            return self._after_bounce_cache[key]
        return None

    def store_trajectory(self, key: str, value: List[Point]) -> None:
        """Сохранить траекторию в кэш"""
        self._store_result(self._trajectory_cache, "trajectory", key, value)

    def store_intersection(self, key: str, value: Optional[Point]) -> None:
        """Сохранить точку пересечения в кэш"""
        self._store_result(
            self._intersection_cache, "intersection", key, value
        )

    def store_after_bounce(self, key: str, value: List[Point]) -> None:
        """Сохранить траекторию после отскока в кэш"""
        self._store_result(
            self._after_bounce_cache, "after_bounce", key, value
        )

    def clear(self) -> None:
        """Очистить все кэши полностью"""
        self._trajectory_cache.clear()
        self._intersection_cache.clear()
        self._after_bounce_cache.clear()
        self._cache_access_order = {
            "trajectory": [],
            "intersection": [],
            "after_bounce": [],
        }

    @staticmethod
    def create_state_hash(game_state: GameState) -> str:
        """Полный хеш состояния игры для кэша.

        Учитывает позицию/скорость мяча, платформу, скорость платформы,
        скорость мяча и полную раскладку блоков. Именно этот хеш позволяет
        переиспользовать результат полной симуляции между кадрами и
        гарантирует, что изменившаяся раскладка блоков не даст устаревший кэш.
        """
        ball = game_state.ball_position
        vel = game_state.ball_velocity
        paddle = getattr(game_state, "paddle_position", None)
        if paddle is not None:
            paddle_x = round(paddle.x)
            paddle_y = round(paddle.y)
        else:
            paddle_x = 0
            paddle_y = 0

        signature = "|".join(
            str(part)
            for part in (
                round(ball.x),
                round(ball.y),
                round(vel.x),
                round(vel.y),
                paddle_x,
                paddle_y,
                getattr(game_state, "paddle_width", 0),
                round(getattr(game_state, "paddle_velocity_x", 0.0), 2),
                getattr(game_state, "ball_speed", 0),
                bricks_signature(
                    getattr(game_state, "remaining_bricks", None)
                ),
            )
        )
        digest = hashlib.blake2b(digest_size=8)
        digest.update(signature.encode("utf-8", errors="replace"))
        return digest.hexdigest()

    @staticmethod
    def create_trajectory_key(game_state: GameState, max_points: int) -> str:
        """Создать ключ кэша для расчёта траектории (по хешу состояния)"""
        ball_x = round(game_state.ball_position.x)
        ball_y = round(game_state.ball_position.y)
        vel_x = round(game_state.ball_velocity.x)
        vel_y = round(game_state.ball_velocity.y)
        brick_count = (
            len(game_state.remaining_bricks)
            if game_state.remaining_bricks
            else 0
        )
        state_hash = TrajectoryCache.create_state_hash(game_state)
        return (
            f"traj_{ball_x}_{ball_y}_{vel_x}_{vel_y}_{brick_count}_"
            f"{max_points}_{state_hash}"
        )

    @staticmethod
    def create_intersection_key(game_state: GameState, paddle_y: float) -> str:
        """Создать ключ кэша для расчёта пересечения с платформой"""
        ball_x = round(game_state.ball_position.x)
        ball_y = round(game_state.ball_position.y)
        vel_x = round(game_state.ball_velocity.x)
        vel_y = round(game_state.ball_velocity.y)
        brick_count = (
            len(game_state.remaining_bricks)
            if game_state.remaining_bricks
            else 0
        )
        state_hash = TrajectoryCache.create_state_hash(game_state)
        return (
            f"intersect_{ball_x}_{ball_y}_{vel_x}_{vel_y}_{brick_count}_"
            f"{round(paddle_y)}_{state_hash}"
        )

    @staticmethod
    def create_after_bounce_key(
        game_state: GameState, bounce_point: Point, bounce_x: float
    ) -> str:
        """Создать ключ кэша для расчёта траектории после отскока"""
        bounce_x_rounded = round(bounce_point.x / 5) * 5
        bounce_y_rounded = round(bounce_point.y / 5) * 5
        bounce_x_pos = round(bounce_x / 5) * 5
        vel_y = round(game_state.ball_velocity.y)
        paddle_cx = round(game_state.paddle_position.x / 5) * 5
        paddle_w = game_state.paddle_width
        ball_speed = game_state.ball_speed
        brick_count = (
            len(game_state.remaining_bricks)
            if game_state.remaining_bricks
            else 0
        )
        state_hash = TrajectoryCache.create_state_hash(game_state)
        return (
            f"after_bounce_{bounce_x_rounded}_{bounce_y_rounded}_"
            f"{bounce_x_pos}_{vel_y}_{paddle_cx}_{paddle_w}_"
            f"{ball_speed}_{brick_count}_{state_hash}"
        )

    def _update_access_order(self, cache_type: str, key: str) -> None:
        """Обновить порядок доступа для LRU стратегии"""
        if key in self._cache_access_order[cache_type]:
            self._cache_access_order[cache_type].remove(key)
        self._cache_access_order[cache_type].append(key)

    def _store_result(
        self, cache_dict: Dict[str, Any], cache_type: str, key: str, value: Any
    ) -> None:
        """Сохранить результат в кэш с автоматической очисткой при переполнении"""
        if len(cache_dict) >= self._max_size:
            self._evict_old_entries(cache_dict, cache_type)

        cache_dict[key] = value
        self._update_access_order(cache_type, key)

    def _evict_old_entries(
        self, cache_dict: Dict[str, Any], cache_type: str
    ) -> None:
        """Удалить наименее используемые записи из кэша (LRU)"""
        if self._cache_access_order[cache_type]:
            keys_to_remove = self._cache_access_order[cache_type][
                : self._max_size // 4
            ]
            for k in keys_to_remove:
                if k in cache_dict:
                    del cache_dict[k]
                if k in self._cache_access_order[cache_type]:
                    self._cache_access_order[cache_type].remove(k)
        else:
            keys_to_remove = list(cache_dict.keys())[: self._max_size // 4]
            for k in keys_to_remove:
                del cache_dict[k]


# Обратная совместимость для старых импортов
create_cache_key = TrajectoryCache.create_trajectory_key
create_intersection_cache_key = TrajectoryCache.create_intersection_key
create_after_bounce_cache_key = TrajectoryCache.create_after_bounce_key
