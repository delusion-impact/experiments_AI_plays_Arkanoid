"""
Детекторы позиционных паттернов для системы предотвращения зацикливания.
"""

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import (
    LOOP_PADDLE_OSC_AMPLITUDE_MAX,
    LOOP_PADDLE_OSC_AMPLITUDE_MIN,
    LOOP_PADDLE_OSC_MIN_CYCLES,
    LOOP_PADDLE_OSC_MIN_HISTORY,
)


class AIPlayerLoopDetectorsPositionMixin(AIPlayerProtocol):
    """Миксин детекторов зацикливания по позиции."""

    def _check_paddle_oscillation(self) -> bool:
        if not self._get_setting("loop_detector_paddle_oscillation"):
            return False

        position_history = self.loop_prevention_system["position_history"]
        if len(position_history) < LOOP_PADDLE_OSC_MIN_HISTORY:
            return False

        recent = position_history[-LOOP_PADDLE_OSC_MIN_HISTORY:]
        unique = sorted(set(recent))
        if len(unique) != 2:
            return False

        a, b = unique[0], unique[1]
        amplitude = abs(b - a)
        if not (
            LOOP_PADDLE_OSC_AMPLITUDE_MIN
            <= amplitude
            <= LOOP_PADDLE_OSC_AMPLITUDE_MAX
        ):
            return False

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

        cycles = direction_changes // 2
        detected = cycles >= LOOP_PADDLE_OSC_MIN_CYCLES

        if detected:
            was_detected = self.loop_prevention_system.get(
                "_paddle_oscillation_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] ОСЦИЛЛЯЦИЯ ПЛАТФОРМЫ! "
                        f"Позиции: {a:.0f}↔{b:.0f}, амплитуда={amplitude:.0f}px, циклов={cycles}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] PADDLE OSCILLATION: "
                    f"{a:.0f}↔{b:.0f} amplitude={amplitude:.0f}px cycles={cycles}"
                )
            self.loop_prevention_system["_paddle_oscillation_detected"] = True

        return detected

    def _check_position_alternation(self) -> bool:
        if not self._get_setting("loop_detector_paddle_oscillation"):
            return False

        position_history = self.loop_prevention_system["position_history"]
        if len(position_history) < 14:
            return False

        recent = position_history[-14:]

        unique = sorted(set(recent))
        if len(unique) < 2:
            return False

        top2 = sorted(unique, key=lambda p: recent.count(p), reverse=True)[:2]
        a, b = top2[0], top2[1]
        a_count = recent.count(a)
        b_count = recent.count(b)

        if a_count + b_count < len(recent) * 0.7:
            return False

        amplitude = abs(b - a)
        if amplitude < 5 or amplitude > 300:
            return False

        screen_width = getattr(self, "screen_width", 800)
        edge_margin = 100
        both_near_edge = (
            a < edge_margin or a > screen_width - edge_margin
        ) and (b < edge_margin or b > screen_width - edge_margin)
        if both_near_edge:
            return False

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

        cycles = direction_changes // 2
        detected = cycles >= 3

        if detected:
            was_detected = self.loop_prevention_system.get(
                "_position_alternation_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] АЛЬТЕРНАЦИЯ ПОЗИЦИЙ! "
                        f"Позиции: {a:.0f}↔{b:.0f} ({a_count}+{b_count}/{len(recent)}), "
                        f"амплитуда={amplitude:.0f}px, циклов={cycles}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] POSITION ALTERNATION: "
                    f"{a:.0f}↔{b:.0f} amplitude={amplitude:.0f}px cycles={cycles}"
                )
            self.loop_prevention_system["_position_alternation_detected"] = (
                True
            )

        return detected

    def _check_cluster_oscillation(self) -> bool:
        if not self._get_setting("loop_detector_paddle_oscillation"):
            return False

        position_history = self.loop_prevention_system["position_history"]
        if len(position_history) < 20:
            return False

        recent = position_history[-20:]
        sorted_uniq = sorted(set(recent))
        if len(sorted_uniq) < 3:
            return False

        CLUSTER_GAP = 30
        clusters = []
        current_cluster = [sorted_uniq[0]]
        for val in sorted_uniq[1:]:
            if val - current_cluster[-1] <= CLUSTER_GAP:
                current_cluster.append(val)
            else:
                clusters.append(current_cluster)
                current_cluster = [val]
        clusters.append(current_cluster)

        if len(clusters) != 2:
            return False

        cluster_a_vals = clusters[0]
        cluster_b_vals = clusters[1]
        cluster_a_center = (cluster_a_vals[0] + cluster_a_vals[-1]) // 2
        cluster_b_center = (cluster_b_vals[0] + cluster_b_vals[-1]) // 2
        amplitude = abs(cluster_b_center - cluster_a_center)

        if amplitude < 30 or amplitude > 200:
            return False

        a_set = set(cluster_a_vals)
        b_set = set(cluster_b_vals)

        in_cluster_a = sum(1 for p in recent if p in a_set)
        in_cluster_b = sum(1 for p in recent if p in b_set)

        if in_cluster_a < 3 or in_cluster_b < 3:
            return False

        if in_cluster_a + in_cluster_b < len(recent) * 0.6:
            return False

        prev_in_b = None
        alternations = 0
        for p in recent:
            in_b = p in b_set
            if prev_in_b is not None and in_b != prev_in_b:
                alternations += 1
            if p in a_set or p in b_set:
                prev_in_b = in_b

        cycles = alternations // 2
        detected = cycles >= 2

        if detected:
            was_detected = self.loop_prevention_system.get(
                "_cluster_oscillation_detected", False
            )
            if not was_detected:
                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] КЛАСТЕРНАЯ ОСЦИЛЛЯЦИЯ! "
                        f"Кластеры: [{cluster_a_vals[0]}..{cluster_a_vals[-1]}]"
                        f"↔[{cluster_b_vals[0]}..{cluster_b_vals[-1]}], "
                        f"амплитуда={amplitude}px, циклов={cycles}, "
                        f"покрытие={in_cluster_a}+{in_cluster_b}/{len(recent)}"
                    )
                print(
                    f"⚡ [LOOP DETECTOR] CLUSTER OSCILLATION: "
                    f"[{cluster_a_vals[0]}..{cluster_a_vals[-1]}]"
                    f"↔[{cluster_b_vals[0]}..{cluster_b_vals[-1]}] "
                    f"amplitude={amplitude}px cycles={cycles}"
                )
            self.loop_prevention_system["_cluster_oscillation_detected"] = True

        return detected
