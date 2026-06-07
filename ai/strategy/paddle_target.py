"""
Модуль для установки целевой позиции платформы.
"""

from typing import Dict, Optional


class PaddleTargetSetter:
    """Класс для установки целевой позиции платформы."""

    def set_new_target(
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
            Смещение платформы или None
        """
        separation_zone_start = zones["separation_zone_start"]
        paddle_zone_start = zones["paddle_zone_start"]
        in_separation_zone = (
            separation_zone_start <= ball_y < paddle_zone_start
            and ball_vel_y > 0
        )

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
        if ball_y >= paddle_y:
            return None

        if self.target_tracker.is_target_set():
            if not self.current_game_state:
                return None

            if self._should_reset_target(ball_y, ball_vel_y):
                self.target_tracker.reset_target_position()
            else:
                if in_separation_zone:
                    if self._should_update_trajectory():
                        self.target_tracker.reset_target_position()
                    else:
                        return None
                else:
                    return None

        if not self.current_game_state:
            return None

        paddle_y = self.current_game_state.paddle_position.y
        ball_lost = ball_y > paddle_y

        if ball_lost:
            return None

        # Проверяем зацикливание и применяем смещение если нужно
        self._change_strategy_if_looping()

        optimal_x = self.get_optimal_paddle_position()

        # Применяем смещение для выхода из зацикливания если оно обнаружено
        loop_offset = self.loop_prevention_system.get("loop_exit_offset", 0)
        if (
            loop_offset != 0
            and self.loop_prevention_system.get("loop_exit_cooldown", 0) > 0
        ):
            optimal_x += loop_offset
            self._logger.debug(
                f"[LOOP EXIT] Применено смещение {loop_offset}px к целевой позиции"
            )

        # ✅ Память отбиваний - предотвращение повторяющихся ударов
        if optimal_x is not None:
            hit_history = self.empty_bounce_tracker.get(
                "hit_positions_history", []
            )

            # Если последний удар был в ту же точку с допуском 20px
            if len(hit_history) >= 2:
                last_hit = hit_history[-1]
                if abs(optimal_x - last_hit) < 20:
                    # Смещаем цель на случайное значение
                    import random

                    offset = random.randint(-30, 30)
                    optimal_x += offset

                    # Сохраняем новую позицию в историю
                    self.empty_bounce_tracker["hit_positions_history"].append(
                        optimal_x
                    )

                    # Ограничиваем размер истории
                    if (
                        len(self.empty_bounce_tracker["hit_positions_history"])
                        > 5
                    ):
                        self.empty_bounce_tracker["hit_positions_history"] = (
                            self.empty_bounce_tracker["hit_positions_history"][
                                -5:
                            ]
                        )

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

        distance_to_paddle_y = paddle_y - ball_y if ball_y < paddle_y else 0
        time_to_paddle = (
            distance_to_paddle_y / ball_vel_y
            if ball_vel_y > 0 and distance_to_paddle_y > 0
            else float("inf")
        )

        # ✅ Применение смещения для выхода из зацикливания
        if self.loop_prevention_system.get("loop_exit_cooldown", 0) > 0:
            offset = self.loop_prevention_system.get("loop_exit_offset", 0)
            optimal_x += offset
            self.loop_prevention_system["loop_exit_cooldown"] -= 1

            if self.loop_prevention_system["loop_exit_cooldown"] <= 0:
                self.loop_prevention_system["loop_exit_offset"] = 0
                # ✅ Сбрасываем флаг emergency_loop_exit после применения смещения
                self.loop_prevention_system["emergency_loop_exit"] = False

        optimal_x = self._clamp_paddle_position(int(optimal_x))

        if self._should_protect_target():
            optimal_x = self._apply_target_protection(optimal_x)

        source_to_use = self._determine_target_source()

        optimal_x = self._clamp_paddle_position(int(optimal_x))

        self.target_tracker.set_target_position(
            optimal_x, source_to_use, self._logger, current_x
        )

        distance = optimal_x - current_x
        tolerance = self._get_adaptive_tolerance(
            ball_vel_y, abs(distance), paddle_speed, False
        )

        if abs(distance) <= tolerance:
            if time_to_paddle > 2 and time_to_paddle != float("inf"):
                movement = (
                    1
                    if optimal_x > current_x
                    else (-1 if optimal_x < current_x else 0)
                )
                if movement != 0:
                    return movement
            return 0

        movement = 1 if distance > 0 else (-1 if distance < 0 else 0)
        return movement

    def _get_adaptive_early_zone_start(
        self, ball_speed: float, separation_zone_start: float
    ) -> float:
        """Рассчитывает адаптивную границу ранней зоны."""
        if ball_speed >= 30:
            return separation_zone_start - 50
        elif ball_speed >= 25:
            return separation_zone_start - 30
        return separation_zone_start - 20

    def _should_reset_target(self, ball_y: float, ball_vel_y: float) -> bool:
        """Определяет, нужно ли сбросить цель.

        Цель НЕ сбрасывается при смене вертикального направления мяча (отскок от платформы
        или потолка) — это нормальная часть игрового цикла. Сброс цели на каждом изменении
        направления приводит к тому, что при 1-2 оставшихся блоках система не успевает
        рассчитать точный угол удара и падает в дефолт (центр под мячом), создавая
        бесконечный цикл платформа→потолок→платформа.

        Цель сбрасывается только когда:
        1. Мяч изменил траекторию после удара о блок (brick bounce)
        2. Состояние игры недоступно
        """
        if not self.current_game_state:
            return True

        if self._detect_brick_bounce():
            return True

        return False

    def _should_update_trajectory(self) -> bool:
        """Определяет, нужно ли обновить траекторию.

        Траектория обновляется если:
        1. Горизонтальная скорость (vel_x) изменилась — отскок от стены или блока
        2. Вертикальная скорость сменила знак — отскок от потолка (мяч изменил направление)
        """
        if not self.current_game_state:
            return False

        current_vel_x = (
            self.current_game_state.ball_velocity.x
            if hasattr(self.current_game_state, "ball_velocity")
            else 0
        )
        saved_vel_x = self.target_tracker.get_saved_velocity()
        if saved_vel_x is not None and abs(current_vel_x - saved_vel_x) > 0.5:
            return True

        current_vel_y = (
            self.current_game_state.ball_velocity.y
            if hasattr(self.current_game_state, "ball_velocity")
            else 0
        )
        last_vel_y = self.separation_zone_tracker.last_ball_vel_y
        if last_vel_y is not None and current_vel_y * last_vel_y < 0:
            return True

        return False

    def _should_protect_target(self) -> bool:
        """Определяет, нужно ли защищать цель от перезаписи."""
        current_source = None
        if hasattr(self.target_tracker, "get_target_source"):
            current_source = self.target_tracker.get_target_source()

        protected_sources = (
            "last_brick_precision",
            "few_bricks",
            "precision",
            "final_brick",
        )
        return current_source in protected_sources

    def _apply_target_protection(self, optimal_x: int) -> int:
        """Применяет защиту цели."""
        self.target_tracker.get_target_source()
        current_target = self.target_tracker.get_target_position()

        if current_target is not None:
            if abs(current_target - optimal_x) < 80:
                return int(current_target)

            reset_interval = getattr(
                self.separation_zone_tracker, "MIN_RESET_INTERVAL", 150
            )
            frames_since = 0
            if hasattr(self.separation_zone_tracker, "target_reset_frame"):
                try:
                    import pygame

                    frames_since = (
                        pygame.time.get_ticks()
                        - self.separation_zone_tracker.target_reset_frame
                    )
                except:
                    pass

            if frames_since < reset_interval:
                return int(current_target)

        return optimal_x

    def _determine_target_source(self) -> str:
        """Определяет источник цели."""
        return "new_target"
