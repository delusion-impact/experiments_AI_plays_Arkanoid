"""
Модуль предотвращения зацикливания AIPlayer.

Содержит методы для обнаружения и предотвращения зацикливания движений платформы,
а также отслеживания плавности движения.
"""

import time
from typing import Any, Optional

from .ai_player_protocol import AIPlayerProtocol
from .loop_prevention_constants import *


class AIPlayerLoopPreventionMixin(AIPlayerProtocol):
    """Миксин для методов предотвращения зацикливания AIPlayer."""

    def __init__(self):
        self.settings_manager = None

    def set_settings_manager(self, settings_manager) -> None:
        """Устанавливает менеджер настроек для управления детекторами зацикливания."""
        self.settings_manager = settings_manager

    def _get_setting(self, setting_name: str) -> bool:
        """
        Получает значение настройки loop-детектора.
        ТОЛЬКО из settings.json — никаких хардкодных defaults.
        Если settings_manager не установлен или ключ отсутствует — RuntimeError.
        """
        if (
            not hasattr(self, "settings_manager")
            or self.settings_manager is None
        ):
            raise RuntimeError(
                f"[FATAL] settings_manager не передан AI-игроку! "
                f"Невозможно прочитать настройку '{setting_name}'. "
                f"Убедитесь, что set_settings_manager() вызван до старта игры."
            )
        try:
            return bool(self.settings_manager.settings[setting_name])
        except KeyError:
            raise KeyError(
                f"[FATAL] Ключ '{setting_name}' отсутствует в settings.json! "
                f"Все loop-детекторы должны быть явно указаны в файле настроек."
            )

    def _check_movement_loop(self) -> bool:
        """Проверяет зацикливание по истории движений платформы - только реальные циклы"""
        # Проверяем включены ли детекторы для этого типа циклов
        big_swing_enabled = self._get_setting("loop_detector_big_swing")
        pattern_enabled = self._get_setting("loop_detector_movement_pattern")

        if not big_swing_enabled and not pattern_enabled:
            return False

        history = self.loop_prevention_system["movement_history"]
        threshold = self.loop_prevention_system["loop_detection_threshold"]
        position_history = self.loop_prevention_system["position_history"]

        if len(history) < threshold * 2:
            return False

        # ✅ Детектор большого раскачивания платформы между двумя доминантными позициями
        # Использует top-2 по частоте вместо min/max: это ловит паттерны когда
        # платформа ходит 700↔150↔700↔150 (каждую позицию много раз, но min/max
        # посещаются редко из-за шумовых позиций между ними).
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
                        # ✅ ПРОВЕРКА АЛЬТЕРНАЦИИ: не достаточно просто побывать
                        # в двух позициях — нужно РЕАЛЬНОЕ чередование A→B→A.
                        # Без этой проверки BIG SWING ложно срабатывает когда
                        # платформа просто переехала из A в B (нормальное движение).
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

        # Ищем паттерн A <-> B циклического движения между двумя позициями
        # Только тогда когда платформа действительно двигается туда-сюда
        # ⚠️ SKIP ZERO: movement=0 (стоим на месте) не учитывается как смена направления.
        # Раньше zeros ломали подсчёт: -1→0 считалось как change, 0→1 как ещё один.
        # Это давало 2 ложных change на каждый реальный, завышая счётчик быстрее
        # порога, но одновременно позволяя пропускать настоящие циклы.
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
        """
        ✅ Детектор мелких высокочастотных осцилляций
        Диапазон: 10-30 пикселей, период 10-15 кадров
        """
        if not self._get_setting("loop_detector_small_oscillations"):
            return False

        position_history = self.loop_prevention_system["position_history"]

        if len(position_history) < LOOP_SMALL_OSC_MIN_HISTORY:
            return False

        recent = position_history[-LOOP_SMALL_OSC_MIN_HISTORY:]
        min_pos = min(recent)
        max_pos = max(recent)
        amplitude = max_pos - min_pos

        # Проверяем амплитуду
        if not (
            LOOP_SMALL_OSC_AMPLITUDE_MIN
            <= amplitude
            <= LOOP_SMALL_OSC_AMPLITUDE_MAX
        ):
            return False

        # Считаем количество смен направления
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
        """
        ✅ Детектор "Угловой осциллятор"
        Паттерн: амплитуда 2-9 пикселей, смена направления каждый кадр, идеальная стабильность
        Период: ровно 2 кадра
        """
        if not self._get_setting("loop_detector_corner_oscillator"):
            return False

        position_history = self.loop_prevention_system["position_history"]

        if len(position_history) < LOOP_CORNER_OSC_MIN_HISTORY:
            return False

        recent = position_history[-LOOP_CORNER_OSC_MIN_HISTORY:]
        min_pos = min(recent)
        max_pos = max(recent)
        amplitude = max_pos - min_pos

        # Проверка чередования направления движения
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

        # Требуем минимум 4 смены направления за 6 кадров (каждый кадр смена направления)
        direction_ok = direction_changes >= LOOP_CORNER_OSC_MIN_REPEATS

        # Сначала убеждаемся что есть паттерн чередования
        if not direction_ok:
            return False

        # Только потом проверяем амплитуду
        if not (
            LOOP_CORNER_OSC_AMPLITUDE_MIN
            <= amplitude
            <= LOOP_CORNER_OSC_AMPLITUDE_MAX
        ):
            return False

        # ✅ Проверка что все позиции лежат в диапазоне ±3 пикселя от двух крайних точек
        # Устранена проблема с погрешностями физики когда позиции не совпадают точно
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

    def _check_paddle_oscillation(self) -> bool:
        """
        Детектор осцилляции платформы A↔B с амплитудой >10px на 3+ циклах.
        Отлавливает паттерны: 162↔220 (amp=58px), 377↔394 (amp=17px).
        """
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
        """
        Детектор ЛЮБОЙ двухпозиционной альтернации (position echo).
        Отлавливает паттерн когда платформа АЛЬТЕРНИРУЕТ между двумя доминантными
        позициями, даже если есть шумовые промежуточные значения.
        Пример: 724↔704↔724↔704 (осцилляция у стены через wall check).
        """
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
        """
        Детектор осцилляции между ДВУМЯ КЛАСТЕРАМИ позиций.
        Ловит паттерн когда платформа alternates между кластером A и кластером B,
        где каждый кластер имеет разброс X±15px, а между кластерами gap >20px.

        Это ловит осцилляции в GAP между small_oscillations (max 35px)
        и big_swing (min 100px): например 67px амплитуда 222↔290.
        """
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

    def _check_vertical_trajectories(self) -> bool:
        """Проверяет наличие повторяющихся вертикальных траекторий мяча"""
        if not self._get_setting("loop_detector_vertical_trajectories"):
            return False

        trajectory_history = self.loop_prevention_system["trajectory_history"]

        if (
            len(trajectory_history) < LOOP_DETECTION_MIN_HISTORY
            or not self.current_game_state
        ):
            return False

        # ✅ Не детектировать в первые N кадров после запуска мяча
        if len(trajectory_history) < LOOP_VERTICAL_GRACE_FRAMES:
            return False

        recent_trajectories = trajectory_history[-LOOP_DETECTION_MIN_HISTORY:]
        vertical_count = 0

        ball_vel_x = None
        if hasattr(self.current_game_state, "ball_velocity"):
            ball_vel_x = self.current_game_state.ball_velocity.x

        # ✅ Сравниваем ПОСЛЕДОВАТЕЛЬНЫЕ точки, а не все с текущей позицией
        # Старая логика: каждая точка сравнивалась с current_ball_x (последняя позиция).
        # Из-за этого при 3 кадрах движения по 8px все 3 точки оказывались
        # в пределах 20px от последней — ложное срабатывание.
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
        """Проверяет счетчик отскоков от потолка"""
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
        """
        Детектор вертикальных отскоков между платформой и потолком.
        Проверяет паттерн когда мяч летает только вертикально без горизонтального смещения.
        """
        if not self._get_setting("loop_detector_vertical_bounce_loop"):
            return False

        trajectory_history = self.loop_prevention_system["trajectory_history"]

        if len(trajectory_history) < 8:
            return False

        # Берем последние 8 позиций мяча
        recent_positions = trajectory_history[-8:]

        # Проверяем горизонтальное смещение за весь период
        min_x = min(pos.get("ball_x", 0) for pos in recent_positions)
        max_x = max(pos.get("ball_x", 0) for pos in recent_positions)
        horizontal_deviation = max_x - min_x

        # Если отклонение меньше 5 пикселей - это чистый вертикальный цикл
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

    def _check_no_brick_hit_timeout(self) -> bool:
        """
        ✅ ПОСЛЕДНЯЯ ЛИНИЯ ЗАЩИТЫ
        Таймер таймаута без сбитых блоков.
        Если за указанное время ни один блок не был сбит - значит мы в бесконечном цикле.
        Это абсолютный гарант выхода из любого зацикливания включая "Угловой осциллятор".

        ✅ ИСПРАВЛЕНИЕ: last_brick_hit_time и last_brick_count инициализируются в __init__ один раз!
        Это устраняет критическую ошибку когда таймер сбрасывался каждый кадр.
        """
        if not self._get_setting("loop_detector_no_brick_hit_timeout"):
            return False

        import time

        current_time = time.time()

        # ✅ ИСПРАВЛЕНИЕ: НЕ инициализируем таймер каждый кадр!
        # Он был инициализирован в __init__ один раз при создании AIPlayer

        # Обновляем таймер ТОЛЬКО ЕСЛИ количество сбитых блоков ИЗМЕНЯЕТСЯ
        # Игнорируем любые другие изменения включая загрузку нового уровня
        current_bricks_count = (
            len(self.current_game_state.remaining_bricks)
            if self.current_game_state
            else 0
        )

        # ✅ ИСПРАВЛЕНИЕ: Разделенная логика сброса в зависимости от изменения количества блоков
        if (
            current_bricks_count
            != self.loop_prevention_system["last_brick_count"]
        ):
            old_brick_count = self.loop_prevention_system["last_brick_count"]

            if current_bricks_count < old_brick_count:
                # ✅ Сброс таймера при сбитии блока — это гарантирует, что детектор
                # timeout не сработает, пока блоки реально уничтожаются.
                # Раньше таймер НЕ сбрасывался (комментарий "для накопления"),
                # но это приводило к ложному срабатыванию через adaptive_timeout
                # даже при активном уничтожении блоков.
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
                # ✅ При сбитии блока НЕ очищаем position_history — иначе детекторы
                # (big_swing, cluster, paddle_oscillation) никогда не накопят
                # 14-20 позиций для обнаружения осцилляции. Brick hit происходит
                # каждые ~200 фреймов, а детекторам нужно ~0.3 сек (14 позиций).
                # Раньше position_history очищался → detector data = 0 → no detection.
                # ✅ Очищаем emergency exit — новый brick значит цикл прерван
                self.loop_prevention_system["emergency_loop_exit"] = False
                self.loop_prevention_system["emergency_target_position"] = None
                self.loop_prevention_system["emergency_exit_count"] = 0
                self.loop_prevention_system["emergency_hold_frames"] = 120
                # ✅ Сбрасываем emergency hold при сбитии блока
                self.loop_prevention_system["emergency_hold_timer"] = 0

            else:
                # ✅ Увеличение или равенство количества блоков = РЕСТАРТ УРОВНЯ
                # ВСЕГДА делаем ПОЛНЫЙ сброс всего состояния системы защиты включая таймер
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
                # ✅ Сбрасываем target в центр экрана при рестарте уровня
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

            # ✅ Обновляем сохраненное значение ПОСЛЕ логирования
            self.loop_prevention_system["last_brick_count"] = (
                current_bricks_count
            )

        # Проверяем адаптивный таймаут
        time_since_last_hit = (
            current_time - self.loop_prevention_system["last_brick_hit_time"]
        )

        # ✅ АДАПТИВНЫЙ ТАЙМЕР (Запись #9)
        # Таймаут зависит от скорости мяча ПО УМОЛЧАНИЮ.
        # Дополнительно корректируется на количество оставшихся блоков:
        #   много блоков → таймаут короче (мяч должен часто сбивать)
        #   мало блоков → таймаут длиннее (мяч может избегать последние блоки)
        ball_vel_y = (
            abs(self.current_game_state.ball_velocity.y)
            if (
                self.current_game_state
                and hasattr(self.current_game_state, "ball_velocity")
            )
            else 10.0
        )

        # Базовая формула: таймаут = 60 / скорость_мяча
        adaptive_timeout = 60.0 / max(ball_vel_y, 4.0)

        # Поправка на количество блоков
        # При 50 блоках (полный уровень): brick_factor ≈ 0.7 (таймаут короче на 30%)
        # При 1 блоке: brick_factor ≈ 1.3 (таймаут длиннее на 30%)
        bricks_remaining = (
            len(self.current_game_state.remaining_bricks)
            if (
                self.current_game_state
                and self.current_game_state.remaining_bricks
            )
            else 5
        )
        total_bricks = max(5, bricks_remaining)  # 5 = стандартный уровень
        brick_factor = (
            0.7 + 0.6 * max(0, total_bricks - bricks_remaining) / total_bricks
        )
        adaptive_timeout *= brick_factor

        adaptive_timeout = max(
            LOOP_NO_BRICK_HIT_MIN_TIMEOUT_SEC,
            min(LOOP_NO_BRICK_HIT_MAX_TIMEOUT_SEC, adaptive_timeout),
        )

        # ✅ PRE-TIMEOUT RESET: Если мяч не бьёт блоки >3с — фиксируем paddle у ball_x
        # через emergency_hold_timer (20 кадров). За это время мяч отскакивает от paddle
        # под естественным offset (потому что paddle стоит у ball_x, а не у landing_x).
        # ВАЖНО: не используем target_tracker напрямую — _set_new_target перезаписывает его.
        # emergency_hold блокирует _set_new_target на время hold_timer.
        if (
            time_since_last_hit > 3.0
            and bricks_remaining > 0
            and self.current_game_state
        ):
            self.loop_prevention_system["emergency_hold_timer"] = 20
            self.loop_prevention_system["last_brick_hit_time"] = current_time
            self.loop_prevention_system["emergency_loop_exit"] = False
            self.loop_prevention_system["emergency_target_position"] = None
            if hasattr(self, "_logger"):
                self._logger.info(
                    f"[PRE-TIMEOUT HOLD] Мяч не бьёт блоки {time_since_last_hit:.0f}с "
                    f"(blocks={bricks_remaining}). Paddle следует за мячом. "
                    f"hold=20 кадров."
                )

        detected = time_since_last_hit > adaptive_timeout

        # ⚠️ Кулдаун логирования — пишем только один раз при переходе в detected,
        # не на каждом кадре (иначе 60+ строк/сек в консоль)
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

    def _check_y_position_loop(self) -> bool:
        """Проверяет зацикливание по Y координате мяча"""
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

    def _detect_loop_pattern(self) -> bool:
        """
        Обнаруживает зацикливание в движениях платформы.

        Возвращает True, если обнаружен повторяющийся паттерн движений
        или вертикальные траектории мяча.

        ✅ ИСПРАВЛЕНИЕ v5.3: Таймер _check_no_brick_hit_timeout удалён из этого метода.
        Он проверяется ТОЛЬКО в _change_strategy_if_looping как подтверждение
        для emergency exit, но НЕ как самостоятельный детектор цикла.
        Это устраняет ложные срабатывания emergency exit.
        """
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

        if self._check_y_position_loop():
            return True

        if self._check_vertical_bounce_loop():
            return True

        return False

    def _change_strategy_if_looping(self) -> None:
        """Обрабатывает обнаружение зацикливания - только логирование и интеллектуальное смещение"""
        # ✅ ИСПРАВЛЕНИЕ: Декрементим кулдауны КАЖДЫЙ КАДР, независимо от детекции цикла
        # Это гарантирует, что кулдауны не зависнут навсегда, если платформа стоит на месте
        # и oscillation-детекторы не срабатывают (cooldown никогда не уменьшался раньше)
        if self.loop_prevention_system["strategy_change_cooldown"] > 0:
            self.loop_prevention_system["strategy_change_cooldown"] -= 1
        if self.loop_prevention_system["loop_exit_cooldown"] > 0:
            self.loop_prevention_system["loop_exit_cooldown"] -= 1
        pattern_detected = self._detect_loop_pattern()
        timeout_fired = self._check_no_brick_hit_timeout()

        # ⚠️ loop_detection_counter в game_state_container не используется
        # для сброса таймера. Таймер last_brick_hit_time сбрасывается:
        # - при сбитии блока (строка 669)
        # - при загрузке уровня (строка 696)
        # - в интеллектуальном выходе (строка 1020, при любом pattern_detected)
        # - в oscillation-блоке (строка 903)

        # ✅ ИСПРАВЛЕНИЕ v6.0: Таймер безопасности без паттерн-детектора — НЕ ложное срабатывание.
        # Старая логика (v5.3): считала что timeout без паттерна = ложное срабатывание.
        # Проблема: когда платформа уже стоит на цели (distance=0, осцилляции нет),
        # паттерн-детекторы возвращают False, но мяч циклически отскакивает мимо последних блоков.
        # Это "стабильный дедлок", а не ложное срабатывание.
        # Новая логика: если timeout_fired — всегда пропускаем к emergency exit.
        if not pattern_detected:
            if timeout_fired:
                import time

                if hasattr(self, "_logger"):
                    self._logger.warning(
                        f"[LOOP DETECTOR] Таймер безопасности сработал без паттерн-детектора. "
                        f"Стабильный дедлок — применяем emergency exit."
                    )
                # Не сбрасываем таймер — emergency exit обработает его
                # Не делаем return — пропускаем к блоку emergency exit ниже
            else:
                return

        cooldown_active = (
            self.loop_prevention_system["strategy_change_cooldown"] > 0
        )

        # ✅ Детектор осцилляции платформы — если сработал, сбрасываем
        # target и плавно смещаем платформу на ±30px от текущей позиции.
        # ⚠ ФИКС v6.7: РАНЬШЕ был screen_center (400px) — гарантированный пролёт мяча.
        # Теперь смещение на 30px достаточно чтобы сломать цикл A↔B,
        # но платформа остаётся в районе траектории мяча.
        if (
            self.loop_prevention_system.get(
                "_paddle_oscillation_detected", False
            )
            or self.loop_prevention_system.get(
                "_position_alternation_detected", False
            )
            or self.loop_prevention_system.get(
                "_cluster_oscillation_detected", False
            )
            or self.loop_prevention_system.get("_big_swing_detected", False)
            or self.loop_prevention_system.get(
                "_movement_pattern_detected", False
            )
        ):
            import time

            self.loop_prevention_system["last_brick_hit_time"] = time.time()
            self.loop_prevention_system["_paddle_oscillation_detected"] = False
            self.loop_prevention_system["_position_alternation_detected"] = (
                False
            )
            self.loop_prevention_system["_cluster_oscillation_detected"] = (
                False
            )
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

            # ✅ Гипотеза #19: УДАР КРАЕМ ПЛАТФОРМЫ.
            # При осцилляции рассчитываем точку падения и ставим платформу
            # так, чтобы мяч ударился о КРАЙ (offset=0.88), получил
            # максимальную горизонтальную скорость и ушёл к стене/блокам.
            # Если расчёт не удался — fallback на +30px.
            edge_hit_target = self._calculate_edge_hit_target()
            if edge_hit_target is not None:
                emergency_target = edge_hit_target
                offset_desc = f"EDGE_HIT={emergency_target}px"
            else:
                # Fallback: шлём paddle К ТЕКУЩЕМУ X МЯЧА
                screen_width = getattr(self, "screen_width", 800)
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
            # ✅ УВЕЛИЧЕННЫЙ КУЛДАУН: 300 кадров (5 сек) вместо 30 (0.5 сек).
            # Старый кулдаун давал emergency exit каждые 0.5с → терялись 3 жизни за 1.5с.
            # 5 секунд между emergency — достаточно чтобы paddle отследил мяч и сбил блок.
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
            emergency_enabled = True
            try:
                emergency_enabled = self._get_setting(
                    "emergency_loop_exit_enabled"
                )
            except Exception:
                pass
            if not emergency_enabled:
                print(
                    f"  → ДЕЙСТВИЕ ЗАБЛОКИРОВАНО: emergency_loop_exit_enabled=false"
                )
            return

        # ✅ Таймер безопасности — последняя линия защиты.
        # Срабатывает при timeout_fired (с паттерном или без).
        # При отсутствии паттерна — обрабатывает "стабильный дедлок"
        # (платформа стоит на цели, мяч циклически отскакивает мимо блоков).
        is_emergency_eligible = self.loop_prevention_system[
            "loop_exit_cooldown"
        ] <= 0 and self._get_setting("emergency_loop_exit_enabled")
        if is_emergency_eligible and timeout_fired:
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

                # Шлём paddle К ТЕКУЩЕМУ X МЯЧА, чтобы paddle мог поймать мяч.
                # center±80 всё равно даёт offset=280+px если мяч у стены.
                paddle_half = getattr(self, "paddle_width", 120) // 2
                emergency_target = int(ball_x)
                emergency_target = max(
                    paddle_half + 10,
                    min(screen_width - paddle_half - 10, emergency_target),
                )

            if emergency_target is not None:
                emergency_target = max(
                    0, min(emergency_target, screen_width - self.paddle_width)
                )

                self.loop_prevention_system["emergency_target_position"] = (
                    emergency_target
                )
                self.loop_prevention_system["loop_exit_cooldown"] = 300
                self.loop_prevention_system["strategy_change_cooldown"] = 300

                # Логирование перенесено в _process_emergency_exit (с guard _emergency_exit_logged)
            else:
                self._logger.critical(
                    f"[LOOP PREVENTION ACTIVATION] Таймер безопасности сработал! "
                    f"Сбрасываем целевую позицию и применяем большое смещение {self.loop_prevention_system['loop_exit_offset']}px"
                )
            return

        # Если кулдаун активен - выходим
        if cooldown_active:
            return

        # ✅ ИНТЕЛЛЕКТУАЛЬНЫЙ ВЫХОД ИЗ ЗАЦИКЛИВАНИЯ
        # Сбрасываем ТОЛЬКО флаги осцилляционных детекторов.
        # Детекторы траекторий (vertical, ceiling, y-position, bounce-loop)
        # НЕ сбрасываем — они не исправляются простым смещением платформы,
        # и их повторное срабатывание каждые 8 кадров создаёт шум в консоли.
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

        # ✅ ИСПРАВЛЕНИЕ: Сбрасываем таймер при любом изменении стратегии
        # Это не дает таймеру бесконечно расти, когда emergency exit отключен.
        # Таймер сбрасывается при каждом срабатывании loop detector,
        # чтобы дать платформе время на новую траекторию.
        import time

        self.loop_prevention_system["last_brick_hit_time"] = time.time()
        self.loop_prevention_system["_no_brick_timeout_detected"] = False

        ceiling_bounces = (
            self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
            if hasattr(self, "empty_bounce_tracker")
            else 0
        )

        # Кулдаун
        self.loop_prevention_system["strategy_change_cooldown"] = (
            LOOP_STRATEGY_CHANGE_COOLDOWN
        )

        # ✅ ИСПРАВЛЕНИЕ: При обнаружении цикла ПЫТАЕМСЯ ПРИЦЕЛИТЬСЯ В БЛОКИ
        # Вместо случайного смещения (которое часто не помогает, особенно при 1-5 блоках),
        # сначала пытаемся использовать систему прицеливания для попадания в оставшиеся блоки.
        # Это решает проблему "тотального зацикливания" когда блоки есть, но AI их не видит.
        bricks_remaining = 0
        if (
            hasattr(self, "current_game_state")
            and self.current_game_state
            and hasattr(self.current_game_state, "remaining_bricks")
            and self.current_game_state.remaining_bricks
        ):
            bricks_remaining = len(self.current_game_state.remaining_bricks)

        targeting_applied = False
        if bricks_remaining > 0:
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
                    self.loop_prevention_system[
                        "emergency_target_position"
                    ] = int(target_position)
                    self.loop_prevention_system["loop_exit_cooldown"] = (
                        LOOP_STRATEGY_CHANGE_COOLDOWN
                    )

                    targeting_applied = True

                    if hasattr(self, "target_tracker"):
                        self.target_tracker.reset_target_position()
                        if hasattr(self, "_logger"):
                            self._logger.info(
                                f"[LOOP PREVENTION] Принудительное прицеливание в блоки после обнаружения цикла. "
                                f"Цель: {target_position:.0f}px, блоков осталось: {bricks_remaining}"
                            )
            except Exception:
                # Если прицеливание не удалось — fallback на случайные смещения
                pass

        if not targeting_applied:
            # ✅ Fallback: случайные смещения если блоков нет или прицеливание не удалось
            ceiling_bounces = (
                self.empty_bounce_tracker.get("ceiling_bounces", 0) or 0
                if hasattr(self, "empty_bounce_tracker")
                else 0
            )

            # Для большого раскачивания используем фиксированное сильное смещение
            if len(self.loop_prevention_system["position_history"]) >= 8:
                recent = self.loop_prevention_system["position_history"][-8:]
                travel_distance = max(recent) - min(recent)
                if travel_distance > 400:
                    offset = (
                        LOOP_OFFSET_MAGNITUDE
                        if ceiling_bounces % 2 == 0
                        else -LOOP_OFFSET_MAGNITUDE
                    )
                    if hasattr(self, "_logger"):
                        self._logger.warning(
                            f"[LOOP PREVENTION] БОЛЬШОЙ ЦИКЛ! Применяю принудительное смещение {offset}px"
                        )
                elif travel_distance <= 9:
                    offset = (
                        LOOP_OFFSET_MAGNITUDE
                        if ceiling_bounces % 2 == 0
                        else -LOOP_OFFSET_MAGNITUDE
                    )
                    if hasattr(self, "_logger"):
                        self._logger.warning(
                            f"[LOOP PREVENTION] УГЛОВОЙ ОСЦИЛЛЯТОР! Применяю ПОЛНОЕ смещение {offset}px"
                        )
                else:
                    import random

                    # ✅ ИСПРАВЛЕНИЕ v3: Смещение на основе разницы ball_x - paddle_x
                    # Вместо случайного offset, вычисляем куда реально нужно сместиться
                    # чтобы платформа встала в точку приземления мяча.
                    # Это решает проблему когда платформа стоит в 694 а мяч летит в 792.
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
                            # Смещение = ball_x - paddle_x (со знаком, направление к мячу)
                            direction = 1 if ball_x > paddle_x else -1
                            # Минимум 60px чтобы гарантированно сломать цикл
                            offset = direction * max(
                                60, abs(int(ball_x - paddle_x))
                            )
                            offset = max(
                                -200, min(200, offset)
                            )  # Ограничиваем
                            if hasattr(self, "_logger"):
                                self._logger.warning(
                                    f"[LOOP PREVENTION] Смещение к мячу: ball_x={ball_x:.0f}, "
                                    f"paddle_x={paddle_x:.0f}, offset={offset}px"
                                )
                        else:
                            offset = random.choice([-100, 100])
                            if hasattr(self, "_logger"):
                                self._logger.warning(
                                    f"[LOOP PREVENTION] Нет данных paddle_x, случайное смещение {offset}px"
                                )
                    else:
                        offset = random.choice([-100, 100])
                        if hasattr(self, "_logger"):
                            self._logger.warning(
                                f"[LOOP PREVENTION] Нет данных ball_x, случайное смещение {offset}px"
                            )
            else:
                import random

                # ✅ ИСПРАВЛЕНИЕ v3: Увеличиваем амплитуду смещения
                offset = random.choice([-120, -80, 80, 120])

            # Сохраняем смещение
            self.loop_prevention_system["loop_exit_offset"] = offset
            self.loop_prevention_system["loop_exit_cooldown"] = (
                LOOP_STRATEGY_CHANGE_COOLDOWN
            )

        # ✅ При изменении траектории СБРАСЫВАЕМ ЦЕЛЕВУЮ ПОЗИЦИЮ
        if hasattr(self, "target_tracker"):
            self.target_tracker.reset_target_position()
            if hasattr(self, "_logger"):
                self._logger.debug(
                    f"[LOOP PREVENTION] Целевая позиция сброшена после изменения траектории. "
                    f"{'Применено прицеливание в блоки' if targeting_applied else f'Применено смещение {offset}px'}, "
                    f"траектория будет пересчитана на следующем кадре."
                )

    def _apply_alternative_strategy(self, optimal_position: int) -> int:
        """
        Применяет альтернативную стратегию позиционирования для выхода из зацикливания.
        """
        strategy_index = self.loop_prevention_system["current_strategy_index"]
        strategy = self.loop_prevention_system["alternative_strategies"][
            strategy_index
        ]
        screen_center = self.screen_width // 2

        if strategy == "center_focus":
            # Фокусируемся на центре экрана
            return screen_center

        if strategy == "edge_focus":
            # Фокусируемся на краях для смены паттерна
            current_pos = getattr(
                self.current_game_state, "paddle_position", None
            )
            if current_pos and hasattr(current_pos, "x"):
                return (
                    self.screen_width - 70
                    if current_pos.x < screen_center
                    else 70
                )
            return 70

        if strategy == "predictive_targeting":
            # Агрессивное прицеливание в дальние кубики
            target_brick = self._find_most_distant_brick()
            if target_brick:
                landing_x = self._predict_exact_landing_position()
                brick_center_x = (
                    getattr(target_brick, "x", 0)
                    + getattr(target_brick, "width", 60) / 2
                )
                offset_direction = 1 if brick_center_x > landing_x else -1
                return int(optimal_position + offset_direction * 30)

        return optimal_position

    def _calculate_edge_hit_target(self) -> Optional[int]:
        """
        Гипотеза #19: рассчитывает позицию платформы для удара КРАЕМ.

        Платформа ставится так, чтобы мяч попал в край (offset=±0.88),
        а не в центр. После удара мяч получает vel_x = int(±0.88 * speed)
        и уходит к стене/блокам, разрывая осцилляцию.

        Если мяч летит вправо (vel_x >= 0) → бьём ПРАВЫМ краем →
          отражение влево.
        Если мяч летит влево (vel_x < 0) → бьём ЛЕВЫМ краем →
          отражение вправо.

        Returns:
            Целевая позиция платформы для edge hit, или None если
            расчёт невозможен.
        """
        if not self.current_game_state:
            return None
        if not hasattr(self, "trajectory_predictor"):
            return None

        try:
            intersection = (
                self.trajectory_predictor.predict_paddle_intersection(
                    self.current_game_state,
                    self.current_game_state.paddle_position.y,
                )
            )
            if intersection is None:
                return None

            landing_x = intersection.x
            ball_vx = self.current_game_state.ball_velocity.x
            paddle_width = getattr(self, "paddle_width", 100)

            # Отступ от центра: половина плавности * коэффициент 0.88
            paddle_half = paddle_width // 2
            offset_px = int(paddle_half * 0.88)

            if ball_vx >= 0:
                # Мяч вправо → ставимся ПРАВЕЕ центра landing_x
                # (ball hits RIGHT edge → bounces LEFT)
                target = int(landing_x) - offset_px
            else:
                # Мяч влево → ставимся ЛЕВЕЕ центра landing_x
                # (ball hits LEFT edge → bounces RIGHT)
                target = int(landing_x) + offset_px

            screen_width = getattr(self, "screen_width", 800)
            target = max(
                self.paddle_width // 2,
                min(screen_width - self.paddle_width // 2, target),
            )

            # ❗ Если платформа слишком близко к стене (< 150px) — шлём в ЦЕНТР
            # EDGE HIT даёт target = landing_x ± 52px, что не выводит из пристенного цикла.
            current_paddle = self.current_game_state.paddle_position.x
            wall_proximity = 150
            if (
                current_paddle < wall_proximity
                or current_paddle > screen_width - wall_proximity
            ):
                center = screen_width // 2
                self._logger.info(
                    f"[EDGE HIT #19] Платформа у стены ({current_paddle:.0f}), "
                    f"перенаправляем в центр {center}"
                )
                target = center

            if hasattr(self, "_logger"):
                self._logger.info(
                    f"[EDGE HIT #19] landing_x={landing_x:.0f} ball_vx={ball_vx:.1f} "
                    f"offset={offset_px}px target={target}px"
                )
            return target

        except Exception as e:
            if hasattr(self, "_logger"):
                self._logger.debug(f"[EDGE HIT #19] Ошибка расчёта: {e}")
            return None

    def _find_most_distant_brick(self) -> Optional[Any]:
        """Находит самый дальний по Y кубик от платформы."""
        if (
            not self.current_game_state
            or not self.current_game_state.remaining_bricks
        ):
            return None

        bricks = self.current_game_state.remaining_bricks
        paddle_y = self.current_game_state.paddle_position.y

        most_distant_brick = None
        max_distance = -1.0

        for brick in bricks:
            brick_y = getattr(brick, "y", 0)
            distance = abs(paddle_y - brick_y)
            if distance > max_distance:
                max_distance = distance
                most_distant_brick = brick

        return most_distant_brick

    def _update_loop_tracking(
        self,
        movement: int,
        current_x: int,
        optimal_x: int,
    ) -> None:
        """Обновляет данные отслеживания зацикливания."""
        # История движений
        self.loop_prevention_system["movement_history"].append(movement)
        if len(self.loop_prevention_system["movement_history"]) > 20:
            self.loop_prevention_system["movement_history"] = (
                self.loop_prevention_system["movement_history"][-20:]
            )

        # История позиций
        self.loop_prevention_system["position_history"].append(current_x)
        if (
            len(self.loop_prevention_system["position_history"])
            > LOOP_POSITION_HISTORY_SIZE
        ):
            self.loop_prevention_system["position_history"] = (
                self.loop_prevention_system["position_history"][
                    -LOOP_POSITION_HISTORY_SIZE:
                ]
            )

        # История траекторий
        if self.current_game_state:
            import time

            trajectory_info = {
                "ball_x": self.current_game_state.ball_position.x,
                "ball_y": self.current_game_state.ball_position.y,
                "optimal_x": optimal_x,
                "timestamp": time.time(),
            }
            self.loop_prevention_system["trajectory_history"].append(
                trajectory_info
            )
            if (
                len(self.loop_prevention_system["trajectory_history"])
                > LOOP_TRAJECTORY_HISTORY_SIZE
            ):
                self.loop_prevention_system["trajectory_history"] = (
                    self.loop_prevention_system["trajectory_history"][
                        -LOOP_TRAJECTORY_HISTORY_SIZE:
                    ]
                )
