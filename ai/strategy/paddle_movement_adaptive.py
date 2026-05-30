"""
Adaptive / zone-based логика для движения платформы.

Содержит методы:
- _set_new_target - установка новой целевой позиции
- _handle_fixed_target - движение к зафиксированной цели
"""

from typing import Dict, Optional

# Константы адаптивного движения платформы
DEFAULT_BALL_RADIUS: int = 8
PROTECTED_SOURCE_MAX_DIFF: int = 80
MIN_RESET_INTERVAL: int = 50
WALL_BOUNCE_THRESHOLD: float = 3.0
CRITICAL_DISTANCE_PX: int = 15
CRITICAL_PROXIMITY_PX: int = 50
EDGE_THRESHOLD_PX: int = 100
TIME_CRITICAL_STOP: float = 3.0

# Гистерезис: после остановки платформа не двигается, пока отклонение не превысит HYSTERESIS_MULT × tolerance
HYSTERESIS_MULT: float = 2.0

# Квантование цели: шаг сетки для подавления субпиксельного джиттера (0 = выключено)
TARGET_QUANTUM: int = 4

# Стабилизация target: не менять цель, если отклонение < STABILITY_THRESHOLD px
TARGET_STABILITY_THRESHOLD: int = 5
# [AB_FIX] Порог "финальной зоны перехвата":
# когда мяч уже очень близко к платформе, фиксированную цель нужно
# пересчитывать на КАЖДОМ кадре, иначе возможна ошибка "до цели 0px, но offset большой".
FINAL_INTERCEPT_DISTANCE_PX: int = 140


class PaddleMovementAdaptiveMixin:
    """
    Миксин для адаптивной логики:
    - _set_new_target
    - _handle_fixed_target
    - логика работы с ZoneHandler / TargetTracker
    """

    def _set_new_target(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
    ) -> Optional[int]:
        """
        Устанавливает новую целевую позицию.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Скорость движения платформы
            ball_y: Y-координата мяча
            ball_vel_y: Y-скорость мяча
            zones: Словарь с границами зон

        Returns:
            Смещение платформы или None, если цель не установлена
        """
        # Если ANTI-STUCK недавно сбросил цель — не устанавливаем новую,
        # даём платформе остаться на месте, а не бежать за устаревшим target.
        anti_stuck_cd = self.loop_prevention_system.get("_anti_stuck_cooldown", 0)
        if anti_stuck_cd > 0:
            self._logger.debug(f"[SET NEW TARGET BLOCKED] anti_stuck_cooldown={anti_stuck_cd}, ждём пересчёта")
            return None

        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start and ball_vel_y > 0
        )

        # ✅ АДАПТИВНОЕ РАННЕЕ ПРЕДСКАЗАНИЕ: Разные пороги для разных скоростей
        ball_speed = abs(ball_vel_y) if ball_vel_y > 0 else 0
        early_zone_start = self._get_adaptive_early_zone_start(
            ball_speed, separation_zone_start
        )
        in_early_zone = (
            early_zone_start <= ball_y < separation_zone_start and ball_vel_y > 0
        )
        in_target_zone = in_separation_zone or in_early_zone

        if not in_target_zone:
            return None

        if ball_vel_y <= 0:
            return None

        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        in_final_intercept_zone = (
            ball_vel_y > 0 and 0 <= distance_to_paddle_y <= FINAL_INTERCEPT_DISTANCE_PX
        )
        if ball_y >= paddle_y:
            return None

        # КРИТИЧНО: В зоне разделения всегда пересчитываем цель
        if self.target_tracker.is_target_set():
            if not self.current_game_state:
                return None

            # ✅ v6.6: Всегда пересчитываем цель. Старое поведение (v5.7, return None)
            # блокировало пересчёт когда _handle_fixed_target возвращал 0 (settled),
            # из-за чего paddle стоял на старом target после смены траектории мяча.
            # С мгновенной скоростью платформы пересчёт безопасен — paddle может
            # быть в любой точке за 1 кадр. Anti-overshoot + damping стабилизируют цель.
            ball_x = self.current_game_state.ball_position.x
            current_vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )

            brick_bounce_detected_here = False
            if (
                self._last_ball_position is not None
                and self._last_ball_velocity is not None
            ):
                last_vel_y = self._last_ball_velocity.y
                vel_y_direction_change = last_vel_y > 0 and ball_vel_y < 0
                position_change = abs(ball_x - self._last_ball_position.x)
                y_change = ball_y - self._last_ball_position.y
                vel_y_change = abs(ball_vel_y - last_vel_y)

                if ball_y > 30:
                    if (
                        vel_y_direction_change
                        or (position_change > 15 and y_change < -3)
                        or (vel_y_change > 5 and y_change < -3)
                    ):
                        vel_x_change = abs(current_vel_x - self._last_ball_velocity.x)
                        if vel_x_change < 15 or vel_y_direction_change:
                            brick_bounce_detected_here = True

            last_vel_y = self.separation_zone_tracker.last_ball_vel_y
            if last_vel_y is not None and last_vel_y <= 0 and ball_vel_y > 0:
                self._logger.debug(
                    "[NEW TARGET] Мяч сменил направление, сбрасываем старую цель и устанавливаем новую"
                )
                self.target_tracker.reset_target_position()
            elif last_vel_y is not None and last_vel_y > 0 and ball_vel_y < 0:
                self._logger.debug(
                    f"[NEW TARGET] Мяч отскочил от кирпича! vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх), "
                    f"сбрасываем цель и пересчитываем"
                )
                self.target_tracker.reset_target_position()
            elif brick_bounce_detected_here:
                self._logger.debug(
                    "[NEW TARGET] Обнаружен отскок от блока в зоне разделения! "
                    "Сбрасываем цель и пересчитываем"
                )
                self.target_tracker.reset_target_position()
            else:
                if in_separation_zone:
                    if in_final_intercept_zone:
                        # ✅ ИСПРАВЛЕНИЕ ОСЦИЛЛЯЦИИ: НЕ делаем reset на каждом кадре
                        # в финальной зоне. Живой пересчёт уже есть в _handle_fixed_target
                        # с порогом стабильности 8px. Принудительный reset здесь приводит к
                        # пересчёту цели каждый кадр через _handle_fixed_target, а малейшие
                        # изменения float precision дают +-1-3px джиттер.
                        # Сбрасываем ТОЛЬКО если реально изменилась траектория мяча.
                        if self.current_game_state and hasattr(self.current_game_state, 'ball_velocity'):
                            current_vel_x = self.current_game_state.ball_velocity.x
                            saved_vel_x = self.target_tracker.get_saved_velocity()
                            if saved_vel_x is not None and abs(current_vel_x - saved_vel_x) > 1.0:
                                self._logger.debug(
                                    f"[OSCILLATION FIX][FINAL ZONE] vel_x изменилась "
                                    f"({saved_vel_x:.1f} -> {current_vel_x:.1f}), "
                                    f"сбрасываем цель"
                                )
                                self.target_tracker.reset_target_position()
                            elif saved_vel_x is not None:
                                self._logger.debug(
                                    f"[OSCILLATION FIX][FINAL ZONE] vel_x стабильна "
                                    f"({saved_vel_x:.1f} -> {current_vel_x:.1f}), "
                                    f"НЕ сбрасываем цель"
                                )
                        else:
                            self.target_tracker.reset_target_position()
                    elif self.current_game_state:
                        current_vel_x = (
                            self.current_game_state.ball_velocity.x
                            if hasattr(self.current_game_state, "ball_velocity")
                            else 0
                        )
                        saved_vel_x = self.target_tracker.get_saved_velocity()
                        if (
                            saved_vel_x is not None
                            and abs(current_vel_x - saved_vel_x) > 0.5
                        ):
                            self._logger.debug(
                                f"[NEW TARGET] Траектория изменилась (vel_x: {saved_vel_x:.1f} -> {current_vel_x:.1f}), "
                                f"пересчитываем цель"
                            )
                            self.target_tracker.reset_target_position()
                        else:
                            # ✅ v6.0: При малом количестве блоков пересчитываем цель КАЖДЫЙ ЦИКЛ
                            # Старая логика (v5.5): проверяла смену траектории через vel_x.
                            # Проблема: при одинаковой vel_x и 1-2 блоках цель не пересчитывалась,
                            # платформа стояла на месте и мяч бил мимо блоков одни и те же углы.
                            # Новая логика: при ≤10 блоках всегда делаем reset и fresh recalc.
                            # Это гарантирует, что для каждого цикла траектории вычисляется
                            # оптимальная позиция под текущее положение мяча и блоков.
                            bricks_remaining = len(self.current_game_state.remaining_bricks) if self.current_game_state else 999
                            precision_threshold = getattr(self.config, 'precision_priority_threshold', 10)
                            if bricks_remaining <= precision_threshold:
                                self._logger.debug(
                                    f"[NEW TARGET] Мало блоков ({bricks_remaining}) — "
                                    f"принудительно пересчитываем цель на каждом цикле"
                                )
                                self.target_tracker.reset_target_position()
                            else:
                                return None
                else:
                    return None

        if not self.current_game_state:
            return None

        # ✅ Emergency loop exit в _set_new_target — если emergency активен, используем
        # emergency_target_position вместо вычисления новой позиции через get_optimal_paddle_position
        emergency_loop_exit = self.loop_prevention_system.get("emergency_loop_exit", False)
        emergency_enabled = True
        if hasattr(self, '_get_setting'):
            emergency_enabled = self._get_setting("emergency_loop_exit_enabled")
        if emergency_loop_exit and emergency_enabled:
            return self._process_emergency_exit(current_x)

        # ✅ EMERGENCY HOLD: временная фиксация цели (без потери мяча).
        # Устанавливается PRE-TIMEOUT RESET при 3с без блоков.
        # Каждый кадр обновляет hold_target = ТЕКУЩИЙ X мяча, чтобы paddle
        # отслеживал мяч и не давал ему пролететь мимо.
        hold_timer = self.loop_prevention_system.get("emergency_hold_timer", 0)
        if hold_timer > 0:
            self.loop_prevention_system["emergency_hold_timer"] = hold_timer - 1
            if self.current_game_state:
                ball_x = self.current_game_state.ball_position.x
                target_pos = int(ball_x)
                self.target_tracker.set_target_position(target_pos, "emergency_hold", self._logger, current_x)
                movement = 1 if target_pos > current_x else (-1 if target_pos < current_x else 0)
                if movement != 0:
                    return movement
                return 0

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            return None

        # Устанавливаем целевую позицию
        optimal_x = self.get_optimal_paddle_position()

        if optimal_x is None:
            return self._fallback_movement(current_x, paddle_speed)

        if abs(optimal_x - current_x) < 1.0:
            if self.current_game_state:
                intersection_point = (
                    self.trajectory_predictor.predict_paddle_intersection(
                        self.current_game_state,
                        self.current_game_state.paddle_position.y,
                    )
                )

                if intersection_point is None:
                    landing_x = self._predict_exact_landing_position()
                else:
                    landing_x = intersection_point.x

                optimal_x = int(landing_x)
                # ❌ БАГ v5.2-5.20: перезапись target на ball_x при abs(optimal_x - current_x) < 2
                # вызывала ОСЦИЛЛЯЦИЮ: paddle приезжает в точку падения, условие срабатывает,
                # target = ball_x (текущая позиция мяча в полёте). Paddle едет за мячом,
                # приезжает → условие снова TRUE → target = real_landing_x → 540↔660↔540↔660...
                # Исправление: paddle достиг цели → НЕ МЕНЯТЬ цель. Мяч сам прилетит.
                # (УДАЛЁН блок optimal_x = int(ball_x))

                self._logger.debug(
                    f"[NEW TARGET] get_optimal_paddle_position вернул текущую позицию ({current_x}), "
                    f"вычисляем предсказанную позицию приземления: {optimal_x}"
                )

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        if (
            self.current_game_state
            and time_to_paddle != float("inf")
            and time_to_paddle > 0
        ):
            ball_x = self.current_game_state.ball_position.x
            ball_radius = getattr(self.config, "ball", None)
            ball_radius = (
                ball_radius.radius
                if ball_radius and hasattr(ball_radius, "radius")
                else DEFAULT_BALL_RADIUS
            )

            # ✅ ИСПРАВЛЕНИЕ: Не ставим платформу у стены!
            # Вместо этого вычисляем точку приземления ПОСЛЕ отскока от стены
            # СТАРАЯ ЛОГИКА (НЕПРАВИЛЬНАЯ): ставит платформу у стены (60px или 760px)
            # НОВАЯ ЛОГИКА: вычисляем реальную точку приземления после отскока
            #
            # Принцип: "Точка падения мяча известна заранее - нужно просто поставить платформу в эту точку"
            # Не важно, отскочит мяч от стены или нет - платформа должна быть там, где мяч приземлится

            # Убираем эту неправильную логику - теперь платформа всегда едет к предсказанной точке приземления
            # без глупых промежуточных остановок у стен
            pass  # Удалена неправильная логика установки позиции у стены

        # ✅ ИСПРАВЛЕНИЕ: Убираем ограничение расстояния до цели
        # Старая логика: если distance > 250px, корректируем до 650px - платформа не доезжает до мяча!
        # Новая логика: платформа всегда едет к предсказанной точке приземления
        # (это точка известна заранее - нужно просто поставить платформу в эту точку)

        # Убираем ограничение MAX_TARGET_DISTANCE - платформа должна ехать к цели
        # distance_to_target = abs(current_x - optimal_x) - больше не используется для корректировки

        optimal_x = self._clamp_paddle_position(int(optimal_x))

        # ✅ КВАНТОВАНИЕ ЦЕЛИ: округляем до ближайшего TARGET_QUANTUM для подавления
        # субпиксельного джиттера (флуктуации ±1-3px из-за float precision).
        if TARGET_QUANTUM > 0:
            optimal_x = round(optimal_x / TARGET_QUANTUM) * TARGET_QUANTUM

        # ✅ ANTI-OVERSHOOT (Гипотеза C): Если новый optimal_x находится на
        # противоположной стороне от current_x относительно предыдущего
        # установленного target (last_target), и дистанция > 100px — ставим
        # промежуточную цель. Разрывает осцилляцию 84↔724.
        #
        # ⚠ old_dir = 0 когда current_x == current_target (paddle у цели).
        # Поэтому сравниваем new_optimal_x с last_target, а не с current_target.
        _last_target = getattr(self, '_last_anti_overshoot_target', None)
        if _last_target is not None:
            new_side = optimal_x - current_x
            old_side = _last_target - current_x
            same_side = (new_side >= 0) == (old_side >= 0)
            if not same_side and abs(new_side) > 100:
                intermediate = current_x + new_side // 2
                if self.current_game_state:
                    self._logger.debug(
                        f"[ANTI-OVERSHOOT] Смена направления target: "
                        f"{_last_target:.0f} → {optimal_x:.0f} "
                        f"(дист={abs(new_side):.0f}px). "
                        f"Промежуточная цель: {intermediate:.0f}"
                    )
                optimal_x = intermediate

        # ❌ DAMPING ОТКЛЮЧЁН (v6.7): ограничение ±50px/кадр искусственно замедляло платформу,
        # хотя dynamic_multiplier=200.0 позволяет быть в любой точке за 1 кадр.
        # При time_to_paddle < 5 платформа физически не успевала за сменой точки падения,
        # что было основной причиной потери мяча в последних кадрах.
        # Вместо damping используем anti-overshoot + защиту малых изменений (30px ниже).

        # ✅ ЗАЩИТА ЦЕЛИ ОТ МАЛЫХ ИЗМЕНЕНИЙ: если текущая цель уже установлена и новый optimal_x
        # отличается менее чем на 5px — сохраняем старую цель. Предотвращает субпиксельный джиттер
        # от trajectory predictor из-за float precision.
        # ⚠ Порог был 30px, но это блокировало brick aiming (сдвиг ~20px).
        # _handle_fixed_target имеет свой 5px jitter filter (TARGET_STABILITY_THRESHOLD),
        # поэтому здесь достаточно 5px для фильтрации float noise.
        if self.target_tracker.is_target_set():
            current_target = self.target_tracker.get_target_position()
            if current_target is not None and abs(current_target - optimal_x) < TARGET_STABILITY_THRESHOLD:
                self._logger.debug(
                    f"[NEW TARGET] Траектория изменилась незначительно: "
                    f"текущая цель={current_target}, новая={optimal_x} (разница={abs(current_target - optimal_x)}px). "
                    f"Сохраняем текущую цель для стабильности."
                )
                optimal_x = current_target

        # ✅ ЗАЩИТА ОТ ПЕРЕСТРЕЛА: если мяч уже очень близко к платформе (< 12 кадров),
        # НЕ меняем цель, даже если траектория изменилась. Платформа физически не успеет
        # переместиться на новую позицию до прилёта мяча.
        if distance_to_paddle_y > 0 and ball_vel_y > 0 and self.target_tracker.is_target_set():
            current_target = self.target_tracker.get_target_position()
            if current_target is not None:
                current_paddle_speed = getattr(self.config.paddle, 'speed', 60)
                time_to_paddle_new = distance_to_paddle_y / ball_vel_y
                distance_to_new_target = abs(optimal_x - current_x)
                frames_needed = distance_to_new_target / current_paddle_speed if current_paddle_speed > 0 else 999
                if time_to_paddle_new > 0 and frames_needed > time_to_paddle_new * 1.5:
                    self._logger.debug(
                        f"[NEW TARGET] Мяч слишком близко (time_to_paddle={time_to_paddle_new:.1f}), "
                        f"НОВЫЙ target={optimal_x} НЕ ДОСТИЖИМ (нужно {frames_needed:.1f} кадров). "
                        f"Сохраняем текущую цель={current_target}."
                    )
                    optimal_x = current_target

        # КРИТИЧНО: Защита от зацикливания - если защищённый source, не перезаписываем его
        # Проверяем текущий источник позиции
        current_source = None
        if hasattr(self.target_tracker, "get_target_source"):
            current_source = self.target_tracker.get_target_source()

        # Защищённые источники - их нельзя перезаписывать без явной причины
        protected_sources = (
            "last_brick_precision",
            "few_bricks",
            "precision",
            "final_brick",
        )
        is_protected = current_source in protected_sources

        use_original_source = False
        if is_protected:
            current_target = self.target_tracker.get_target_position()
            if current_target is not None:
                # Проверяем, если разница небольшая (менее 80px) - сохраняем старую позицию и source
                if abs(current_target - optimal_x) < PROTECTED_SOURCE_MAX_DIFF:
                    self._logger.debug(
                        f"[NEW TARGET] Защита от зацикливания: сохраняем {current_source} позицию {current_target:.1f} "
                        f"(новая={optimal_x:.1f}, разница={abs(current_target - optimal_x):.1f}px < 80px)"
                    )
                    optimal_x = current_target
                    use_original_source = True
                else:
                    # Если разница большая - проверяем, был ли сброс недавно
                    reset_interval = getattr(
                        self.separation_zone_tracker,
                        "MIN_RESET_INTERVAL",
                        MIN_RESET_INTERVAL,
                    )
                    frames_since = 0
                    reset_reason = getattr(
                        self.separation_zone_tracker, "last_reset_reason", None
                    )

                    # ✅ ИСКЛЮЧЕНИЕ: Если последний сброс был по причине близости к стенке - разрешаем немедленный перезапись цели
                    # Это предотвращает гонку условий и зацикливание
                    if reset_reason == "wall_proximity":
                        self._logger.debug(
                            f"[NEW TARGET] Разрешён перезапись цели после сброса у стенки, сбрасываем защиту"
                        )
                    else:
                        if hasattr(self.separation_zone_tracker, "target_reset_frame"):
                            try:
                                import pygame

                                frames_since = (
                                    pygame.time.get_ticks()
                                    - self.separation_zone_tracker.target_reset_frame
                                )
                            except Exception:
                                pass

                        if frames_since < reset_interval:
                            self._logger.debug(
                                f"[NEW TARGET] Защита от зацикливания: игнорируем новую позицию {optimal_x:.1f}, "
                                f"сохраняем {current_source}={current_target:.1f} (сброс был {frames_since}ms назад)"
                            )
                            optimal_x = current_target
                            use_original_source = True
                    # Если сброс был давно - разрешаем новую позицию и source

        # Используем либо original source, либо new_target
        source_to_use = current_source if use_original_source else "new_target"

        optimal_x = self._clamp_paddle_position(int(optimal_x))

        # Сохраняем для anti-overshoot на следующем кадре
        self._last_anti_overshoot_target = optimal_x

        self.target_tracker.set_target_position(
            optimal_x, source_to_use, self._logger, current_x
        )

        distance = optimal_x - current_x
        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, abs(distance), paddle_speed, False
        )

        # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Платформа не останавливается пока мяч не достиг её!
        # Проблема: при distance < tolerance платформа останавливалась, но мяч ещё летел
        # и мог удариться о кирпич - платформа не успевала среагировать
        #
        # Новая логика: проверяем time_to_paddle - если мяч далеко, продолжаем движение
        # Платформа останавливается ТОЛЬКО если:
        # 1. distance < tolerance И
        # 2. time_to_paddle < 2 (мяч практически у платформы)

        # ✅ ДВИЖЕНИЕ С ДЕДБЭНДОМ: не двигаться на 1-2px чтобы избежать осцилляции
        deadband = 2
        if abs(distance) <= deadband:
            return 0

        movement = 1 if distance > 0 else (-1 if distance < 0 else 0)

        # Останавливаемся ТОЛЬКО если мяч уже коснулся платформы
        if ball_y >= paddle_y or (
            time_to_paddle < 0.3 and time_to_paddle > 0 and abs(distance) <= 2
        ):
            return 0

        self._logger.debug(
            f"[NEW TARGET] Движение: {movement}, current={current_x:.1f}, target={optimal_x:.1f}, distance={abs(distance):.1f}px, time_to_paddle={time_to_paddle:.1f}"
        )
        return movement

    def _handle_fixed_target(
        self,
        current_x: int,
        paddle_speed: int,
        ball_y: float,
        ball_vel_y: float,
        zones: Dict[str, float],
    ) -> Optional[int]:
        """
        Обрабатывает движение к зафиксированной целевой позиции.

        Args:
            current_x: Текущая X-координата платформы
            paddle_speed: Скорость движения платформы
            ball_y: Y-координата мяча
            ball_vel_y: Y-скорость мяча
            zones: Словарь с границами зон

        Returns:
            Смещение платформы или None, если позиция не зафиксирована
        """
        # ✅ Гипотеза #19: УДАР КРАЕМ ПЛАТФОРМЫ — проверяется ПЕРВЫМ.
        # Действует независимо от emergency_loop_exit_enabled.
        # Когда loop prevention устанавливает edge_hit_target, платформа
        # едет в эту позицию (landing_x ± half_paddle*0.88), чтобы мяч
        # ударился о край и получил max горизонтальную скорость.
        edge_hit_target = self.loop_prevention_system.get("edge_hit_target")
        if edge_hit_target is not None:
            distance = abs(edge_hit_target - current_x)
            if distance <= 3:
                self._logger.debug(
                    f"[EDGE HIT #19] Достигнут edge_hit_target={edge_hit_target}, "
                    f"ждём удар мяча. current_x={current_x}"
                )
                return 0
            movement = 1 if edge_hit_target > current_x else -1
            self._logger.debug(
                f"[EDGE HIT #19] Движение к edge_hit_target={edge_hit_target}: "
                f"dist={distance:.0f} dir={movement}"
            )
            return self._validate_movement(movement)

        # ✅ Anti-stuck cooldown: если ANTI-STUCK недавно сбросил цель (последние 5 кадров),
        # блокируем emergency loop exit — он снова установит неправильную цель.
        anti_stuck_cooldown = self.loop_prevention_system.get("_anti_stuck_cooldown", 0)
        if anti_stuck_cooldown > 0:
            self.loop_prevention_system["_anti_stuck_cooldown"] = anti_stuck_cooldown - 1

        # ✅ Emergency loop exit — проверяется ДО is_target_set()!
        # Раньше emergency exit проверялся ПОСЛЕ is_target_set(), из-за чего после
        # reset_target_position() (вызванного wall check) is_target_set() возвращал False,
        # и emergency exit был мёртвым кодом (никогда не достижим).
        emergency_loop_exit = self.loop_prevention_system.get("emergency_loop_exit", False)
        emergency_enabled = True
        if hasattr(self, '_get_setting'):
            emergency_enabled = self._get_setting("emergency_loop_exit_enabled")
        if emergency_loop_exit and emergency_enabled and anti_stuck_cooldown == 0:
            return self._process_emergency_exit(current_x)

        if not self.target_tracker.is_target_set():
            return None

        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            return None

        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start and ball_vel_y > 0
        )

        # Вычисляем time_to_paddle ДО блока проверок, чтобы использовать
        # для запрета смены цели на последних 5 кадрах
        paddle_y = self.current_game_state.paddle_position.y
        _d2p = paddle_y - ball_y if ball_y < paddle_y else 0
        _time_to_paddle_early = (
            _d2p / ball_vel_y if ball_vel_y > 0 and _d2p > 0 else float("inf")
        )
        if self.current_game_state:
            current_vel_x = (
                self.current_game_state.ball_velocity.x
                if hasattr(self.current_game_state, "ball_velocity")
                else 0
            )

            ball_x = self.current_game_state.ball_position.x
            ball_radius = getattr(self.config, "ball", None)
            ball_radius = (
                ball_radius.radius
                if ball_radius and hasattr(ball_radius, "radius")
                else DEFAULT_BALL_RADIUS
            )
            distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
            time_to_paddle = (
                distance_to_paddle_y / ball_vel_y
                if ball_vel_y > 0 and distance_to_paddle_y > 0
                else float("inf")
            )
            # ✅ FIX #1: Анти-залипание. Проверяем что мяч УЖЕ ПРОШЁЛ МИМО цели
            # и удаляется от неё (vel_x указывает В СТОРОНУ от цели).
            # НЕ срабатывает когда мяч летит к стене — цель на противоположной
            # стороне экрана это КОРРЕКТНО (ожидание отскока от стены).
            if (
                self.target_tracker.is_target_set()
                and ball_vel_y > 0
                and distance_to_paddle_y > 50
                and time_to_paddle > 2
            ):
                target_pos_check = self.target_tracker.get_target_position()
                if target_pos_check is not None:
                    # Мяч прошёл мимо цели: ball_x > target при vel_x > 0 (удаление вправо)
                    # или ball_x < target при vel_x < 0 (удаление влево)
                    ball_past_target = (current_vel_x > 0 and ball_x > target_pos_check + 30) or \
                                       (current_vel_x < 0 and ball_x < target_pos_check - 30)
                    if ball_past_target:
                        self._logger.warning(
                            f"[ANTI-STUCK] Мяч прошёл мимо цели и удаляется! "
                            f"ball_x={ball_x:.0f} vel_x={current_vel_x:.1f} "
                            f"target={target_pos_check:.0f}. Сброс цели."
                        )
                        self.target_tracker.reset_target_position()
                        self.loop_prevention_system["_anti_stuck_cooldown"] = 5
                        return None

            # ✅ Запись #20: ЗАМОРОЗКА ЦЕЛИ при time_to_paddle < 5.
            # Когда мяч за 3-5 кадров от платформы, любая смена цели (vel_x flip,
            # wall bounce, brick bounce) гарантированно приводит к пролёту:
            # платформа не успевает пересечь экран за 1-2 кадра.
            # Блокируем только сброс цели (return None), но движение к
            # текущей цели разрешено — платформа может доехать до цели.
            WALL_BOUNCE_THRESHOLD = 3.5
            target_frozen = (
                time_to_paddle != float("inf")
                and 0 < time_to_paddle < 5
                and self.target_tracker.is_target_set()
            )
            if target_frozen:
                self._logger.debug(
                    f"[FIXED TARGET FREEZE] time_to_paddle={time_to_paddle:.1f} < 5, "
                    f"ЗАМОРОЖЕНА цель={self.target_tracker.get_target_position():.0f}."
                    f"Сброс цели заблокирован до удара мяча."
                )

            if time_to_paddle != float("inf") and time_to_paddle > 0 and not target_frozen:
                if current_vel_x > 0:
                    wall_debounce_key = "_wall_check_debounce_right"
                    wall_debounce = self.loop_prevention_system.get(wall_debounce_key, 0)
                    if wall_debounce > 0:
                        self.loop_prevention_system[wall_debounce_key] = wall_debounce - 1
                    else:
                        distance_to_right_wall = self.screen_width - ball_radius - ball_x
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
                                self.loop_prevention_system[wall_debounce_key] = 5
                                self._logger.debug(
                                    f"[FIXED TARGET WALL CHECK] Мяч очень близко к правой стене! "
                                    f"time_to_wall={time_to_right_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                    f"сбрасываем цель для пересчета (wall debounce 5)"
                                )
                                self.separation_zone_tracker.last_reset_reason = "wall_proximity"
                                self.target_tracker.reset_target_position()
                                self.target_tracker.update_saved_velocity(current_vel_x)
                                return None

                elif current_vel_x < 0:
                    wall_debounce_key = "_wall_check_debounce_left"
                    wall_debounce = self.loop_prevention_system.get(wall_debounce_key, 0)
                    if wall_debounce > 0:
                        self.loop_prevention_system[wall_debounce_key] = wall_debounce - 1
                    else:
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
                                self.loop_prevention_system[wall_debounce_key] = 5
                                self._logger.debug(
                                    f"[FIXED TARGET WALL CHECK] Мяч очень близко к левой стене! "
                                    f"time_to_left_wall={time_to_left_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                    f"сбрасываем цель для пересчета (wall debounce 5)"
                                )
                                self.separation_zone_tracker.last_reset_reason = "wall_proximity"
                                # ⛔ НЕ вызываем reset_target_position() — сохраняем 30px защиту
                                self.target_tracker.update_saved_velocity(current_vel_x)
                                return None

            # ✅ ОТСЛЕЖИВАНИЕ ТРАЕКТОРИИ: проверяем изменение vel_x ОТНОСИТЕЛЬНО предыдущего кадра.
            # Когда мяч отскакивает от кирпича, vel_x может измениться на 1-3px/кадр.
            # ⚠ Должно быть ДО update_saved_velocity, иначе сравниваем с самим собой.
            prev_saved_vel_x = self.target_tracker.get_saved_velocity()
            vel_x_changed = (
                prev_saved_vel_x is not None
                and isinstance(prev_saved_vel_x, (int, float))
                and abs(current_vel_x - prev_saved_vel_x) > 1.0
            )
            if vel_x_changed and not target_frozen:
                # ✅ Сброс edge_hit_target после отскока мяча
                if self.loop_prevention_system.get("edge_hit_target") is not None:
                    self.loop_prevention_system["edge_hit_target"] = None
                    self._logger.debug(
                        f"[EDGE HIT #19] Сброшен edge_hit_target после bounce. "
                        f"vel_x {prev_saved_vel_x:.1f} -> {current_vel_x:.1f}"
                    )
                self._logger.debug(
                    f"[FIXED TARGET] Траектория изменилась: vel_x {prev_saved_vel_x:.1f} -> {current_vel_x:.1f}, "
                    f"сбрасываем цель для пересчета"
                )
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None

            self.target_tracker.update_saved_velocity(current_vel_x)

            brick_bounce_detected_here = False
            if (
                self._last_ball_position is not None
                and self._last_ball_velocity is not None
            ):
                last_vel_y = self._last_ball_velocity.y
                vel_y_direction_change = last_vel_y > 0 and ball_vel_y < 0
                position_change = abs(ball_x - self._last_ball_position.x)
                y_change = ball_y - self._last_ball_position.y
                vel_y_change = abs(ball_vel_y - last_vel_y)

                if ball_y > 30:
                    if (
                        vel_y_direction_change
                        or (position_change > 15 and y_change < -3)
                        or (vel_y_change > 5 and y_change < -3)
                    ):
                        vel_x_change = abs(current_vel_x - self._last_ball_velocity.x)
                        if vel_x_change < 15 or vel_y_direction_change:
                            brick_bounce_detected_here = True
                            self._logger.debug(
                                "[FIXED TARGET] Обнаружен отскок от блока! Сбрасываем зафиксированную цель"
                            )

            if not target_frozen and self.target_tracker.check_wall_bounce(current_vel_x):
                # ✅ [HYPOTHESIS #1] Отскок от стены обнаружен — сбрасываем цель
                # принудительно (force=True, игнорируя 50ms debounce).
                # Без этого reset _set_new_target видит is_target_set()=True
                # и сразу возвращает None (строка 116), не пересчитывая цель.
                self.separation_zone_tracker.last_reset_reason = "wall_bounce"
                self.target_tracker.reset_target_position(force=True)
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None
            elif not target_frozen and brick_bounce_detected_here:
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None

        if not target_frozen and self.target_tracker.is_target_set():
            brick_bounce_detected_immediate = self._detect_brick_bounce()

            if brick_bounce_detected_immediate:
                self._logger.debug(
                    "[FIXED TARGET] [IMMEDIATE BOUNCE CHECK] "
                    "Обнаружен отскок от блока при наличии зафиксированной цели!"
                )
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                return None

        last_vel_y = self.separation_zone_tracker.last_ball_vel_y
        if not target_frozen and last_vel_y is not None and last_vel_y > 0 and ball_vel_y < 0:
            self._logger.debug(
                "[FIXED TARGET] [EARLY BOUNCE DETECTION] Мяч отскочил от верхней границы! "
                "vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх)"
            )
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            self.separation_zone_tracker.ball_moving_downward_last_frame = False
            return None

        if (
            last_vel_y is not None
            and last_vel_y <= 0
            and ball_vel_y > 0
            and in_separation_zone
        ):
            self._logger.debug(
                "[DIRECTION CHANGE] Мяч сменил направление с вверх (vel_y={last_vel_y:.1f}) "
                "на вниз (vel_y={ball_vel_y:.1f})"
            )
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
            self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
            return None

        self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
        if ball_vel_y > 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = True
        elif ball_vel_y <= 0:
            self.separation_zone_tracker.ball_moving_downward_last_frame = False

        current_target = self.target_tracker.get_target_position()

        # ✅ ДОБАВЛЕНЫ ОТЛАДОЧНЫЕ ЛОГИ ДЛЯ ДИАГНОЗА:
        target_set_status = self.target_tracker.is_target_set()
        self._logger.debug(
            f"[DEBUG FINAL ZONE] Вход в _handle_fixed_target: target_set={target_set_status}, current_target={current_target}"
        )

        if current_target is None:
            self._logger.debug(
                "[FIXED TARGET] Цель не установлена — возвращаем None для _set_new_target"
            )
            return None

        # Определяем in_final_intercept_zone (используется для диагностики)
        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        in_final_intercept_zone = (
            ball_vel_y > 0 and 0 <= distance_to_paddle_y <= FINAL_INTERCEPT_DISTANCE_PX
        )

        # ЛОГИРОВАНИЕ ПОЛОЖЕНИЯ ПЛАТФОРМЫ ПРИ ДВИЖЕНИИ МЯЧА В ЗОНЕ РАЗДЕЛЕНИЯ
        if in_separation_zone or in_final_intercept_zone:
            import time as _t
            _now = _t.time()
            _last_log = getattr(self, '_paddle_diag_last_log', 0.0)
            if _now - _last_log >= 0.2:
                self._paddle_diag_last_log = _now
                _ball_vx = current_vel_x if self.current_game_state else 0
                self._logger.info(
                    f"[PADDLE DIAG] ball_y={ball_y:.0f} ball_vx={_ball_vx:.1f} "
                    f"paddle_x={current_x} target={current_target} "
                    f"dist={abs(current_target - current_x)} "
                    f"dir={'L' if current_target < current_x else 'R' if current_target > current_x else '='}"
                )

        if self.current_game_state:
            current_source = (
                self.target_tracker.get_target_source()
                if hasattr(self.target_tracker, "get_target_source")
                else None
            )

            # ✅ ИСПРАВЛЕНИЕ v5.4: Удалён блок "direct_prediction", который перезаписывал
            # цель на каждом кадре при отклонении > 50px. Это вызывало осцилляцию:
            # симуляция траектории даёт разные результаты каждый кадр из-за разного
            # time_to_paddle → target меняется каждый кадр → платформа дёргается.
            # Теперь цель меняется ТОЛЬКО через final_zone_live_recalc (когда мяч
            # близко к платформе) или через _set_new_target (после возврата None).
            # Дублирующийся wall check (THRESHOLD=3) удалён — первый wall check
            # (THRESHOLD=3.5, строка 447) строго шире и обрабатывает все случаи (НЗ1).

            self.target_tracker.update_saved_velocity(current_vel_x)

        target_pos = int(current_target)

        # Стабилизация target: если новое значение отличается от предыдущего < STABILITY_THRESHOLD,
        # сохраняем старый target. Это подавляет джиттер из-за флуктуаций trajectory predictor.
        if hasattr(self, '_prev_fixed_target'):
            prev = self._prev_fixed_target
            if abs(target_pos - prev) < TARGET_STABILITY_THRESHOLD and abs(current_x - prev) < TARGET_STABILITY_THRESHOLD * 3:
                target_pos = prev
        self._prev_fixed_target = target_pos

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        target_pos = self._clamp_paddle_position(target_pos)

        distance_to_target = abs(current_x - target_pos)

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        is_critical = (
            distance_to_paddle_y < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )

        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, distance_to_target, paddle_speed, is_critical
        )

        self._logger.debug(
            f"[FIXED TARGET] current_x={current_x:.1f}, target_pos={target_pos:.1f}, "
            f"distance={distance_to_target:.1f}px, tolerance={tolerance}"
        )

        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        def _finalize_and_return(movement_value: int) -> int:
            self._update_loop_tracking(movement_value, int(current_x), int(target_pos))
            self._update_smoothness_tracking(movement_value, current_x)
            return movement_value

        # ✅ ГИСТЕРЕЗИС: после того как платформа достигла tolerance-зоны,
        # она НЕ двигается обратно, пока отклонение не превысит HYSTERESIS_MULT × tolerance.
        # Это подавляет высокочастотные осцилляции 1-3px вокруг цели.
        hysteresis_threshold = tolerance * (HYSTERESIS_MULT if getattr(self, '_fixed_target_was_settled', False) else 1)

        if distance_to_target <= hysteresis_threshold:
            self._fixed_target_was_settled = True
            if ball_y >= paddle_y:
                self._logger.debug("[FIXED TARGET] Мяч достиг платформы, возвращаем 0")
                return _finalize_and_return(0)

            # ✅ [HYPOTHESIS #1] Safety net: платформа УЖЕ достигла цели (settled),
            # но мяч всё ещё не на платформе. Проверяем, не изменилась ли
            # траектория мяча (wall/ceiling bounce) пока мы стояли на месте.
            # Если saved_vel_x отличается от current_vel_x — сбрасываем цель
            # принудительно, чтобы _set_new_target пересчитал её.
            saved_vx = self.target_tracker.get_saved_velocity()
            if saved_vx is not None and current_vel_x is not None and not target_frozen:
                vel_x_divergence = abs(current_vel_x - saved_vx)
                if vel_x_divergence > 1.0:
                    self._logger.warning(
                        f"[HYPOTHESIS #1] Платформа достигла цели, но траектория мяча изменилась! "
                        f"saved_vel_x={saved_vx:.1f} -> current_vel_x={current_vel_x:.1f} "
                        f"(divergence={vel_x_divergence:.1f}px). Сбрасываем цель для пересчёта."
                    )
                    self.separation_zone_tracker.last_reset_reason = "settled_trajectory_change"
                    self.target_tracker.reset_target_position(force=True)
                    self.target_tracker.update_saved_velocity(current_vel_x)
                    return None

            self._logger.debug("[FIXED TARGET] Платформа близко к цели, возвращаем 0")
            return _finalize_and_return(0)

        self._fixed_target_was_settled = False

        # distance_to_target > hysteresis_threshold — двигаемся к цели
        movement = (
            1 if target_pos > current_x else (-1 if target_pos < current_x else 0)
        )
        if movement != 0:
            self._log_paddle_movement(
                current_x, target_pos, "moving_to_fixed_target", 1.0
            )
            self._logger.debug(
                f"[FIXED TARGET] Движение: {movement}, distance={distance_to_target:.1f}px"
            )
            return _finalize_and_return(movement)

        self._logger.debug(
            "[FIXED TARGET] Цель совпадает с позицией, возвращаем 0"
        )
        return _finalize_and_return(0)

    def _process_emergency_exit(self, current_x: int) -> int:
        """Обрабатывает аварийный выход из цикла (emergency loop exit).
        
        Уводит платформу в противоположный угол от мяча, чтобы принудительно
        пропустить мяч и выйти из мёртвого цикла платформа-потолок.
        
        ✅ ИСПРАВЛЕНИЕ v5.5: Платформа ОСТАЁТСЯ в emergency-позиции минимум
        120 кадров (2 секунды), чтобы мяч гарантированно пролетел мимо.
        Раньше emergency очищался сразу по достижении цели — paddle возвращался
        к мячу и emergency не успевал сработать (ball never dropped).
        
        ✅ ИСПРАВЛЕНИЕ: Эскалация времени удержания — каждый последующий
        emergency exit держит платформу дольше (120, 180, 240, 300 кадров),
        чтобы разорвать устойчивый цикл осцилляции даже после рестарта игры.
        emergency_exit_count сохраняется между жизнями (сбрасывается только при
        сбитии блока или полной победе).
        """
        emergency_target = self.loop_prevention_system.get("emergency_target_position")
        
        if emergency_target is not None:
            hold_key = "emergency_hold_frames"
            hold_frames = self.loop_prevention_system.get(hold_key, 120)
            
            if not getattr(self, '_emergency_log_guard', False):
                exit_count = self.loop_prevention_system.get("emergency_exit_count", 0)
                self._logger.critical(
                    f"[EMERGENCY LOOP EXIT] ПРИНУДИТЕЛЬНЫЙ ПРОМАХ #{exit_count}: "
                    f"{emergency_target}px, hold={hold_frames} frames"
                )
                self._emergency_log_guard = True
            
            corrected_target = self._clamp_paddle_position(int(emergency_target))
            self.target_tracker.set_target_position(
                corrected_target, "emergency_loop_exit", self._logger, current_x
            )
            target_pos = int(corrected_target)
            movement = (
                1 if target_pos > current_x else (-1 if target_pos < current_x else 0)
            )
            if movement != 0:
                self._update_loop_tracking(movement, int(current_x), int(target_pos))
                self._update_smoothness_tracking(movement, current_x)
                return movement
            
            # ✅ Цель достигнута — ДЕРЖИМ позицию пока hold_frames не истечёт
            # ИЛИ мяч не пролетит мимо платформы.
            # Это гарантирует, что emergency exit реально пропустит мяч.
            hold_frames -= 1
            self.loop_prevention_system[hold_key] = hold_frames
            
            ball_passed = False
            if self.current_game_state:
                ball_y = self.current_game_state.ball_position.y
                paddle_y = self.current_game_state.paddle_position.y
                ball_passed = ball_y > paddle_y
            
            if hold_frames <= 0 or ball_passed:
                self.loop_prevention_system["emergency_loop_exit"] = False
                self.loop_prevention_system["emergency_target_position"] = None
                self._emergency_log_guard = False
                self.loop_prevention_system.pop(hold_key, None)
                # Эскалируем счётчик и время удержания для следующего emergency
                exit_count = self.loop_prevention_system.get("emergency_exit_count", 0) + 1
                self.loop_prevention_system["emergency_exit_count"] = exit_count
                # Увеличиваем hold на 60 кадров за каждое срабатывание (макс 300 = 5 сек)
                next_hold = min(120 + exit_count * 60, 300)
                self.loop_prevention_system[hold_key] = next_hold
                if hasattr(self, "_logger"):
                    self._logger.critical(
                        f"[EMERGENCY LOOP EXIT] Завершён #{exit_count}. "
                        f"{'Мяч пролетел мимо' if ball_passed else 'Таймаут hold_frames'}. "
                        f"Следующий hold={next_hold} frames"
                    )
            
            return 0
        
        # Если emergency_target не задан - выходим из emergency режима
        self.loop_prevention_system["emergency_loop_exit"] = False
        self.loop_prevention_system["emergency_target_position"] = None
        self._emergency_log_guard = False
        return 0
