"""
Модуль основных методов позиционирования платформы в AIPlayer.
✅ Рефакторинг: логика разделена на независимые модули:
- position_calculations.py - базовые расчёты
- ceiling_bounce_handler.py - обработка отскоков от потолка
- few_bricks_optimizer.py - точное прицеливание на последних блоках

Код соответствует стандартам: каждый модуль <= 250 строк, все функции < 50 строк.
"""

from typing import Optional

from ..ai_player_protocol import AIPlayerProtocol
from ai.positioning.position_calculations import (
    predict_landing_position,
    track_ball_position,
)
from ai.positioning.ceiling_bounce_handler import handle_ceiling_bounce
from ai.positioning.few_bricks_optimizer import (
    calculate_precise_position_for_few_bricks,
)


class PositioningMainMixin(AIPlayerProtocol):
    """
    Миксин для основных методов позиционирования платформы.
    Добавляет базовые методы расчета оптимальных позиций и предсказания траекторий.
    """

    def _predict_exact_landing_position(self) -> float:
        """
        Точное предсказание X-координаты, где мяч встретится с платформой.
        
        ✅ ИСПРАВЛЕНИЕ v5.7: использует trajectory_predictor.predict_paddle_intersection()
        с полной симуляцией кирпичей (simulate_ball_trajectory).
        
        Раньше вызывал predict_landing_position() — линейную проекцию,
        которая ИГНОРИРУЕТ КИРПИЧИ. Результат: предсказанная точка падения
        отличалась от реальной на 85+px → платформа ехала в wrong target.
        """
        if not self.current_game_state:
            return self.screen_width / 2.0

        # ✅ ИСПОЛЬЗУЕМ trajectory_predictor с полной симуляцией кирпичей
        trajectory_predictor = getattr(self, 'trajectory_predictor', None)
        if trajectory_predictor is not None:
            intersection = trajectory_predictor.predict_paddle_intersection(
                self.current_game_state,
                self.current_game_state.paddle_position.y,
            )
            if intersection is not None:
                return intersection.x

        # Fallback: линейная проекция (без кирпичей) для тестов/совместимости
        return predict_landing_position(
            game_state=self.current_game_state,
            screen_width=self.screen_width,
            ball_radius=self.config.ball.radius,
            boundary_offset=self.config.paddle.boundary_offset,
            paddle_width=self.paddle_width,
        )

    def _handle_ceiling_bounce_positioning(self) -> int:
        """
        Специальная логика для позиционирования при отскоке мяча от потолка.
        Предотвращает симметричные отскоки и зацикливание.
        """
        if not self.current_game_state:
            return self.screen_width // 2

        if (
            not hasattr(self, "config")
            or self.config is None
            or not hasattr(self.config, "paddle")
        ):
            boundary_offset = 0
        else:
            boundary_offset = getattr(self.config.paddle, "boundary_offset", 0)

        return handle_ceiling_bounce(
            game_state=self.current_game_state,
            screen_width=self.screen_width,
            paddle_width=self.paddle_width,
            boundary_offset=boundary_offset,
            brick_coordinates=getattr(self.targeting_system, "brick_coordinates", None),
        )

    def _track_ball_position(self) -> float:
        """Следим за текущей позицией мяча с небольшим упреждением."""
        if not self.current_game_state:
            return self.screen_width / 2.0

        return track_ball_position(
            game_state=self.current_game_state,
            screen_width=self.screen_width,
            ball_radius=self.config.ball.radius,
        )

    def _calculate_precise_position_for_few_bricks(
        self, landing_x: float
    ) -> Optional[float]:
        """
        Вычисляет точную позицию платформы для попадания в оставшиеся блоки (1-10 блоков).
        КРИТИЧНО: При 1 кубике использует максимально агрессивное прицеливание.
        """
        if not self.current_game_state:
            return None

        return calculate_precise_position_for_few_bricks(
            game_state=self.current_game_state,
            landing_x=landing_x,
            screen_width=self.screen_width,
            paddle_width=self.paddle_width,
            boundary_offset=self.config.paddle.boundary_offset,
            ball_radius=self.config.ball.radius,
            trajectory_predictor=self.trajectory_predictor,
        )
