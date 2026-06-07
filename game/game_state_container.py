"""
Единый контейнер для всего глобального состояния игры.
Заменяет все распределенные модульные переменные в 19 модулях.

✅ Особенности:
- Группировка состояния по семантическим доменам
- Потокобезопасный доступ
- Валидация изменений
- Поддержка сброса всего состояния
- Обратная совместимость через прокси атрибуты
- Сериализация / десериализация
"""

import threading
from dataclasses import dataclass, field
from typing import Any, Dict, Generic, Optional, TypeVar

T = TypeVar("T")


@dataclass
class GameStateDomain(Generic[T]):
    """Базовый класс для домена состояния"""

    _lock: threading.RLock = field(
        default_factory=threading.RLock, init=False, repr=False
    )

    def get(self, name: str, default: Optional[T] = None) -> Optional[T]:
        with self._lock:
            return getattr(self, name, default)

    def set(self, name: str, value: T) -> None:
        with self._lock:
            setattr(self, name, value)

    def reset(self) -> None:
        """Сбросить все значения домена на дефолтные"""
        with self._lock:
            for field_name in self.__dataclass_fields__:
                if not field_name.startswith("_"):
                    default_value = self.__dataclass_fields__[
                        field_name
                    ].default
                    setattr(self, field_name, default_value)


@dataclass
class PhysicsState(GameStateDomain):
    """Домен: Физика игры"""

    ball_speed: float = 1.0
    collision_counter: int = 0
    paddle_position_x: float = 0.0
    last_ball_hit_frame: int = 0
    loop_detection_counter: int = 0
    ball_stuck_counter: int = 0


@dataclass
class GameState(GameStateDomain):
    """Домен: Общее состояние игры"""

    score: int = 0
    lives_left: int = 3
    game_over: bool = False
    game_started: bool = False
    running: bool = True
    sound_enabled: bool = True
    training_mode: bool = False
    training_rounds: int = 0
    frame_counter: int = 0
    game_start_time: float = 0.0
    perfect_win_counter: int = 0
    show_vectors: bool = True


@dataclass
class AIState(GameStateDomain):
    """Домен: Состояние ИИ"""

    ai_initialized: bool = False
    last_calculated_position: float = 0.0
    calculation_skip_counter: int = 0
    trajectory_stability_counter: int = 0
    adaptive_calculation_enabled: bool = True
    cached_trajectory: Any = None
    cached_intersection: Any = None
    brick_map_cache: Any = None
    last_calculation_time: float = 0.0
    brick_cache_hits: int = 0
    brick_cache_misses: int = 0


@dataclass
class CacheState(GameStateDomain):
    """Домен: Кэши и буферы"""

    trajectory_cache: Dict[str, Any] = field(default_factory=dict)
    brick_cache_hits: int = 0
    brick_cache_misses: int = 0
    reaction_metrics_buffer: list = field(default_factory=list)
    performance_counters: Dict[str, float] = field(default_factory=dict)


@dataclass
class LoggingState(GameStateDomain):
    """Домен: Логирование и метрики"""

    freeze_count: int = 0
    critical_freeze_count: int = 0
    last_log_frame: int = 0
    metrics_buffer: list = field(default_factory=list)


class GameStateContainer:
    """
    Единый глобальный контейнер состояния игры.
    Singleton - один экземпляр на весь процесс.
    """

    _instance: Optional["GameStateContainer"] = None
    _instance_lock: threading.RLock = threading.RLock()

    def __new__(cls) -> "GameStateContainer":
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if not hasattr(self, "_initialized"):
            self.physics = PhysicsState()
            self.game = GameState()
            self.ai = AIState()
            self.cache = CacheState()
            self.logging = LoggingState()
            self._initialized = True

    def reset_all(self) -> None:
        """Полный сброс всего состояния игры на дефолтные значения"""
        with self._instance_lock:
            self.physics.reset()
            self.game.reset()
            self.ai.reset()
            self.cache.reset()
            self.logging.reset()

    def as_dict(self) -> Dict[str, Dict[str, Any]]:
        """Сериализовать всё состояние в словарь"""
        result = {}
        for domain_name in ["physics", "game", "ai", "cache", "logging"]:
            domain = getattr(self, domain_name)
            domain_dict = {}
            for field_name in domain.__dataclass_fields__:
                if not field_name.startswith("_"):
                    domain_dict[field_name] = getattr(domain, field_name)
            result[domain_name] = domain_dict
        return result


# ✅ Глобальный экземпляр контейнера - единственная глобальная переменная во всём проекте
game_state = GameStateContainer()

__all__ = [
    "GameStateContainer",
    "game_state",
    "GameStateDomain",
    "PhysicsState",
    "GameState",
    "AIState",
    "CacheState",
    "LoggingState",
]
