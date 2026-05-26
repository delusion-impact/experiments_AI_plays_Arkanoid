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
MIN_RESET_INTERVAL: int = 150
WALL_BOUNCE_THRESHOLD: float = 3.0
CRITICAL_DISTANCE_PX: int = 15
CRITICAL_PROXIMITY_PX: int = 50
EDGE_THRESHOLD_PX: int = 100
TIME_CRITICAL_STOP: float = 3.0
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
                        # [AB_FIX] В финальной зоне не держим "старую" цель.
                        # Даже небольшое изменение траектории у стен/кирпичей
                        # здесь приводит к заметному промаху.
                        self._logger.debug(
                            f"[AB_FIX][FINAL ZONE][NEW TARGET] "
                            f"ball_y={ball_y:.1f}, dist_to_paddle={distance_to_paddle_y:.1f}px -> "
                            f"принудительный reset target и live-пересчет"
                        )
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
                # ✅ ИСПРАВЛЕНИЕ v5.2: Если после пересчёта target всё ещё равен current_x,
                # но мяч находится далеко от платформы — используем ball_x напрямую.
                # Это предотвращает BALL LOST с distance_to_optimal=0 (платформа стоит,
                # так как думает что уже на месте, а мяч в 69px от неё).
                if abs(optimal_x - current_x) < 2:
                    ball_x = self.current_game_state.ball_position.x
                    half_paddle = self.paddle_width // 4
                    if abs(optimal_x - ball_x) > half_paddle:
                        optimal_x = int(ball_x)
                        self._logger.debug(
                            f"[NEW TARGET] FORCE: ball_x={ball_x:.0f} далеко от current_x={current_x}, "
                            f"используем ball_x как цель вместо {optimal_x}"
                        )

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

        # ✅ ✅ ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Платформа НИКОГДА не останавливается пока мяч не достиг её!
        # Убрано условие остановки по tolerance. Платформа двигается к цели до самого последнего момента.
        # Это полностью устраняет зацикливание движения из стороны в сторону!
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
        # ✅ Emergency loop exit — проверяется ПЕРВЫМ, ДО is_target_set()!
        # Раньше emergency exit проверялся ПОСЛЕ is_target_set(), из-за чего после
        # reset_target_position() (вызванного wall check) is_target_set() возвращал False,
        # и emergency exit был мёртвым кодом (никогда не достижим).
        emergency_loop_exit = self.loop_prevention_system.get("emergency_loop_exit", False)
        emergency_enabled = True
        if hasattr(self, '_get_setting'):
            emergency_enabled = self._get_setting("emergency_loop_exit_enabled")
        if emergency_loop_exit and emergency_enabled:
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

            WALL_BOUNCE_THRESHOLD = 3.5

            if time_to_paddle != float("inf") and time_to_paddle > 0:
                if current_vel_x > 0:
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
                            self._logger.debug(
                                f"[FIXED TARGET WALL CHECK] Мяч очень близко к правой стене! "
                                f"time_to_wall={time_to_right_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                f"сбрасываем цель для пересчета"
                            )
                            # ✅ ИСПРАВЛЕНИЕ v5.1: Устанавливаем причину сброса ДО reset_target_position()
                            self.separation_zone_tracker.last_reset_reason = "wall_proximity"
                            self.target_tracker.reset_target_position()
                            self.target_tracker.update_saved_velocity(current_vel_x)
                            return None

                    elif current_vel_x < 0:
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
                                self._logger.debug(
                                    f"[FIXED TARGET WALL CHECK] Мяч очень близко к левой стене! "
                                    f"time_to_left_wall={time_to_left_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                    f"сбрасываем цель для пересчета"
                                )
                                # ✅ ИСПРАВЛЕНИЕ v5.1: Устанавливаем причину сброса ДО reset_target_position()
                                self.separation_zone_tracker.last_reset_reason = "wall_proximity"
                                self.target_tracker.reset_target_position()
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

            if self.target_tracker.check_wall_bounce(current_vel_x):
                # ✅ ИСПРАВЛЕНИЕ: НЕ вызываем reset_target_position(), так как он блокирует
                # последующую установку цели через target_reset_frame (RULE VIOLATION BLOCKED).
                # Вместо этого сразу возвращаем None, чтобы _set_new_target установил новую цель.
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None
            elif brick_bounce_detected_here:
                # ✅ ИСПРАВЛЕНИЕ: НЕ вызываем reset_target_position(), так как он блокирует
                # последующую установку цели через target_reset_frame (RULE VIOLATION BLOCKED).
                # Вместо этого сразу возвращаем None, чтобы _set_new_target установил новую цель.
                self.target_tracker.update_saved_velocity(current_vel_x)
                return None

        if self.target_tracker.is_target_set():
            brick_bounce_detected_immediate = self._detect_brick_bounce()

            if brick_bounce_detected_immediate:
                self._logger.debug(
                    "[FIXED TARGET] [IMMEDIATE BOUNCE CHECK] "
                    "Обнаружен отскок от блока при наличии зафиксированной цели! "
                    "Немедленно сбрасываем целевую позицию и возвращаемся для пересчета"
                )
                self.target_tracker.reset_target_position()
                self.separation_zone_tracker.last_ball_vel_y = ball_vel_y
                return None

        last_vel_y = self.separation_zone_tracker.last_ball_vel_y
        if last_vel_y is not None and last_vel_y > 0 and ball_vel_y < 0:
            self._logger.debug(
                f"[FIXED TARGET] [EARLY BOUNCE DETECTION] Мяч отскочил от верхней границы! "
                f"vel_y изменился с {last_vel_y:.1f} (вниз) на {ball_vel_y:.1f} (вверх), "
                f"сбрасываем целевую позицию и немедленно пересчитываем"
            )
            self.target_tracker.reset_target_position()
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
                f"[DIRECTION CHANGE] Мяч сменил направление с вверх (vel_y={last_vel_y:.1f}) "
                f"на вниз (vel_y={ball_vel_y:.1f}), сбрасываем целевую позицию"
            )
            self.target_tracker.reset_target_position()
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
                "[DEBUG FINAL ZONE] Цель не установлена, но мы НЕ возвращаемся - выполняем live обновление!"
            )
            # ❗ НЕ возвращаемся None! Потому что даже без установленной цели
            # мы ВСЕГДА должны выполнить финальное обновление в критической зоне

        # [AB_FIX] Финальная зона перехвата:
        # обновляем target каждый кадр по "живому" предсказанию.
        # Это ключевая правка для кейсов:
        #   - [BALL LOST] offset=68px, distance_to_optimal=0px
        #   - [BALL LOST] offset=83px, distance_to_optimal=2px
        # где платформа успевала к старой цели, но не к реальной точке падения.
        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        in_final_intercept_zone = (
            ball_vel_y > 0 and 0 <= distance_to_paddle_y <= FINAL_INTERCEPT_DISTANCE_PX
        )

        self._logger.debug(
            f"[DEBUG FINAL ZONE] ball_y={ball_y:.1f}, dist_to_paddle={distance_to_paddle_y:.1f}, in_final_zone={in_final_intercept_zone}"
        )

        # ✅ ИСПРАВЛЕНИЕ: Live-обновление цели только в двух случаях:
        # 1. Мяч в финальной зоне перехвата (< 140px от платформы) — последний момент
        # 2. Изменение траектории > 15px — значительное изменение (стена/кирпич)
        # НЕ обновляем цель на каждом кадре для всех расстояний: это приводит к
        # осцилляции платформы, так как симуляция полёта мяча даёт разные результаты
        # каждый кадр из-за float precision и разного time_to_paddle.
        if self.current_game_state:
            ball_y = self.current_game_state.ball_position.y
            paddle_y = self.current_game_state.paddle_position.y
            ball_vel_y = self.current_game_state.ball_velocity.y

            if ball_vel_y > 0:
                ball_x = self.current_game_state.ball_position.x
                ball_vel_x = self.current_game_state.ball_velocity.x
                ball_radius = 8

                time_to_paddle = (paddle_y - ball_y) / ball_vel_y
                min_x = ball_radius
                max_x = self.screen_width - ball_radius
                sim_x = ball_x
                sim_vx = ball_vel_x
                remaining = time_to_paddle

                while remaining > 0.01 and abs(sim_vx) > 0.001:
                    new_x = sim_x + sim_vx * remaining
                    if new_x < min_x:
                        t_wall = (sim_x - min_x) / abs(sim_vx) if sim_vx < 0 else 0
                        if 0 < t_wall < remaining:
                            sim_x = min_x
                            remaining -= t_wall
                            sim_vx = -sim_vx
                        else:
                            sim_x = new_x
                            break
                    elif new_x > max_x:
                        t_wall = (max_x - sim_x) / sim_vx if sim_vx > 0 else 0
                        if 0 < t_wall < remaining:
                            sim_x = max_x
                            remaining -= t_wall
                            sim_vx = -sim_vx
                        else:
                            sim_x = new_x
                            break
                    else:
                        sim_x = new_x
                        break

                live_target = int(sim_x)

                try:
                    brick_aiming_pos = self.get_optimal_paddle_position()
                    if brick_aiming_pos is not None:
                        brick_offset = int(brick_aiming_pos) - live_target
                        brick_offset = max(-60, min(60, brick_offset))
                        if abs(brick_offset) > 5:
                            live_target += brick_offset
                except Exception:
                    pass

                corrected_target = self._clamp_paddle_position(int(live_target))
                target_change = abs(corrected_target - current_target) if current_target is not None else 999

                do_update = False
                if in_final_intercept_zone:
                    do_update = True
                elif target_change > 15:
                    do_update = True

                if do_update:
                    self.target_tracker.set_target_position(
                        corrected_target,
                        "final_zone_live_recalc",
                        self._logger,
                        current_x,
                    )
                    current_target = corrected_target
                    self._logger.debug(
                        f"[FINAL FIX][LIVE TARGET UPDATE] "
                        f"time_to_meeting={(paddle_y - ball_y) / ball_vel_y if ball_vel_y > 0 else 0:.1f} кадров, "
                        f"in_final_zone={in_final_intercept_zone}, change={target_change:.0f}px, "
                        f"цель={current_target:.1f}px"
                    )
                else:
                    self._logger.debug(
                        f"[FINAL FIX][LIVE TARGET SKIP] "
                        f"in_final_zone={in_final_intercept_zone}, change={target_change:.0f}px, "
                        f"сохраняем цель={current_target:.1f}px"
                    )

                if current_target is None:
                    current_target = corrected_target

        if self.current_game_state:
            # ✅ [FINAL FIX] Если цель установлена из финальной зоны - полностью пропускаем ВСЕ проверки и перезаписи
            # Это абсолютный приоритет: когда до падения мяча <25 кадров - никакой код не должен трогать цель
            current_source = (
                self.target_tracker.get_target_source()
                if hasattr(self.target_tracker, "get_target_source")
                else None
            )

            # ✅ ИСПРАВЛЕНИЕ: Инициализируем predicted_landing_x ВСЕГДА, даже если current_source == "final_zone_live_recalc"
            intersection_point = (
                self.trajectory_predictor.predict_paddle_intersection(
                    self.current_game_state,
                    self.current_game_state.paddle_position.y,
                )
            )

            if intersection_point is None:
                predicted_landing_x = self._predict_exact_landing_position()
            else:
                predicted_landing_x = intersection_point.x

            if current_source == "final_zone_live_recalc":
                # ✅ Полностью отключаем ВСЕ проверки, фильтры, корректировки и перезаписи
                # Цель была вычислена как самая последняя актуальная позиция - не трогаем её
                self._logger.debug(
                    "[FINAL FIX] Цель установлена из final_zone_live_recalc - пропускаем все проверки и перезаписи"
                )
            else:
                # ⚠️ Защита источников цели удалена — live-обновление траектории
                # теперь работает на каждом кадре для всех расстояний, и защита
                # старой цели приводила к залипанию платформы на неактуальной позиции.

                if abs(current_target - predicted_landing_x) > 50:
                    self._logger.debug(
                        f"[FIXED TARGET] Целевая позиция ({current_target:.1f}px) не соответствует "
                        f"предсказанной позиции приземления ({predicted_landing_x:.1f}px, разница: {abs(current_target - predicted_landing_x):.1f}px), "
                        f"используем предсказанную позицию напрямую"
                    )
                    corrected_target = self._clamp_paddle_position(
                        int(predicted_landing_x)
                    )
                    self.target_tracker.set_target_position(
                        corrected_target, "direct_prediction", self._logger, current_x
                    )
                    current_target = corrected_target

                # ✅ Проверки стен и остальная логика выполняется только если это НЕ final_zone_live_recalc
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

                WALL_BOUNCE_THRESHOLD = 3

                if time_to_paddle != float("inf") and time_to_paddle > 0:
                    if current_vel_x > 0:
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
                                self._logger.debug(
                                    f"[FIXED TARGET WALL CHECK] Мяч очень близко к правой стене! "
                                    f"time_to_wall={time_to_right_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                    f"сбрасываем цель для пересчета"
                                )
                                # ✅ ИСПРАВЛЕНИЕ v3: Устанавливаем причину сброса ДО reset_target_position()
                                # Это позволяет _set_new_target() определить, что сброс был из-за стены,
                                # и НЕ блокировать новую позицию через protected_sources механизм.
                                # Без этого, source="final_zone_live_recalc" заставляет _set_new_target()
                                # сохранить СТАРУЮ цель (694) вместо НОВОЙ (724).
                                self.separation_zone_tracker.last_reset_reason = "wall_proximity"
                                self.target_tracker.reset_target_position()
                                self.target_tracker.update_saved_velocity(current_vel_x)
                                return None

                    elif current_vel_x < 0:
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
                                self._logger.debug(
                                    f"[FIXED TARGET WALL CHECK] Мяч очень близко к левой стене! "
                                    f"time_to_left_wall={time_to_left_wall:.1f} < {WALL_BOUNCE_THRESHOLD}, "
                                    f"сбрасываем цель для пересчета"
                                )
                                # ✅ ИСПРАВЛЕНИЕ v3: Устанавливаем причину сброса ДО reset_target_position()
                                # Это позволяет _set_new_target() определить, что сброс был из-за стены,
                                # и НЕ блокировать новую позицию через protected_sources механизм.
                                self.separation_zone_tracker.last_reset_reason = "wall_proximity"
                                self.target_tracker.reset_target_position()
                                self.target_tracker.update_saved_velocity(current_vel_x)
                                return None

            self.target_tracker.update_saved_velocity(current_vel_x)

        target_pos = int(current_target)

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        if (
            time_to_paddle != float("inf")
            and time_to_paddle > 0
            and distance_to_paddle_y < 15
            and self.current_game_state
        ):
            new_optimal_x = self.get_optimal_paddle_position()
            if new_optimal_x is not None:
                new_target_pos = int(new_optimal_x)
                new_target_pos = self._clamp_paddle_position(new_target_pos)
                distance_to_old_target = abs(current_x - target_pos)
                distance_to_new_target = abs(current_x - new_target_pos)

                if (
                    abs(new_target_pos - target_pos) > 10
                    or distance_to_new_target < distance_to_old_target - 5
                ):
                    self._logger.debug(
                        f"[FIXED TARGET] Динамическая корректировка: мяч близко (distance_to_paddle={distance_to_paddle_y:.1f}px), "
                        f"старая цель={target_pos:.1f}px, новая цель={new_target_pos:.1f}px"
                    )
                    target_pos = new_target_pos
                    self.target_tracker.set_target_position(
                        target_pos, "dynamic_correction", self._logger, current_x
                    )

        target_pos = self._clamp_paddle_position(target_pos)

        distance_to_target = abs(current_x - target_pos)
        ball_y = (
            self.current_game_state.ball_position.y if self.current_game_state else 0
        )
        paddle_y = (
            self.current_game_state.paddle_position.y if self.current_game_state else 0
        )
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0
        is_critical = (
            distance_to_paddle < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )

        # ✅ [FINAL FIX] Для источника final_zone_live_recalc полностью отключаем все ограничения
        current_source = (
            self.target_tracker.get_target_source()
            if hasattr(self.target_tracker, "get_target_source")
            else None
        )

        if current_source == "final_zone_live_recalc":
            tolerance = 0
        else:
            tolerance = self._get_adaptive_tolerance(
                ball_vel_y, distance_to_target, paddle_speed, is_critical
            )

        ball_y = (
            self.current_game_state.ball_position.y if self.current_game_state else 0
        )
        paddle_y = (
            self.current_game_state.paddle_position.y if self.current_game_state else 0
        )
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0

        is_critical = (
            distance_to_paddle < 50
            or target_pos < 100
            or target_pos > self.screen_width - 100
        )

        self._logger.debug(
            f"[FIXED TARGET] current_x={current_x:.1f}, target_pos={target_pos:.1f}, "
            f"distance={distance_to_target:.1f}px, tolerance={tolerance}"
        )

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        frames_available = (
            max(1, int(time_to_paddle)) if time_to_paddle != float("inf") else 999
        )

        def _finalize_and_return(movement_value: int) -> int:
            self._update_loop_tracking(movement_value, int(current_x), int(target_pos))
            self._update_smoothness_tracking(movement_value, current_x)
            return movement_value

        if distance_to_target <= tolerance:
            if ball_y >= paddle_y:
                self._logger.debug("[FIXED TARGET] Мяч достиг платформы, возвращаем 0")
                return _finalize_and_return(0)

            if time_to_paddle < 3 and time_to_paddle > 0:
                movement = (
                    1
                    if target_pos > current_x
                    else (-1 if target_pos < current_x else 0)
                )
                if movement != 0:
                    self._logger.debug(
                        f"[FIXED TARGET] Мяч близко (time={time_to_paddle:.1f}), продолжаем движение: {movement}"
                    )
                    return _finalize_and_return(movement)

            self._logger.debug("[FIXED TARGET] Платформа близко к цели, возвращаем 0")
            return _finalize_and_return(0)

        # distance_to_target > tolerance — ВСЕГДА двигаемся к цели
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
        
        ✅ ИСПРАВЛЕНИЕ v5.2: Флаг очищается КАК ТОЛЬКО платформа достигает цели
        (movement==0), а не после истечения cooldown. Иначе платформа застревает
        в углу на 120 кадров (2 секунды), теряет все жизни и игра перезапускается.
        Cooldown защищает только от ПОВТОРНОГО срабатывания в _change_strategy_if_looping.
        """
        emergency_target = self.loop_prevention_system.get("emergency_target_position")
        
        if emergency_target is not None:
            if not self.loop_prevention_system.get("_emergency_exit_logged", False):
                self._logger.critical(
                    f"[EMERGENCY LOOP EXIT] ПРИНУДИТЕЛЬНЫЙ ПРОМАХ: {emergency_target}px"
                )
                self.loop_prevention_system["_emergency_exit_logged"] = True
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
            
            # ✅ Цель достигнута — ОЧИЩАЕМ emergency exit НЕМЕДЛЕННО
            # Не ждем cooldown, чтобы платформа не застряла в углу на 2 секунды
            self.loop_prevention_system["emergency_loop_exit"] = False
            self.loop_prevention_system["emergency_target_position"] = None
            self.loop_prevention_system["_emergency_exit_logged"] = False
            return 0
        
        # Если emergency_target не задан - выходим из emergency режима
        self.loop_prevention_system["emergency_loop_exit"] = False
        self.loop_prevention_system["emergency_target_position"] = None
        self.loop_prevention_system["_emergency_exit_logged"] = False
        return 0
