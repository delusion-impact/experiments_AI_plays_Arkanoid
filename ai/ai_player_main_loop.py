"""
Main game-loop methods for AIPlayer — apply movement, on_ball_lost,
optimal paddle position, paddle speed, logging.
"""

from typing import Any, Dict, Optional

from .ai_player_protocol import AIPlayerProtocol


class AIPlayerMainLoopMixin(AIPlayerProtocol):
    """Mixin with main game-loop methods for AIPlayer."""

    def _log_paddle_movement(
        self,
        from_x: float,
        to_x: float,
        reason: str,
        confidence: float = 1.0,
    ) -> None:
        if hasattr(self, "performance_logger"):
            self.performance_logger.log_paddle_movement(
                int(from_x), int(to_x), reason, confidence
            )

    def _apply_movement_strategy(
        self, current_x: int, optimal_x: int, paddle_speed: int
    ) -> int:
        import time

        start_time_monitor = (
            time.time() if self.performance_monitor else None
        )

        try:
            result = self._apply_movement_strategy_part1(
                current_x, optimal_x, paddle_speed
            )
            if result is not None:
                return result

            if not self.current_game_state:
                return self._fallback_movement(current_x)

            ball_y = (
                self.current_game_state.ball_position.y
                if self.current_game_state
                else 0
            )
            ball_vel_y = (
                self.current_game_state.ball_velocity.y
                if (
                    self.current_game_state
                    and hasattr(
                        self.current_game_state, "ball_velocity"
                    )
                )
                else 0
            )
            separation_zone_start = (
                self.separation_zone_tracker.separation_zone_start
            )
            paddle_zone_start = (
                self.separation_zone_tracker.paddle_zone_start
            )
            paddle_y = (
                self.current_game_state.paddle_position.y
                if self.current_game_state
                else paddle_zone_start
            )
            ball_lost = ball_y > paddle_y
            in_separation_zone = (
                separation_zone_start <= ball_y < paddle_y
                and ball_vel_y > 0
            )

            result = self._apply_movement_strategy_part2(
                current_x,
                optimal_x,
                paddle_speed,
                ball_y,
                ball_vel_y,
                separation_zone_start,
                paddle_zone_start,
                paddle_y,
                ball_lost,
                in_separation_zone,
                start_time_monitor,
            )
            if result is not None:
                return result

            return self._apply_movement_strategy_part3(
                current_x,
                optimal_x,
                paddle_speed,
                ball_lost,
                start_time_monitor,
            )

        except (AttributeError, TypeError) as e:
            self._logger.error(
                f"Ошибка типов при движении платформы: {e}",
                exc_info=True,
            )
            return self._fallback_movement(current_x)
        except Exception as e:
            from .exceptions import InvalidStateError, PredictionError

            if isinstance(
                e, (InvalidStateError, PredictionError)
            ):
                self._logger.error(
                    f"Ошибка при движении платформы: {e}",
                    exc_info=True,
                )
                return self._fallback_movement(current_x)
            raise

    def on_ball_lost(self) -> None:
        self.loop_prevention_system["emergency_loop_exit"] = False
        self.loop_prevention_system["emergency_target_position"] = None
        self.loop_prevention_system["_emergency_exit_logged"] = False
        self._emergency_log_guard = False

        exit_count = self.loop_prevention_system.get(
            "emergency_exit_count", 0
        )
        if exit_count > 0:
            strategy_idx = self.loop_prevention_system.get(
                "current_strategy_index", 0
            )
            strategies = self.loop_prevention_system.get(
                "alternative_strategies", []
            )
            if strategies:
                new_idx = (strategy_idx + 1) % len(strategies)
                self.loop_prevention_system[
                    "current_strategy_index"
                ] = new_idx
                self._logger.info(
                    "[OSCILLATION FIX] Emergency exit "
                    f"#{exit_count}: переключаем стратегию "
                    f"с {strategy_idx} на {new_idx} "
                    f"({strategies[new_idx]}) "
                    "для следующей жизни"
                )

        if (
            hasattr(self, "reaction_time_tracker")
            and self.reaction_time_tracker is not None
        ):
            self.reaction_time_tracker.on_ball_lost()

        current_paddle_mult = self.training_parameters.get(
            "paddle_speed_multiplier", 2.0
        )
        min_paddle_mult = 1.5

        if current_paddle_mult > min_paddle_mult:
            new_mult = max(
                min_paddle_mult, current_paddle_mult - 0.1
            )
            self.training_parameters[
                "paddle_speed_multiplier"
            ] = new_mult
            self._logger.info(
                "[PADDLE SPEED] Скорость платформы уменьшена: "
                f"{current_paddle_mult:.2f} -> {new_mult:.2f}"
            )

    def get_optimal_paddle_position(self) -> float:
        if not self.current_game_state:
            return self.screen_width / 2.0

        game_state = self.current_game_state
        ball_y = game_state.ball_position.y
        vel_y = game_state.ball_velocity.y

        zones = {
            "separation_zone_start":
                self.separation_zone_tracker.separation_zone_start,
            "paddle_zone_start":
                self.separation_zone_tracker.paddle_zone_start,
        }

        landing_x = self._predict_exact_landing_position()

        if ball_y < 50 and vel_y > 0:
            ceiling_bounces = self.empty_bounce_tracker.get(
                "ceiling_bounces", 0
            )
            precision_priority = (
                self.config.precision_priority_threshold
            )
            bricks_count = (
                len(
                    self.current_game_state.remaining_bricks
                )
                if self.current_game_state
                else 0
            )
            if (
                ceiling_bounces >= 2
                or bricks_count <= precision_priority
            ):
                return self._calculate_target_position(
                    landing_x, ball_y, zones
                )
            return self._handle_ceiling_bounce_positioning()

        return self._calculate_target_position(
            landing_x, ball_y, zones
        )

    def get_adjusted_paddle_speed(self, base_speed: int) -> int:
        multiplier = self.get_optimal_paddle_speed_multiplier()
        return int(max(1, base_speed * multiplier))
