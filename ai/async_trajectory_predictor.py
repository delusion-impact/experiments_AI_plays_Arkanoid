"""
Модуль для асинхронного предсказания траектории мяча
"""

import asyncio
import concurrent.futures
from typing import Any, List, Optional

from .game_state import GameState, Point
from .trajectory.trajectory_prediction import TrajectoryPredictor


class AsyncTrajectoryPredictor:
    """
    Асинхронная обертка над TrajectoryPredictor для выполнения расчетов
    в отдельных потоках без блокировки основного потока игры.
    """

    def __init__(
        self,
        screen_width: int = 800,
        screen_height: int = 600,
        max_workers: int = 2,
    ):
        """
        Инициализация асинхронного предиктора траектории.

        Args:
            screen_width: Ширина экрана
            screen_height: Высота экрана
            max_workers: Максимальное количество потоков для выполнения расчетов
        """
        self.trajectory_predictor = TrajectoryPredictor(
            screen_width, screen_height
        )
        self.executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_workers
        )
        self._loop: Optional[asyncio.AbstractEventLoop] = None

        # Кэш расчетов траектории
        self._cache = {}
        self._cache_ttl = 3  # кадры
        self._last_ball_state = None

    def _get_event_loop(self) -> asyncio.AbstractEventLoop:
        """Получает или создает event loop для асинхронных операций"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop

    async def predict_trajectory_async(
        self,
        game_state: GameState,
        max_points: int = 120,
        timeout: float = 0.05,
    ) -> List[Point]:
        """
        Асинхронное предсказание траектории мяча.

        Args:
            game_state: Текущее состояние игры
            max_points: Максимальное количество точек в траектории
            timeout: Максимальное время выполнения операции в секундах

        Returns:
            Список точек траектории
        """
        loop = self._get_event_loop()
        try:
            return await asyncio.wait_for(
                loop.run_in_executor(
                    self.executor,
                    self.trajectory_predictor.predict_trajectory,
                    game_state,
                    max_points,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            return []

    async def predict_paddle_intersection_async(
        self, game_state: GameState, paddle_y: float, timeout: float = 0.15
    ) -> Optional[Point]:
        """
        Асинхронное предсказание точки пересечения мяча с платформой.

        Args:
            game_state: Текущее состояние игры
            paddle_y: Y-координата платформы
            timeout: Максимальное время выполнения операции в секундах

        Returns:
            Точка пересечения или None если пересечения не будет
        """
        # Проверка кэша
        cache_key = self._get_cache_key(
            game_state, "predict_paddle_intersection", paddle_y
        )
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Если мяч не изменил состояние - не пересчитываем
        if not self._is_ball_state_changed(game_state) and self._cache:
            return next(iter(self._cache.values()), None)

        loop = self._get_event_loop()
        try:
            result = await asyncio.wait_for(
                loop.run_in_executor(
                    self.executor,
                    self.trajectory_predictor.predict_paddle_intersection,
                    game_state,
                    paddle_y,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            # Синхронный фоллбэк при таймауте
            result = self.predict_paddle_intersection_sync(
                game_state, paddle_y
            )

        # Сохраняем в кэш
        self._cache[cache_key] = result

        # Очищаем старые записи кэша
        if len(self._cache) > 10:
            self._cache = dict(list(self._cache.items())[-5:])

        return result

    async def predict_after_bounce_trajectory_async(
        self,
        game_state: GameState,
        bounce_point: Point,
        bounce_x: float,
        timeout: float = 0.04,
    ) -> List[Point]:
        """
        Асинхронное предсказание траектории мяча после отскока от платформы.

        Args:
            game_state: Текущее состояние игры
            bounce_point: Точка отскока
            bounce_x: X-координата точки отскока на платформе
            timeout: Максимальное время выполнения операции в секундах

        Returns:
            Траектория после отскока
        """
        loop = self._get_event_loop()
        try:
            return await asyncio.wait_for(
                loop.run_in_executor(
                    self.executor,
                    self.trajectory_predictor.predict_after_bounce_trajectory,
                    game_state,
                    bounce_point,
                    bounce_x,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            return []

    async def get_optimized_trajectory_async(
        self,
        game_state: GameState,
        max_relevant_points: int = 40,
        timeout: float = 0.06,
    ) -> List[Point]:
        """
        Асинхронное получение оптимизированной траектории.

        Args:
            game_state: Текущее состояние игры
            max_relevant_points: Максимальное количество релевантных точек для возврата
            timeout: Максимальное время выполнения операции в секундах

        Returns:
            Список точек траектории (оптимизированный)
        """
        loop = self._get_event_loop()
        try:
            return await asyncio.wait_for(
                loop.run_in_executor(
                    self.executor,
                    self.trajectory_predictor.get_optimized_trajectory,
                    game_state,
                    max_relevant_points,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            return []

    async def get_adaptive_trajectory_async(
        self,
        game_state: GameState,
        ball_y: float,
        paddle_y: float,
        timeout: float = 0.07,
    ) -> List[Point]:
        """
        Асинхронное получение адаптивной траектории.

        Args:
            game_state: Текущее состояние игры
            ball_y: Y-координата мяча
            paddle_y: Y-координата платформы
            timeout: Максимальное время выполнения операции в секундах

        Returns:
            Список точек траектории (адаптивный размер)
        """
        loop = self._get_event_loop()
        try:
            return await asyncio.wait_for(
                loop.run_in_executor(
                    self.executor,
                    self.trajectory_predictor.get_adaptive_trajectory,
                    game_state,
                    ball_y,
                    paddle_y,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            return []

    def predict_trajectory_sync(
        self, game_state: GameState, max_points: int = 120
    ) -> List[Point]:
        """
        Синхронное предсказание траектории (для обратной совместимости).

        Args:
            game_state: Текущее состояние игры
            max_points: Максимальное количество точек в траектории

        Returns:
            Список точек траектории
        """
        return self.trajectory_predictor.predict_trajectory(
            game_state, max_points
        )

    def predict_paddle_intersection_sync(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """
        Синхронное предсказание точки пересечения (для обратной совместимости).

        Args:
            game_state: Текущее состояние игры
            paddle_y: Y-координата платформы

        Returns:
            Точка пересечения или None если пересечения не будет
        """
        return self.trajectory_predictor.predict_paddle_intersection(
            game_state, paddle_y
        )

    def predict_after_bounce_trajectory_sync(
        self, game_state: GameState, bounce_point: Point, bounce_x: float
    ) -> List[Point]:
        """
        Синхронное предсказание траектории после отскока (для обратной совместимости).

        Args:
            game_state: Текущее состояние игры
            bounce_point: Точка отскока
            bounce_x: X-координата точки отскока на платформе

        Returns:
            Траектория после отскока
        """
        return self.trajectory_predictor.predict_after_bounce_trajectory(
            game_state, bounce_point, bounce_x
        )

    def get_optimized_trajectory_sync(
        self, game_state: GameState, max_relevant_points: int = 40
    ) -> List[Point]:
        """
        Синхронное получение оптимизированной траектории (для обратной совместимости).

        Args:
            game_state: Текущее состояние игры
            max_relevant_points: Максимальное количество релевантных точек для возврата

        Returns:
            Список точек траектории (оптимизированный)
        """
        return self.trajectory_predictor.get_optimized_trajectory(
            game_state, max_relevant_points
        )

    def get_adaptive_trajectory_sync(
        self, game_state: GameState, ball_y: float, paddle_y: float
    ) -> List[Point]:
        """
        Синхронное получение адаптивной траектории (для обратной совместимости).

        Args:
            game_state: Текущее состояние игры
            ball_y: Y-координата мяча
            paddle_y: Y-координата платформы

        Returns:
            Список точек траектории (адаптивный размер)
        """
        return self.trajectory_predictor.get_adaptive_trajectory(
            game_state, ball_y, paddle_y
        )

    def _get_cache_key(
        self, game_state: GameState, method_name: str, *args
    ) -> str:
        """Генерирует ключ кэша для расчета"""
        ball_pos = game_state.ball_position
        ball_vel = game_state.ball_velocity
        key_parts = [
            method_name,
            int(ball_pos.x),
            int(ball_pos.y),
            int(ball_vel.x),
            int(ball_vel.y),
            *[str(arg) for arg in args],
        ]
        return "_".join(map(str, key_parts))

    def _is_ball_state_changed(self, game_state: GameState) -> bool:
        """Проверяет изменилось ли состояние мяча достаточно для пересчета"""
        current_state = (
            int(game_state.ball_position.x),
            int(game_state.ball_position.y),
            int(game_state.ball_velocity.x),
            int(game_state.ball_velocity.y),
        )

        if self._last_ball_state == current_state:
            return False

        self._last_ball_state = current_state
        return True

    def clear_cache(self) -> None:
        """Очищает кэш предиктора траектории"""
        self.trajectory_predictor.clear_cache()
        self._cache.clear()
        self._last_ball_state = None

    def shutdown(self) -> None:
        """Закрывает executor и освобождает ресурсы"""
        self.executor.shutdown(wait=True)

    def __getattr__(self, name: str) -> Any:
        """
        Проксирует доступ к методам TrajectoryPredictor для обратной совместимости.
        Если метод не найден в AsyncTrajectoryPredictor, ищет его в TrajectoryPredictor.
        """
        return getattr(self.trajectory_predictor, name)
