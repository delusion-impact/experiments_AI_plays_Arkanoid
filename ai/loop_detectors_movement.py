"""
Детекторы движения для системы предотвращения зацикливания.
"""

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import (
    LOOP_CORNER_OSC_AMPLITUDE_MAX,
    LOOP_CORNER_OSC_AMPLITUDE_MIN,
    LOOP_CORNER_OSC_MIN_HISTORY,
    LOOP_CORNER_OSC_MIN_REPEATS,
    LOOP_SMALL_OSC_AMPLITUDE_MAX,
    LOOP_SMALL_OSC_AMPLITUDE_MIN,
    LOOP_SMALL_OSC_DIRECTION_CHANGES,
    LOOP_SMALL_OSC_MIN_HISTORY,
)


class AIPlayerLoopDetectorsMovementMixin(AIPlayerProtocol):
    """Миксин детекторов зацикливания по движению."""

    def _check_movement_loop(self) -> bool:
        big_swing_enabled = self._get_setting("loop_detector_big_swing")
        pattern_enabled = self._get_setting("loop_detector_movement_pattern")

        if not big_swing_enabled and not pattern_enabled:
            return False

        history = self.loop_prevention_system["movement_history"]
        threshold = self.loop_prevention_system["loop_detection_threshold"]
        position_history = self.loop_prevention_system["position_history"]

        if len(history) < threshold * 2:
            return False

        if len(position_history) >= 14:
            recent = position_history[-14:]
            unique = sorted(set(recent))
            if len(unique) >= 2:
                top2 = sorted(
                    unique, key=lambda p: recent.count(p), reverse=True
                )[:2]
                a, b = top2[0], top2[1]
                travel_distance = abs(b - a)

                if travel_distance > 50:
                    proximity = max(15, int(travel_distance * 0.15))
                    a_visits = sum(1 for p in recent if abs(p - a) < proximity)
                    b_visits = sum(1 for p in recent if abs(p - b) < proximity)

                    if a_visits >= 3 and b_visits >= 3:
                        alternations = 0
                        prev_in_a = None
                        for p in recent:
                            in_a = abs(p - a) < proximity
                            in_b = abs(p - b) < proximity
                            if in_a or in_b:
                                in_a_flag = in_a
                                if (
                                    prev_in_a is not None
                                    and in_a_flag != prev_in_a
                                ):
                                    alternations += 1
                                prev_in_a = in_a_flag

                        if alternations >= 2:
                            was_detected = self.loop_prevention_system.get(
                                "_big_swing_detected", False
                            )
                            if not was_detected:
                                if hasattr(self, "_logger"):
                                    self._logger.warning(
                                        f"[LOOP DETECTOR] ОБНАРУЖЕН БОЛЬШОЙ ЦИКЛ РАСКАЧИВАНИЯ! "
                                        f"Позиции: {a:.0f}↔{b:.0f} ({a_visits}+{b_visits}/{len(recent)}), "
                                        f"дистанция={travel_distance:.0f}px, "
                                        f"альтернаций={alternations}"
                                    )
                                print(
                                    f"⚡ [LOOP DETECTOR] BIG SWING: {a:.0f}↔{b:.0f} "
                                    f"(dist={travel_distance:.0f}px, alt={alternations})"
                                )
                            self.loop_prevention_system[
                                "_big_swing_detected"
                            ] = True
                            return True

        changes = 0
        last_nonzero_movement = None

        for movement in history:
            if movement == 0:
                continue
            if (
                last_nonzero_movement is not None
                and movement != last_nonzero_movement
            ):
                changes += 1
            last_nonzero_movement = movement

        detected = changes >= threshold * 2

        if detected:
            was_detected = self.loop_prevention_system.get(
                "_movement_pattern_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] ОБНАРУЖЕН ЦИКЛ ДВИЖЕНИЙ! "
                        f"Смен направления={changes}, threshold={threshold}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] MOVEMENT PATTERN: "
                    f"{changes} direction changes (threshold={threshold})"
                )
            self.loop_prevention_system["_movement_pattern_detected"] = True

        return detected

    def _check_small_oscillations(self) -> bool:
        if not self._get_setting("loop_detector_small_oscillations"):
            return False

        position_history = self.loop_prevention_system["position_history"]

        if len(position_history) < LOOP_SMALL_OSC_MIN_HISTORY:
            return False

        recent = position_history[-LOOP_SMALL_OSC_MIN_HISTORY:]
        min_pos = min(recent)
        max_pos = max(recent)
        amplitude = max_pos - min_pos

        if not (
            LOOP_SMALL_OSC_AMPLITUDE_MIN
            <= amplitude
            <= LOOP_SMALL_OSC_AMPLITUDE_MAX
        ):
            return False

        direction_changes = 0
        prev_delta = None

        for i in range(1, len(recent)):
            delta = recent[i] - recent[i - 1]
            if delta == 0:
                continue

            current_dir = 1 if delta > 0 else -1
            if prev_delta is not None and current_dir != prev_delta:
                direction_changes += 1
            prev_delta = current_dir

        detected = direction_changes >= LOOP_SMALL_OSC_DIRECTION_CHANGES

        if detected:
            was_detected = self.loop_prevention_system.get(
                "_small_osc_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] МЕЛКИЕ ОСЦИЛЛЯЦИИ! "
                        f"Амплитуда={amplitude}px, смен направления={direction_changes}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] SMALL OSCILLATION: "
                    f"amplitude={amplitude}px, changes={direction_changes}"
                )
            self.loop_prevention_system["_small_osc_detected"] = True

        return detected

    def _check_corner_oscillator(self) -> bool:
        if not self._get_setting("loop_detector_corner_oscillator"):
            return False

        position_history = self.loop_prevention_system["position_history"]

        if len(position_history) < LOOP_CORNER_OSC_MIN_HISTORY:
            return False

        recent = position_history[-LOOP_CORNER_OSC_MIN_HISTORY:]
        min_pos = min(recent)
        max_pos = max(recent)
        amplitude = max_pos - min_pos

        direction_changes = 0
        prev_dir = None

        for i in range(1, len(recent)):
            delta = recent[i] - recent[i - 1]
            if delta == 0:
                continue

            current_dir = 1 if delta > 0 else -1
            if prev_dir is not None and current_dir != prev_dir:
                direction_changes += 1
            prev_dir = current_dir

        direction_ok = direction_changes >= LOOP_CORNER_OSC_MIN_REPEATS

        if not direction_ok:
            return False

        if not (
            LOOP_CORNER_OSC_AMPLITUDE_MIN
            <= amplitude
            <= LOOP_CORNER_OSC_AMPLITUDE_MAX
        ):
            return False

        min_pos = min(recent)
        max_pos = max(recent)

        all_positions_in_range = True
        for pos in recent:
            if not (abs(pos - min_pos) <= 3 or abs(pos - max_pos) <= 3):
                all_positions_in_range = False
                break

        detected = all_positions_in_range

        if detected:
            was_detected = self.loop_prevention_system.get(
                "_corner_osc_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] УГЛОВОЙ ОСЦИЛЛЯТОР! "
                        f"Амплитуда={amplitude}px, смен направления={direction_changes}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] CORNER OSCILLATOR: "
                    f"amplitude={amplitude}px, changes={direction_changes}"
                )
            self.loop_prevention_system["_corner_osc_detected"] = True

        return detected
