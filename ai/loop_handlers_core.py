"""
Основной обработчик стратегии выхода из зацикливания.
Содержит декомпозицию _change_strategy_if_looping на подметоды.
"""

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import (
    LOOP_OFFSET_MAGNITUDE,
    LOOP_STRATEGY_CHANGE_COOLDOWN,
)


class AIPlayerLoopHandlersCoreMixin(AIPlayerProtocol):
    """Миксин основных обработчиков выхода из зацикливания."""

    def _handle_oscillation_block(self) -> None:
        """Обрабатывает осцилляционные детекторы: paddle, position, cluster, big_swing."""
        import time

        self.loop_prevention_system["last_brick_hit_time"] = time.time()
        self.loop_prevention_system["_paddle_oscillation_detected"] = False
        self.loop_prevention_system["_position_alternation_detected"] = False
        self.loop_prevention_system["_cluster_oscillation_detected"] = False
        self.loop_prevention_system["_big_swing_detected"] = False
        self.loop_prevention_system["_movement_pattern_detected"] = False
        self.loop_prevention_system["position_history"].clear()
        self.loop_prevention_system["movement_history"].clear()
        if hasattr(self, "target_tracker"):
            self.target_tracker.reset_target_position()
        screen_width = getattr(self, "screen_width", 800)
        paddle_x = (
            self.current_game_state.paddle_position.x
            if self.current_game_state
            else screen_width // 2
        )

        edge_hit_target = self._calculate_edge_hit_target()
        if edge_hit_target is not None:
            emergency_target = edge_hit_target
            offset_desc = f"EDGE_HIT={emergency_target}px"
        else:
            ball_x = (
                self.current_game_state.ball_position.x
                if self.current_game_state
                else screen_width // 2
            )
            paddle_h = getattr(self, "paddle_width", 120) // 2
            emergency_target = int(ball_x)
            emergency_target = max(
                paddle_h + 10,
                min(screen_width - paddle_h - 10, emergency_target),
            )
            offset_desc = f"BALL_X→{emergency_target}px"

        self.loop_prevention_system["emergency_loop_exit"] = True
        self.loop_prevention_system["emergency_target_position"] = (
            emergency_target
        )
        self.loop_prevention_system["emergency_hold_frames"] = 30
        self.loop_prevention_system["loop_exit_cooldown"] = 300
        self.loop_prevention_system["strategy_change_cooldown"] = 300
        if hasattr(self, "_logger"):
            self._logger.warning(
                f"[LOOP PREVENTION] ОСЦИЛЛЯЦИЯ: {offset_desc} (paddle_x={paddle_x:.0f})"
            )
        print(
            f"⚡⚡ [LOOP PREVENTION] OSCILLATION DETECTED: "
            f"emergency_target={emergency_target}px ({offset_desc})"
        )

    def _handle_confirmed_bounce_loop(self) -> None:
        """Принудительный выход, если подтверждён цикл без сбитых блоков.

        Этот паттерн (paddle↔угол/потолок) самовоспроизводится идеально, а
        цель прицела при этом может оставаться «продуктивной» по мнению
        evaluator (``has_aim=True``), из-за чего штатная подмена цели не
        срабатывает. Поэтому здесь дополнительно СБРАСЫВАЕМ прицел (меняем
        точку отскока), чтобы разорвать геометрию цикла.
        """
        import time

        self.loop_prevention_system["last_brick_hit_time"] = time.time()
        self.loop_prevention_system["_no_brick_timeout_detected"] = False
        self.loop_prevention_system["emergency_loop_exit"] = True
        self.loop_prevention_system["emergency_hold_frames"] = 60

        screen_width = getattr(self, "screen_width", 800)
        paddle_half = getattr(self, "paddle_width", 120) // 2
        target = None
        if self.current_game_state and hasattr(
            self.current_game_state, "ball_position"
        ):
            ball_x = self.current_game_state.ball_position.x
            # Сдвигаем цель на ПОЛОВИНУ платформы от мяча, чтобы сменить угол
            # отскока и выйти из геометрии цикла.
            direction = -1 if ball_x >= screen_width / 2 else 1
            target = int(ball_x + direction * paddle_half)
        if target is None:
            target = screen_width // 2

        target = max(
            paddle_half + 10, min(screen_width - paddle_half - 10, target)
        )
        self.loop_prevention_system["emergency_target_position"] = target
        self.loop_prevention_system["loop_exit_offset"] = 0
        self.loop_prevention_system["loop_exit_cooldown"] = 300
        self.loop_prevention_system["strategy_change_cooldown"] = 300

        if hasattr(self, "target_tracker"):
            self.target_tracker.reset_target_position()
        if hasattr(self, "_logger"):
            self._logger.warning(
                f"[LOOP PREVENTION] ЦИКЛ БЕЗ БЛОКОВ: "
                f"цель сдвинута на {target}px"
            )
        print(
            f"⚡⚡ [LOOP PREVENTION] BOUNCE LOOP CONFIRMED: "
            f"emergency_target={target}px"
        )

    def _handle_timeout_emergency(self) -> None:
        """Обрабатывает таймаут без сбитых блоков — emergency exit."""
        import time

        self.loop_prevention_system["last_brick_hit_time"] = time.time()
        self.loop_prevention_system["_no_brick_timeout_detected"] = False

        self.loop_prevention_system["emergency_loop_exit"] = True
        self.loop_prevention_system["emergency_hold_frames"] = 120

        emergency_target = None
        if self.current_game_state and hasattr(
            self.current_game_state, "ball_position"
        ):
            ball_x = self.current_game_state.ball_position.x
            screen_width = getattr(self, "screen_width", 800)
            paddle_half = getattr(self, "paddle_width", 120) // 2
            emergency_target = int(ball_x)
            emergency_target = max(
                paddle_half + 10,
                min(screen_width - paddle_half - 10, emergency_target),
            )

        if emergency_target is not None:
            screen_width = getattr(self, "screen_width", 800)
            emergency_target = max(
                0, min(emergency_target, screen_width - self.paddle_width)
            )
            self.loop_prevention_system["emergency_target_position"] = (
                emergency_target
            )
            self.loop_prevention_system["loop_exit_cooldown"] = 300
            self.loop_prevention_system["strategy_change_cooldown"] = 300

    def _handle_intelligent_escape(self) -> None:
        """Интеллектуальный выход из зацикливания с прицеливанием в блоки."""
        import time

        _oscillation_keys = {
            "_paddle_oscillation_detected",
            "_position_alternation_detected",
            "_cluster_oscillation_detected",
            "_big_swing_detected",
            "_movement_pattern_detected",
            "_small_osc_detected",
            "_corner_osc_detected",
        }
        for key in list(self.loop_prevention_system.keys()):
            if key.endswith("_detected") and key in _oscillation_keys:
                self.loop_prevention_system[key] = False

        self.loop_prevention_system["last_brick_hit_time"] = time.time()
        self.loop_prevention_system["_no_brick_timeout_detected"] = False
        self.loop_prevention_system["strategy_change_cooldown"] = (
            LOOP_STRATEGY_CHANGE_COOLDOWN
        )

        targeting_applied = self._try_targeting_bricks()
        if not targeting_applied:
            self._apply_fallback_offset()

        if hasattr(self, "target_tracker"):
            self.target_tracker.reset_target_position()

    def _try_targeting_bricks(self) -> bool:
        """Пытается прицелиться в оставшиеся блоки."""
        bricks_remaining = 0
        if (
            hasattr(self, "current_game_state")
            and self.current_game_state
            and hasattr(self.current_game_state, "remaining_bricks")
            and self.current_game_state.remaining_bricks
        ):
            bricks_remaining = len(self.current_game_state.remaining_bricks)

        if bricks_remaining == 0:
            return False

        try:
            landing_x = self._predict_exact_landing_position()
            ball_y = self.current_game_state.ball_position.y
            zones = {
                "separation_zone_start": self.separation_zone_tracker.separation_zone_start,
                "paddle_zone_start": self.separation_zone_tracker.paddle_zone_start,
            }
            target_position = self._calculate_target_position(
                landing_x, ball_y, zones
            )

            if target_position is not None:
                self.loop_prevention_system["loop_exit_offset"] = 0
                self.loop_prevention_system["emergency_target_position"] = int(
                    target_position
                )
                self.loop_prevention_system["loop_exit_cooldown"] = (
                    LOOP_STRATEGY_CHANGE_COOLDOWN
                )
                if hasattr(self, "target_tracker"):
                    self.target_tracker.reset_target_position()
                return True
        except Exception:
            pass

        return False

    def _apply_fallback_offset(self) -> None:
        """Применяет fallback смещение, если прицеливание не удалось."""
        import random

        ceiling_bounces = (
            self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
            if hasattr(self, "empty_bounce_tracker")
            else 0
        )

        if len(self.loop_prevention_system["position_history"]) >= 8:
            recent = self.loop_prevention_system["position_history"][-8:]
            travel_distance = max(recent) - min(recent)
            if travel_distance > 400:
                offset = (
                    LOOP_OFFSET_MAGNITUDE
                    if ceiling_bounces % 2 == 0
                    else -LOOP_OFFSET_MAGNITUDE
                )
            elif travel_distance <= 9:
                offset = (
                    LOOP_OFFSET_MAGNITUDE
                    if ceiling_bounces % 2 == 0
                    else -LOOP_OFFSET_MAGNITUDE
                )
            else:
                offset = self._calculate_ball_directed_offset()
        else:
            offset = random.choice([-120, -80, 80, 120])

        self.loop_prevention_system["loop_exit_offset"] = offset
        self.loop_prevention_system["loop_exit_cooldown"] = (
            LOOP_STRATEGY_CHANGE_COOLDOWN
        )

    def _calculate_ball_directed_offset(self) -> int:
        """Вычисляет смещение в сторону мяча."""
        import random

        if self.current_game_state and hasattr(
            self.current_game_state, "ball_position"
        ):
            ball_x = self.current_game_state.ball_position.x
            paddle_x = (
                self._get_paddle_center()
                if hasattr(self, "_get_paddle_center")
                else None
            )
            if paddle_x is not None:
                direction = 1 if ball_x > paddle_x else -1
                offset = direction * max(60, abs(int(ball_x - paddle_x)))
                offset = max(-200, min(200, offset))
                return offset

        return random.choice([-100, 100])

    def _change_strategy_if_looping(self) -> None:
        """Обрабатывает обнаружение зацикливания."""
        if self.loop_prevention_system["strategy_change_cooldown"] > 0:
            self.loop_prevention_system["strategy_change_cooldown"] -= 1
        if self.loop_prevention_system["loop_exit_cooldown"] > 0:
            self.loop_prevention_system["loop_exit_cooldown"] -= 1

        pattern_detected = self._detect_loop_pattern()
        timeout_fired = self._check_no_brick_hit_timeout()

        if not pattern_detected:
            if timeout_fired:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        "[LOOP DETECTOR] Таймер безопасности сработал без паттерн-детектора. "
                        "Стабильный дедлок — применяем emergency exit."
                    )
            else:
                return

        cooldown_active = (
            self.loop_prevention_system["strategy_change_cooldown"] > 0
        )

        oscillation_keys = [
            "_paddle_oscillation_detected",
            "_position_alternation_detected",
            "_cluster_oscillation_detected",
            "_big_swing_detected",
            "_movement_pattern_detected",
        ]
        any_oscillation = any(
            self.loop_prevention_system.get(k, False) for k in oscillation_keys
        )

        if any_oscillation:
            emergency_enabled = True
            try:
                emergency_enabled = self._get_setting(
                    "emergency_loop_exit_enabled"
                )
            except Exception:
                pass
            self._handle_oscillation_block()
            if not emergency_enabled:
                print(
                    "  → ДЕЙСТВИЕ ЗАБЛОКИРОВАНО: emergency_loop_exit_enabled=false"
                )
            return

        # Цикл без сбитых блоков (paddle↔угол/потолок): цель могла оставаться
        # «продуктивной» для evaluator, поэтому обрабатываем ДО общей ветки
        # emergency и принудительно меняем точку отскока. Один раз за цикл —
        # далее держим аварийную цель через emergency_hold_frames, чтобы не
        # пересчитывать её каждый кадр по движущемуся мячу.
        if self.loop_prevention_system.get(
            "_bounce_without_brick_detected", False
        ):
            emergency_enabled = True
            try:
                emergency_enabled = self._get_setting(
                    "emergency_loop_exit_enabled"
                )
            except Exception:
                pass
            if emergency_enabled and not cooldown_active:
                self._handle_confirmed_bounce_loop()
            elif not emergency_enabled:
                self.loop_prevention_system[
                    "_bounce_without_brick_detected"
                ] = False
            return

        is_emergency_eligible = self.loop_prevention_system[
            "loop_exit_cooldown"
        ] <= 0 and self._get_setting("emergency_loop_exit_enabled")
        if is_emergency_eligible and timeout_fired:
            self._handle_timeout_emergency()
            return

        if cooldown_active:
            return

        self._handle_intelligent_escape()
