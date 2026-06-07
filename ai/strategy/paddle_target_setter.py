"""
_set_new_target mixin extracted from PaddleMovementAdaptiveMixin.
"""

from .paddle_constants import *


class PaddleTargetSetterMixin:
    """Mixin for _set_new_target logic."""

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
        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start
            and ball_vel_y > 0
        )

        # ✅ АДАПТИВНОЕ РАННЕЕ ПРЕДСКАЗАНИЕ: Разные пороги для разных скоростей
        ball_speed = abs(ball_vel_y) if ball_vel_y > 0 else 0
        early_zone_start = self._get_adaptive_early_zone_start(
            ball_speed, separation_zone_start
        )
        in_early_zone = (
            early_zone_start <= ball_y < separation_zone_start
            and ball_vel_y > 0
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
            ball_vel_y > 0
            and 0 <= distance_to_paddle_y <= FINAL_INTERCEPT_DISTANCE_PX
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
                        vel_x_change = abs(
                            current_vel_x - self._last_ball_velocity.x
                        )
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
                        if self.current_game_state and hasattr(
                            self.current_game_state, "ball_velocity"
                        ):
                            current_vel_x = (
                                self.current_game_state.ball_velocity.x
                            )
                            saved_vel_x = (
                                self.target_tracker.get_saved_velocity()
                            )
                            if (
                                saved_vel_x is not None
                                and abs(current_vel_x - saved_vel_x) > 1.0
                            ):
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
                            if hasattr(
                                self.current_game_state, "ball_velocity"
                            )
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
                            bricks_remaining = (
                                len(self.current_game_state.remaining_bricks)
                                if self.current_game_state
                                else 999
                            )
                            precision_threshold = getattr(
                                self.config, "precision_priority_threshold", 10
                            )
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
        emergency_loop_exit = self.loop_prevention_system.get(
            "emergency_loop_exit", False
        )
        emergency_enabled = True
        if hasattr(self, "_get_setting"):
            emergency_enabled = self._get_setting(
                "emergency_loop_exit_enabled"
            )
        if emergency_loop_exit and emergency_enabled:
            return self._process_emergency_exit(current_x)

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
        _last_target = getattr(self, "_last_anti_overshoot_target", None)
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
            if (
                current_target is not None
                and abs(current_target - optimal_x)
                < TARGET_STABILITY_THRESHOLD
            ):
                self._logger.debug(
                    f"[NEW TARGET] Траектория изменилась незначительно: "
                    f"текущая цель={current_target}, новая={optimal_x} (разница={abs(current_target - optimal_x)}px). "
                    f"Сохраняем текущую цель для стабильности."
                )
                optimal_x = current_target

        # ✅ ЗАЩИТА ОТ ПЕРЕСТРЕЛА: если мяч уже очень близко к платформе (< 12 кадров),
        # НЕ меняем цель, даже если траектория изменилась. Платформа физически не успеет
        # переместиться на новую позицию до прилёта мяча.
        if (
            distance_to_paddle_y > 0
            and ball_vel_y > 0
            and self.target_tracker.is_target_set()
        ):
            current_target = self.target_tracker.get_target_position()
            if current_target is not None:
                current_paddle_speed = getattr(self.config.paddle, "speed", 60)
                time_to_paddle_new = distance_to_paddle_y / ball_vel_y
                distance_to_new_target = abs(optimal_x - current_x)
                frames_needed = (
                    distance_to_new_target / current_paddle_speed
                    if current_paddle_speed > 0
                    else 999
                )
                if (
                    time_to_paddle_new > 0
                    and frames_needed > time_to_paddle_new * 1.5
                ):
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
                        if hasattr(
                            self.separation_zone_tracker, "target_reset_frame"
                        ):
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
