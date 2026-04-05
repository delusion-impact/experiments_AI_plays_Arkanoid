"""
Модуль кэширования для TrajectoryPredictor.
Содержит классы и методы для LRU-кэширования результатов расчетов.
"""

from typing import Any, Dict, List, Optional

from ai.game_state import GameState, Point


class TrajectoryCache:
    """Класс для управления кэшем траекторий"""

    def __init__(self, max_size: int = 200):
        self._trajectory_cache: Dict[str, List[Point]] = {}
        self._intersection_cache: Dict[str, Optional[Point]] = {}
        self._after_bounce_cache: Dict[str, List[Point]] = {}
        self._cache_max_size = max_size
        self._cache_access_order: Dict[str, List[str]] = {
            "trajectory": [],
            "intersection": [],
            "after_bounce": [],
        }

    def get_trajectory(self, key: str) -> Optional[List[Point]]:
        """Получает траекторию из кэша"""
        if key in self._trajectory_cache:
            self._update_access_order("trajectory", key)
            return self._trajectory_cache[key]
        return None

    def set_trajectory(self, key: str, value: List[Point]) -> None:
        """Сохраняет траекторию в кэш"""
        self._cache_with_lru(self._trajectory_cache, "trajectory", key, value)

    def get_intersection(self, key: str) -> Optional[Point]:
        """Получает точку пересечения из кэша"""
        if key in self._intersection_cache:
            self._update_access_order("intersection", key)
            return self._intersection_cache[key]
        return None

    def set_intersection(self, key: str, value: Point) -> None:
        """Сохраняет точку пересечения в кэш"""
        self._cache_with_lru(self._intersection_cache, "intersection", key, value)

    def get_after_bounce(self, key: str) -> Optional[List[Point]]:
        """Получает траекторию после отскока из кэша"""
        if key in self._after_bounce_cache:
            self._update_access_order("after_bounce", key)
            return self._after_bounce_cache[key]
        return None

    def set_after_bounce(self, key: str, value: List[Point]) -> None:
        """Сохраняет траекторию после отскока в кэш"""
        self._cache_with_lru(self._after_bounce_cache, "after_bounce", key, value)

    def _update_access_order(self, cache_type: str, key: str) -> None:
        """Обновляет порядок доступа для LRU"""
        if key in self._cache_access_order[cache_type]:
            self._cache_access_order[cache_type].remove(key)
        self._cache_access_order[cache_type].append(key)

    def _cache_with_lru(
        self, cache_dict: Dict[str, Any], cache_type: str, key: str, value: Any
    ) -> None:
        """Сохраняет результат в кэш с LRU стратегией"""
        if len(cache_dict) >= self._cache_max_size:
            if self._cache_access_order[cache_type]:
                keys_to_remove = self._cache_access_order[cache_type][
                    : self._cache_max_size // 4
                ]
                for k in keys_to_remove:
                    if k in cache_dict:
                        del cache_dict[k]
                    if k in self._cache_access_order[cache_type]:
                        self._cache_access_order[cache_type].remove(k)
            else:
                keys_to_remove = list(cache_dict.keys())[: self._cache_max_size // 4]
                for k in keys_to_remove:
                    del cache_dict[k]

        cache_dict[key] = value
        self._update_access_order(cache_type, key)

    def clear(self) -> None:
        """Очищает все кэши"""
        self._trajectory_cache.clear()
        self._intersection_cache.clear()
        self._after_bounce_cache.clear()
        self._cache_access_order = {
            "trajectory": [],
            "intersection": [],
            "after_bounce": [],
        }

    @property
    def trajectory_cache(self) -> Dict[str, List[Point]]:
        return self._trajectory_cache

    @property
    def intersection_cache(self) -> Dict[str, Optional[Point]]:
        return self._intersection_cache

    @property
    def after_bounce_cache(self) -> Dict[str, List[Point]]:
        return self._after_bounce_cache

    @property
    def cache_access_order(self) -> Dict[str, List[str]]:
        return self._cache_access_order


def create_cache_key(game_state: GameState, max_points: int) -> str:
    """Создает ключ кэша для траектории"""
    ball_x = round(game_state.ball_position.x / 5) * 5
    ball_y = round(game_state.ball_position.y / 5) * 5
    vel_x = round(game_state.ball_velocity.x)
    vel_y = round(game_state.ball_velocity.y)
    brick_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 0
    return f"traj_{ball_x}_{ball_y}_{vel_x}_{vel_y}_{brick_count}_{max_points}"


def create_intersection_cache_key(game_state: GameState, paddle_y: float) -> str:
    """Создает ключ кэша для пересечения с платформой"""
    ball_x = round(game_state.ball_position.x / 5) * 5
    ball_y = round(game_state.ball_position.y / 5) * 5
    vel_x = round(game_state.ball_velocity.x)
    vel_y = round(game_state.ball_velocity.y)
    paddle_y_rounded = round(paddle_y / 5) * 5
    brick_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 0
    return (
        f"intersect_{ball_x}_{ball_y}_{vel_x}_{vel_y}_{brick_count}_{paddle_y_rounded}"
    )


def create_after_bounce_cache_key(
    game_state: GameState, bounce_point: Point, bounce_x: float
) -> str:
    """Создает ключ кэша для траектории после отскока"""
    bounce_x_rounded = round(bounce_point.x / 5) * 5
    bounce_y_rounded = round(bounce_point.y / 5) * 5
    bounce_x_pos = round(bounce_x / 5) * 5
    vel_y = round(game_state.ball_velocity.y)
    return f"after_bounce_{bounce_x_rounded}_{bounce_y_rounded}_{bounce_x_pos}_{vel_y}"
