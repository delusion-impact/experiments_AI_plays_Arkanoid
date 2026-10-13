"""
Детекторы траекторий для системы предотвращения зацикливания.
"""

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import (
    LOOP_BOUNCE_HISTORY_SIZE,
    LOOP_BOUNCE_MIN_REPEATS,
    LOOP_BOUNCE_X_TOLERANCE,
    LOOP_DETECTION_MIN_HISTORY,
    LOOP_DISTANCE_THRESHOLD,
    LOOP_MIN_CEILING_BOUNCES,
    LOOP_VERTICAL_GRACE_FRAMES,
    LOOP_VERTICAL_TOLERANCE,
    LOOP_VERTICAL_VELOCITY_THRESHOLD,
    LOOP_Y_POSITION_MIN_HISTORY,
    LOOP_Y_VARIANCE_THRESHOLD,
)


class AIPlayerLoopDetectorsTrajectoryMixin(AIPlayerProtocol):
    """Миксин детекторов зацикливания по траектории мяча."""

    def _check_bounce_without_brick(self) -> bool:
        """Детектор геометрического цикла мяча без сбитых блоков.

        Ловит паттерн «платформа → угол/потолок → та же точка платформы»:
        несколько подряд пустых отскоков от платформы из почти одной и той же
        точки, при неизменном числе блоков. Именно такой цикл (paddle↔потолок)
        не виден позиционным детекторам (платформа почти стоит) и потолочному
        детектору, если тот не накопил счётчик.

        В отличие от прочих детекторов этот ставит флаг НАПРЯМУЮ (без
        ``was_detected``-гистерезиса), чтобы он сам сбрасывался, как только
        цикл разорван (сбит блок или изменилась точка отскока).
        """
        if not self._get_setting("loop_detector_bounce_without_brick"):
            self.loop_prevention_system["_bounce_without_brick_detected"] = (
                False
            )
            return False

        tracker = getattr(self, "empty_bounce_tracker", None)
        if not isinstance(tracker, dict):
            return False

        history = tracker.get("bounce_history") or []
        if len(history) < LOOP_BOUNCE_MIN_REPEATS:
            self.loop_prevention_system["_bounce_without_brick_detected"] = (
                False
            )
            return False

        recent = history[-LOOP_BOUNCE_HISTORY_SIZE:]
        positions = [
            h.get("position") for h in recent if h.get("position") is not None
        ]
        bricks = [
            h.get("bricks_remaining")
            for h in recent
            if h.get("bricks_remaining") is not None
        ]
        if len(positions) < LOOP_BOUNCE_MIN_REPEATS:
            self.loop_prevention_system["_bounce_without_brick_detected"] = (
                False
            )
            return False

        # Любое изменение числа блоков за окно => блок был сбит, это не цикл.
        if bricks and max(bricks) != min(bricks):
            self.loop_prevention_system["_bounce_without_brick_detected"] = (
                False
            )
            return False

        # Все пустые отскоки должны быть из почти одной точки платформы.
        spread = max(positions) - min(positions)
        detected = (
            spread <= LOOP_BOUNCE_X_TOLERANCE
            and len(positions) >= LOOP_BOUNCE_MIN_REPEATS
        )

        was_detected = self.loop_prevention_system.get(
            "_bounce_without_brick_detected", False
        )
        self.loop_prevention_system["_bounce_without_brick_detected"] = (
            detected
        )

        if detected and not was_detected:
            if hasattr(self, "_logger"):
                self._logger.warning(
                    f"[LOOP DETECTOR] ЦИКЛ БЕЗ СБИТЫХ БЛОКОВ! "
                    f"Пустых отскоков={len(positions)}, "
                    f"x={min(positions):.0f}..{max(positions):.0f} "
                    f"(разброс={spread:.0f}px), "
                    f"блоков={bricks[0] if bricks else '?'}"
                )
            print(
                f"⚡ [LOOP DETECTOR] BOUNCE WITHOUT BRICK: "
                f"{len(positions)} empty bounces around x={positions[-1]:.0f}"
            )

        return detected

    def _check_vertical_trajectories(self) -> bool:
        if not self._get_setting("loop_detector_vertical_trajectories"):
            return False

        trajectory_history = self.loop_prevention_system["trajectory_history"]

        if (
            len(trajectory_history) < LOOP_DETECTION_MIN_HISTORY
            or not self.current_game_state
        ):
            return False

        if len(trajectory_history) < LOOP_VERTICAL_GRACE_FRAMES:
            return False

        recent_trajectories = trajectory_history[-LOOP_DETECTION_MIN_HISTORY:]
        vertical_count = 0

        ball_vel_x = None
        if hasattr(self.current_game_state, "ball_velocity"):
            ball_vel_x = self.current_game_state.ball_velocity.x

        for i in range(1, len(recent_trajectories)):
            prev_x = recent_trajectories[i - 1].get("ball_x")
            curr_x = recent_trajectories[i].get("ball_x")
            if prev_x is None or curr_x is None:
                continue

            x_diff = abs(curr_x - prev_x)

            is_vertical = x_diff < LOOP_VERTICAL_TOLERANCE

            if ball_vel_x is not None:
                is_vertical = (
                    is_vertical
                    and abs(ball_vel_x) < LOOP_VERTICAL_VELOCITY_THRESHOLD
                )

            if is_vertical:
                vertical_count += 1

        detected = vertical_count >= LOOP_DETECTION_MIN_HISTORY - 1
        if detected:
            was_detected = self.loop_prevention_system.get(
                "_vertical_traj_detected", False
            )
            if not was_detected:
                threshold = LOOP_DETECTION_MIN_HISTORY - 1
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] ВЕРТИКАЛЬНЫЕ ТРАЕКТОРИИ! "
                        f"Вертикальных={vertical_count}/{threshold}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] VERTICAL TRAJECTORIES: "
                    f"{vertical_count}/{threshold}"
                )
            self.loop_prevention_system["_vertical_traj_detected"] = True
        return detected

    def _check_ceiling_bounces(self) -> bool:
        if not self._get_setting("loop_detector_ceiling_bounces"):
            return False

        if not hasattr(self, "empty_bounce_tracker"):
            return False
        ceiling_bounces = (
            self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
        )
        detected = ceiling_bounces >= LOOP_MIN_CEILING_BOUNCES
        if detected:
            was_detected = self.loop_prevention_system.get(
                "_ceiling_bounce_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] ОТСКОКИ ОТ ПОТОЛКА! "
                        f"Счётчик={ceiling_bounces}, порог={LOOP_MIN_CEILING_BOUNCES}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] CEILING BOUNCES: "
                    f"{ceiling_bounces} >= {LOOP_MIN_CEILING_BOUNCES}"
                )
            self.loop_prevention_system["_ceiling_bounce_detected"] = True
        return detected

    def _check_vertical_bounce_loop(self) -> bool:
        if not self._get_setting("loop_detector_vertical_bounce_loop"):
            return False

        trajectory_history = self.loop_prevention_system["trajectory_history"]

        if len(trajectory_history) < 8:
            return False

        recent_positions = trajectory_history[-8:]

        min_x = min(pos.get("ball_x", 0) for pos in recent_positions)
        max_x = max(pos.get("ball_x", 0) for pos in recent_positions)
        horizontal_deviation = max_x - min_x

        detected = False
        if horizontal_deviation < 5:
            ball_y = self.current_game_state.ball_position.y
            paddle_y = self.current_game_state.paddle_position.y
            if 50 < ball_y < paddle_y - 100:
                detected = True

        if detected:
            was_detected = self.loop_prevention_system.get(
                "_vertical_bounce_loop_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] ВЕРТИКАЛЬНЫЙ ЦИКЛ! "
                        f"Отклонение X={horizontal_deviation:.0f}px"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] VERTICAL BOUNCE LOOP: "
                    f"X deviation={horizontal_deviation:.0f}px"
                )
            self.loop_prevention_system["_vertical_bounce_loop_detected"] = (
                True
            )

        return detected

    def _check_y_position_loop(self) -> bool:
        if not self._get_setting("loop_detector_y_position_loop"):
            return False

        trajectory_history = self.loop_prevention_system["trajectory_history"]

        if (
            len(trajectory_history) < LOOP_Y_POSITION_MIN_HISTORY
            or not self.current_game_state
        ):
            return False

        recent_y_positions = [
            t.get("ball_y", 0)
            for t in trajectory_history[-LOOP_Y_POSITION_MIN_HISTORY:]
        ]
        if not recent_y_positions:
            return False

        y_variance = max(recent_y_positions) - min(recent_y_positions)
        ball_y = self.current_game_state.ball_position.y
        paddle_y = self.current_game_state.paddle_position.y
        ceiling_bounces = (
            self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
            if hasattr(self, "empty_bounce_tracker")
            else 0
        )

        detected = (
            y_variance < LOOP_Y_VARIANCE_THRESHOLD
            and ball_y < paddle_y - LOOP_DISTANCE_THRESHOLD
            and ceiling_bounces >= 1
        )
        if detected:
            was_detected = self.loop_prevention_system.get(
                "_y_position_loop_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] Y-ПОЗИЦИЯ ЗАЦИКЛЕНА! "
                        f"Вариация Y={y_variance:.0f}px, отскоков от потолка={ceiling_bounces}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] Y POSITION LOOP: "
                    f"Y variance={y_variance:.0f}px ceiling_bounces={ceiling_bounces}"
                )
            self.loop_prevention_system["_y_position_loop_detected"] = True
        return detected
