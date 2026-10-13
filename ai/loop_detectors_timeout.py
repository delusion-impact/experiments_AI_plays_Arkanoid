"""
Детектор таймаута без сбитых блоков и основной метод обнаружения паттернов.
"""

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import (
    LOOP_NO_BRICK_HIT_MAX_TIMEOUT_SEC,
    LOOP_NO_BRICK_HIT_MIN_TIMEOUT_SEC,
)


class AIPlayerLoopDetectorsTimeoutMixin(AIPlayerProtocol):
    """Миксин детектора таймаута без сбитых блоков."""

    def _check_no_brick_hit_timeout(self) -> bool:
        if not self._get_setting("loop_detector_no_brick_hit_timeout"):
            return False

        import time

        current_time = time.time()

        current_bricks_count = (
            len(self.current_game_state.remaining_bricks)
            if self.current_game_state
            else 0
        )

        if (
            current_bricks_count
            != self.loop_prevention_system["last_brick_count"]
        ):
            old_brick_count = self.loop_prevention_system["last_brick_count"]

            if current_bricks_count < old_brick_count:
                self.loop_prevention_system["last_brick_hit_time"] = (
                    current_time
                )
                self.loop_prevention_system["_no_brick_timeout_detected"] = (
                    False
                )
                self.loop_prevention_system["strategy_change_cooldown"] = 0
                self.loop_prevention_system["loop_exit_cooldown"] = 0
                self.loop_prevention_system["loop_exit_offset"] = 0
                self.loop_prevention_system["movement_history"].clear()
                self.loop_prevention_system["trajectory_history"].clear()
                self.loop_prevention_system["emergency_loop_exit"] = False
                self.loop_prevention_system["emergency_target_position"] = None
                self.loop_prevention_system["emergency_exit_count"] = 0
                self.loop_prevention_system["emergency_hold_frames"] = 120
                self.loop_prevention_system["emergency_hold_timer"] = 0

            else:
                self.loop_prevention_system["last_brick_hit_time"] = (
                    current_time
                )
                self.loop_prevention_system["_no_brick_timeout_detected"] = (
                    False
                )
                self.loop_prevention_system["strategy_change_cooldown"] = 0
                self.loop_prevention_system["loop_exit_cooldown"] = 0
                self.loop_prevention_system["loop_exit_offset"] = 0
                self.loop_prevention_system["movement_history"].clear()
                self.loop_prevention_system["position_history"].clear()
                self.loop_prevention_system["trajectory_history"].clear()
                self.loop_prevention_system["emergency_loop_exit"] = False
                self.loop_prevention_system["emergency_target_position"] = None
                self.loop_prevention_system["emergency_exit_count"] = 0
                self.loop_prevention_system["emergency_hold_frames"] = 120
                self.loop_prevention_system["emergency_hold_timer"] = 0
                if hasattr(self, "target_tracker"):
                    self.target_tracker.reset_target_position()
                    center = getattr(self, "screen_width", 800) // 2
                    self.target_tracker.set_target_position(
                        center, "level_restart"
                    )

                for key in list(self.loop_prevention_system.keys()):
                    if key.endswith("_detected"):
                        self.loop_prevention_system[key] = False

                if hasattr(self, "_logger"):
                    self._logger.info(
                        f"[LOOP PREVENTION] Загружен новый уровень. Полный сброс системы защиты. "
                        f"Количество блоков: {old_brick_count} → {current_bricks_count}"
                    )

            self.loop_prevention_system["last_brick_count"] = (
                current_bricks_count
            )

        time_since_last_hit = (
            current_time - self.loop_prevention_system["last_brick_hit_time"]
        )

        ball_vel_y = (
            abs(self.current_game_state.ball_velocity.y)
            if (
                self.current_game_state
                and hasattr(self.current_game_state, "ball_velocity")
            )
            else 10.0
        )

        adaptive_timeout = 60.0 / max(ball_vel_y, 4.0)

        bricks_remaining = (
            len(self.current_game_state.remaining_bricks)
            if (
                self.current_game_state
                and self.current_game_state.remaining_bricks
            )
            else 5
        )
        total_bricks = max(5, bricks_remaining)
        brick_factor = (
            0.7 + 0.6 * max(0, total_bricks - bricks_remaining) / total_bricks
        )
        adaptive_timeout *= brick_factor

        adaptive_timeout = max(
            LOOP_NO_BRICK_HIT_MIN_TIMEOUT_SEC,
            min(LOOP_NO_BRICK_HIT_MAX_TIMEOUT_SEC, adaptive_timeout),
        )

        if (
            time_since_last_hit > 3.0
            and bricks_remaining > 0
            and self.current_game_state
        ):
            # ⚠️ ВАЖНО: НЕ сбрасываем last_brick_hit_time — иначе часы
            # обнуляются каждые 3с, а `detected` ниже требует
            # adaptive_timeout (до 15с), и таймаут-страховка
            # «мяч не бьёт блоки» НИКОГДА не срабатывает
            # (баг: в цикле paddle↔потолок детекторы молчали).
            # Вместо сброса — отдельный троттл для предупреждения.
            last_warn = self.loop_prevention_system.get(
                "_pretimeout_warn_time", 0.0
            )
            if current_time - last_warn >= 3.0:
                self.loop_prevention_system["_pretimeout_warn_time"] = (
                    current_time
                )
                self.loop_prevention_system["emergency_hold_timer"] = 20
                self.loop_prevention_system["emergency_loop_exit"] = False
                self.loop_prevention_system["emergency_target_position"] = None
                if hasattr(self, "_logger"):
                    self._logger.info(
                        f"[PRE-TIMEOUT HOLD] Мяч не бьёт блоки {time_since_last_hit:.0f}с "
                        f"(blocks={bricks_remaining}). Paddle следует за мячом. "
                        f"hold=20 кадров."
                    )

        detected = time_since_last_hit > adaptive_timeout

        was_detected = self.loop_prevention_system.get(
            "_no_brick_timeout_detected", False
        )
        if detected and not was_detected:
            if hasattr(self, "_logger"):
                self._logger.debug(
                    f"[LOOP DETECTOR] Адаптивный таймер: {time_since_last_hit:.1f}с без сбитых блоков, "
                    f"ball_vel_y={ball_vel_y:.1f}, таймаут={adaptive_timeout:.1f}с."
                )
            print(
                f"⚡ [LOOP DETECTOR] NO BRICK HIT TIMEOUT: "
                f"{time_since_last_hit:.1f}s > {adaptive_timeout:.1f}s"
            )
        self.loop_prevention_system["_no_brick_timeout_detected"] = detected

        return detected

    def _detect_loop_pattern(self) -> bool:
        if self._check_corner_oscillator():
            return True

        if self._check_small_oscillations():
            return True

        if self._check_paddle_oscillation():
            return True

        if self._check_position_alternation():
            return True

        if self._check_cluster_oscillation():
            return True

        if self._check_movement_loop():
            return True

        if self._check_vertical_trajectories():
            return True

        if self._check_ceiling_bounces():
            return True

        if self._check_bounce_without_brick():
            return True

        if self._check_y_position_loop():
            return True

        if self._check_vertical_bounce_loop():
            return True

        return False
