"""
Детекторы траекторий для системы предотвращения зацикливания.
"""

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import (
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
