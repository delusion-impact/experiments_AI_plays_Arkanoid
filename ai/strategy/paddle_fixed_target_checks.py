"""
Checks mixin for _handle_fixed_target — early-return / guard methods.
"""

from typing import Optional

from .paddle_constants import *


class PaddleFixedTargetChecksMixin:
    """Mixin with early-return checks for _handle_fixed_target."""

    def _process_edge_hit_target(
        self, current_x: int
    ) -> Optional[int]:
        edge_hit_target = self.loop_prevention_system.get("edge_hit_target")
        if edge_hit_target is None:
            return None
        distance = abs(edge_hit_target - current_x)
        if distance <= 3:
            self._logger.debug(
                f"[EDGE HIT #19] Достигнут edge_hit_target="
                f"{edge_hit_target}, "
                f"ждём удар мяча. current_x={current_x}"
            )
            return 0
        movement = 1 if edge_hit_target > current_x else -1
        self._logger.debug(
            f"[EDGE HIT #19] Движение к edge_hit_target="
            f"{edge_hit_target}: "
            f"dist={distance:.0f} dir={movement}"
        )
        return self._validate_movement(movement)

    def _update_cooldowns(self) -> None:
        anti_stuck_cd = self.loop_prevention_system.get(
            "_anti_stuck_cooldown", 0
        )
        if anti_stuck_cd > 0:
            self.loop_prevention_system["_anti_stuck_cooldown"] = (
                anti_stuck_cd - 1
            )

    def _check_emergency_exit_active(
        self, current_x: int, anti_stuck_cd: int
    ) -> Optional[int]:
        emergency_loop_exit = self.loop_prevention_system.get(
            "emergency_loop_exit", False
        )
        emergency_enabled = True
        if hasattr(self, "_get_setting"):
            emergency_enabled = self._get_setting(
                "emergency_loop_exit_enabled"
            )
        if emergency_loop_exit and emergency_enabled and anti_stuck_cd == 0:
            return self._process_emergency_exit(current_x)
        return None

    def _handle_ball_lost_state(self, ball_y: float) -> bool:
        if not self.target_tracker.is_target_set():
            return True
        if not self.current_game_state:
            return True
        paddle_y = self.current_game_state.paddle_position.y
        if ball_y > paddle_y:
            return True
        return False

    def _check_ball_past_target(
        self,
        current_vel_x: float,
        ball_x: float,
        distance_to_paddle_y: float,
        time_to_paddle: float,
    ) -> None:
        if (
            self.target_tracker.is_target_set()
            and distance_to_paddle_y > 50
            and time_to_paddle > 2
        ):
            _tgt = self.target_tracker.get_target_position()
            if _tgt is not None:
                ball_past = (
                    current_vel_x > 0 and ball_x > _tgt + 30
                ) or (
                    current_vel_x < 0 and ball_x < _tgt - 30
                )
                if ball_past:
                    self._logger.warning(
                        f"[ANTI-STUCK] ball_x={ball_x:.0f} "
                        f"vel_x={current_vel_x:.1f} target={_tgt:.0f}. "
                        f"Сброс."
                    )
                    self.target_tracker.reset_target_position()
                    self.loop_prevention_system[
                        "_anti_stuck_cooldown"
                    ] = 5

    def _handle_target_freeze(
        self, time_to_paddle: float
    ) -> bool:
        target_frozen = (
            time_to_paddle != float("inf")
            and 0 < time_to_paddle < 5
            and self.target_tracker.is_target_set()
        )
        if target_frozen:
            self._logger.debug(
                f"[FIXED TARGET FREEZE] time_to_paddle="
                f"{time_to_paddle:.1f} < 5, "
                f"ЗАМОРОЖЕНА цель="
                f"{self.target_tracker.get_target_position():.0f}."
                f"Сброс цели заблокирован до удара мяча."
            )
        return target_frozen

    def _process_wall_check_right(
        self,
        current_x: int,
        current_vel_x: float,
        ball_x: float,
        ball_radius: float,
        time_to_paddle: float,
    ) -> bool:
        """Returns True if wall check triggered (orchestrator should return
        None)."""
        WALL_BOUNCE_THRESHOLD = 3.5
        wall_debounce_key = "_wall_check_debounce_right"
        wall_debounce = self.loop_prevention_system.get(
            wall_debounce_key, 0
        )
        if wall_debounce > 0:
            self.loop_prevention_system[wall_debounce_key] = (
                wall_debounce - 1
            )
            return False
        distance_to_right_wall = (
            self.screen_width - ball_radius - ball_x
        )
        if distance_to_right_wall > 0:
            time_to_right_wall = (
                distance_to_right_wall / current_vel_x
                if current_vel_x > 0
                else float("inf")
            )
            if (
                0 < time_to_right_wall < WALL_BOUNCE_THRESHOLD
                and time_to_right_wall < time_to_paddle
            ):
                self.loop_prevention_system[
                    wall_debounce_key
                ] = 5
                self._logger.debug(
                    f"[FIXED TARGET WALL CHECK] "
                    f"Мяч очень близко к правой стене! "
                    f"time_to_wall={time_to_right_wall:.1f} < "
                    f"{WALL_BOUNCE_THRESHOLD}, "
                    f"сбрасываем цель для пересчета (wall debounce 5)"
                )
                self.separation_zone_tracker.last_reset_reason = (
                    "wall_proximity"
                )
                self.target_tracker.reset_target_position()
                self.target_tracker.update_saved_velocity(
                    current_vel_x
                )
                return True
        return False

    def _process_wall_check_left(
        self,
        current_x: int,
        current_vel_x: float,
        ball_x: float,
        ball_radius: float,
        time_to_paddle: float,
    ) -> bool:
        """Returns True if wall check triggered (orchestrator should return
        None)."""
        WALL_BOUNCE_THRESHOLD = 3.5
        wall_debounce_key = "_wall_check_debounce_left"
        wall_debounce = self.loop_prevention_system.get(
            wall_debounce_key, 0
        )
        if wall_debounce > 0:
            self.loop_prevention_system[wall_debounce_key] = (
                wall_debounce - 1
            )
            return False
        distance_to_left_wall = ball_x - ball_radius
        if distance_to_left_wall > 0:
            time_to_left_wall = (
                distance_to_left_wall / abs(current_vel_x)
                if current_vel_x < 0
                else float("inf")
            )
            if (
                0 < time_to_left_wall < WALL_BOUNCE_THRESHOLD
                and time_to_left_wall < time_to_paddle
            ):
                self.loop_prevention_system[
                    wall_debounce_key
                ] = 5
                self._logger.debug(
                    f"[FIXED TARGET WALL CHECK] "
                    f"Мяч очень близко к левой стене! "
                    f"time_to_left_wall={time_to_left_wall:.1f} < "
                    f"{WALL_BOUNCE_THRESHOLD}, "
                    f"сбрасываем цель для пересчета (wall debounce 5)"
                )
                self.separation_zone_tracker.last_reset_reason = (
                    "wall_proximity"
                )
                self.target_tracker.update_saved_velocity(
                    current_vel_x
                )
                return True
        return False
