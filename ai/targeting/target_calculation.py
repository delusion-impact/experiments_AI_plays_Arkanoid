"""
Модуль расчёта целевой позиции платформы.

Содержит основные методы для расчёта оптимальной позиции платформы на основе
траектории мяча, количества оставшихся кирпичей и целевого кирпича.
"""

from typing import Any, Dict

from ..ai_player_protocol import AIPlayerProtocol


class AIPlayerTargetCalculationMixin(AIPlayerProtocol):
    """Миксин для методов расчёта целевой позиции AIPlayer."""

    def _calculate_target_position(
        self, landing_x: float, ball_y: float, zones: Dict[str, float]
    ) -> int:
        """
        Рассчитывает целевую позицию платформы на основе траектории и оставшихся кубиков.

        Args:
            landing_x: Предсказанная X-координата приземления мяча
            ball_y: Y-координата мяча
            zones: Словарь с границами зон

        Returns:
            Оптимальная позиция платформы

        ⚠ КРИТИЧНОЕ ИСПРАВЛЕНИЕ:
        С порогом 20 кадров (v5.7) brick aiming НЕ РАБОТАЛ на скоростях >=16:
        время полёта от зоны разделения (y=226) до платформы (y=540) = 13 кадров < 20.
        С порогом 5 кадров: brick aiming активен почти весь полёт.
        Скорость платформы 12000 px/кадр — paddle успевает на любую позицию за < 1 кадр.

        Пороги:
        - time_to_paddle < 5:  raw landing_x (ball уже на подходе к платформе)
        - time_to_paddle < 12: soft clamp ±paddle_half_width (60px)
        - time_to_paddle >= 12: full brick aiming, no clamp
        """
        # ✅ ВЫЧИСЛЯЕМ time_to_paddle: если мяч уже близко — возвращаем landing_x
        _paddle_half = getattr(self, 'paddle_width', 120) / 2
        if self.current_game_state:
            paddle_y = self.current_game_state.paddle_position.y
            vel_y = self.current_game_state.ball_velocity.y
            if vel_y > 0:
                time_to_paddle = (paddle_y - ball_y) / vel_y
                if time_to_paddle < 5:
                    self._logger.debug(
                        f"[TARGET URGENT] Мяч близко к платформе (time_to_paddle={time_to_paddle:.1f}), "
                        f"используем raw landing_x={landing_x:.0f} без brick aiming"
                    )
                    return int(landing_x)
                elif time_to_paddle < 12:
                    # "Мягкий" clamp: brick aiming не может отклониться от landing_x
                    # больше чем на paddle_half_width. Платформа всегда сможет дотянуться.
                    max_deviation = int(_paddle_half)
                    self._target_urgent_min_x = int(landing_x) - max_deviation
                    self._target_urgent_max_x = int(landing_x) + max_deviation
                else:
                    self._target_urgent_min_x = None
                    self._target_urgent_max_x = None
            else:
                self._target_urgent_min_x = None
                self._target_urgent_max_x = None

        def _clamp_brick(val: int) -> int:
            if getattr(self, '_target_urgent_min_x', None) is not None:
                val = max(self._target_urgent_min_x, min(self._target_urgent_max_x, val))
            return val

        bricks_count = (
            len(self.current_game_state.remaining_bricks)
            if self.current_game_state
            else 0
        )
        ball_speed = (
            self.current_game_state.ball_speed
            if self.current_game_state
            else self.config.ball.default_speed
        )

        # Получаем текущую ситуацию для learning_system
        current_situation = {
            "bricks_remaining": bricks_count,
            "ball_speed": ball_speed,
            "time_pressure": self._is_time_pressure(),
        }

        # Применяем пользовательские правила из промпта "разрушение и контроль"
        if self.learning_system is not None:
            user_rules = self.learning_system.apply_user_prompt_rules(current_situation)
            _strategy_weights = self.learning_system.get_strategy_recommendation(
                current_situation
            )
        else:
            user_rules = {}
            _strategy_weights = {}

        # КРИТИЧНО: Для малого количества блоков (<=10) ВСЕГДА используем точное прицеливание
        # КРИТИЧНО: Для последнего кирпича (<=1) ПРИНУДИТЕЛЬНО используем максимально точное прицеливание
        precision_priority = (
            user_rules.get("precision_priority", False)
            or bricks_count <= self.config.precision_priority_threshold
            or bricks_count <= 1  # Принудительно для последнего кирпича
        )

        # Применяем правила из промпта: если указан приоритет точности, используем его
        if user_rules.get("destruction_priority", False):
            precision_priority = True  # Приоритет разрушения всех блоков

        # Если было отбитие в пустоту — переключаемся в режим точности
        # ✅ ИСПРАВЛЕНИЕ v5.5: НЕ сбрасываем target_position_set/target_position здесь!
        # Это вызывало осцилляцию 277↔345px: get_optimal_paddle_position() вызывается
        # ИЗНУТРИ _handle_fixed_target (строки 667, 826), и сброс цели как side-effect
        # разрушал текущую цель (target_position_set=False), из-за чего на следующем кадре
        # _handle_fixed_target возвращал None → _set_new_target устанавливал новую цель.
        # Цикл повторялся каждый кадр → платформа осциллировала.
        # Теперь режим точности работает, но текущая цель НЕ сбрасывается.
        # Сброс цели выполняется ТОЛЬКО в reset_target_position() или set_target_position().
        empty_bounces = self.empty_bounce_tracker.get("consecutive_empty_bounces", 0)
        ceiling_bounces = self.empty_bounce_tracker.get("ceiling_bounces", 0)
        max_empty = self.empty_bounce_tracker.get("max_empty_bounces", 3)
        if empty_bounces >= max_empty or ceiling_bounces >= 2:
            precision_priority = True
            trigger_source = "empty" if empty_bounces >= max_empty else f"ceiling({ceiling_bounces})"
            self._logger.warning(
                f"[EMPTY BOUNCE RESET] Сброс цели после {empty_bounces} пустых "
                f"({trigger_source}). Платформа продолжит движение к нормальной цели."
            )

        if precision_priority:
            if not self.current_game_state:
                return self._calculate_fallback_position(
                    landing_x, ball_y, zones, bricks_count
                )

            # КРИТИЧНО: Для малого количества кирпичей ВСЕГДА используем точное прицеливание
            # Даже если calculate_precise_position_for_few_bricks вернет None, используем _calculate_precision_position
            # который имеет fallback логику с прицеливанием по координатам кирпичей
            optimal_position = (
                self.position_calculator.calculate_precise_position_for_few_bricks(
                    landing_x, self.current_game_state
                )
            )

            # КРИТИЧНО: Логируем, если метод вернул None для диагностики
            if optimal_position is None and bricks_count <= 3:
                self._logger.warning(
                    f"[PRECISION TARGETING] calculate_precise_position_for_few_bricks вернул None "
                    f"для {bricks_count} кирпичей! Используем fallback с прицеливанием."
                )

            # Если точное прицеливание сработало — возвращаем результат
            if optimal_position is not None:
                return _clamp_brick(int(optimal_position))

        # ❗ WALL ESCAPE: если paddle у стены и блоков ≤15 — отодвигаем от стены
        # ≤10 для few_bricks, ≤15 для max_destruction — оба возвращают boundary-clamped.
        # Должен быть ДО max_destruction и target_selector, иначе эти пути
        # возвращают clamping boundary-значение (724) как "успех" и блокируют escape.
        paddle_half = self.paddle_width / 2 if hasattr(self, 'paddle_width') else 60
        if bricks_count <= 15 and self.current_game_state:
            paddle_x = self.current_game_state.paddle_position.x
            near_left_wall = paddle_x < paddle_half * 3
            near_right_wall = paddle_x > self.screen_width - paddle_half * 3
            if near_left_wall or near_right_wall:
                min_brick_dist = float('inf')
                best_brick_center = None
                for brick in self.current_game_state.remaining_bricks:
                    brick_cx = getattr(brick, "x", 0) + getattr(brick, "width", 60) / 2
                    dist = abs(brick_cx - paddle_x)
                    if dist < min_brick_dist:
                        min_brick_dist = dist
                        best_brick_center = brick_cx
                if best_brick_center is not None:
                    brick_target = int(best_brick_center)
                    wall_escape = max(
                        paddle_half + 60,
                        min(brick_target, self.screen_width - paddle_half - 60)
                    )
                    self._logger.debug(
                        f"[WALL ESCAPE] Платформа у стены ({paddle_x:.0f}), "
                        f"ближайший блок x={best_brick_center:.0f}, "
                        f"отодвигаем к {wall_escape}"
                    )
                    return wall_escape

        # ⚠️ ИСПРАВЛЕНИЕ: Если precision_priority не сработал (bricks > 10),
        # или WALL ESCAPE не сработал (bricks > 15 или paddle не у стены):
        # продолжаем к другим стратегиям:
        # calculate_position_for_max_destruction (≤15 блоков) или
        # target_selector + calculate_position_with_target_brick (все блоки).

        # На поздних этапах используем стратегию максимизации разрушений
        if bricks_count <= 15:
            if not self.current_game_state:
                return self._calculate_fallback_position(
                    landing_x, ball_y, zones, bricks_count
                )
            optimal_position = (
                self.position_calculator.calculate_position_for_max_destruction(
                    landing_x, self.current_game_state
                )
            )
            if optimal_position is not None and self.current_game_state:
                action_plan = {
                    "ball_speed": ball_speed,
                    "movement_distance": abs(
                        optimal_position - self.current_game_state.paddle_position.x
                    ),
                    "confidence": self.config.confidence_default,
                }
                success_prob = 1.0
                if self.learning_system is not None:
                    success_prob = self.learning_system.predict_success_probability(
                        action_plan
                    )
                if success_prob > self.config.success_probability_threshold:
                    # ✅ ИСПРАВЛЕНИЕ v4: Удалена проверка target_position_set
                    # Раньше если target уже был установлен (final_zone_live_recalc),
                    # система возвращала СУЩЕСТВУЮЩУЮ цель (landing_x) вместо вычисления
                    # brick-aiming позиции. Это делало всю систему прицеливания неэффективной.
                    # Теперь ВСЕГДА вычисляем новую brick-aiming позицию.
                    # КРИТИЧНО: Применяем защиту от попадания в углы платформы
                    safe_margin = 30
                    paddle_half_width = self.paddle_width / 2
                    min_position = paddle_half_width + safe_margin
                    max_position = (
                        self.screen_width
                        - paddle_half_width
                        - safe_margin
                        - self.config.paddle.boundary_offset
                    )
                    optimal_position = self._ensure_safe_paddle_position(
                        float(optimal_position), landing_x
                    )
                    optimal_position = max(
                        min_position, min(max_position, int(optimal_position))
                    )
                    return _clamp_brick(int(optimal_position))

        # Ищем целевой кирпич и рассчитываем позицию
        if not self.current_game_state:
            return self._calculate_fallback_position(
                landing_x, ball_y, zones, bricks_count
            )
        game_state = self.current_game_state
        target_brick = self.target_selector.find_best_target_brick(
            game_state,
            game_state.paddle_position.y,
            game_state.ball_position.x,
        )
        if target_brick:
            optimal_position = (
                self.position_calculator.calculate_position_with_target_brick(
                    landing_x, target_brick, game_state, zones
                )
            )
            if optimal_position is not None:
                # КРИТИЧНО: Применяем защиту от попадания в углы платформы
                safe_margin = 30
                paddle_half_width = self.paddle_width / 2
                min_position = paddle_half_width + safe_margin
                max_position = (
                    self.screen_width
                    - paddle_half_width
                    - safe_margin
                    - self.config.paddle.boundary_offset
                )
                optimal_position = self._ensure_safe_paddle_position(
                    float(optimal_position), landing_x
                )
                optimal_position = max(
                    min_position, min(max_position, int(optimal_position))
                )
                return _clamp_brick(int(optimal_position))

        return self._calculate_fallback_position(landing_x, ball_y, zones, bricks_count)

    def _calculate_precision_position(
        self,
        landing_x: float,
        ball_y: float,
        zones: Dict[str, float],
        bricks_count: int,
        ball_speed: int,
        user_rules: Dict[str, Any],
    ) -> int:
        """Рассчитывает точную позицию для малого количества блоков."""
        if not self.current_game_state:
            return self._calculate_fallback_position(
                landing_x, ball_y, zones, bricks_count
            )

        # КРИТИЧНО: Для последнего кирпича используем специальную логику
        if bricks_count == 1:
            # Находим последний кирпич
            target_brick = None
            if self.current_game_state.remaining_bricks:
                target_brick = self.current_game_state.remaining_bricks[0]

            if target_brick:
                # Используем точный расчет позиции с учетом целевого кирпича
                optimal_offset = self.position_calculator.calculate_optimal_offset(
                    landing_x, target_brick, self.current_game_state
                )
                paddle_half_width = self.paddle_width / 2
                optimal_position = landing_x - (optimal_offset * paddle_half_width)

                # Обеспечиваем безопасную позицию
                safe_margin = 30
                min_position = paddle_half_width + safe_margin
                max_position = (
                    self.screen_width
                    - paddle_half_width
                    - safe_margin
                    - self.config.paddle.boundary_offset
                )
                optimal_position = self._ensure_safe_paddle_position(
                    float(optimal_position), landing_x
                )
                optimal_position = max(
                    min_position, min(max_position, int(optimal_position))
                )

                # КРИТИЧНО: Для последнего кирпича не проверяем success_probability - всегда используем расчет
                in_separation_zone = (
                    zones["separation_zone_start"]
                    <= ball_y
                    < zones["paddle_zone_start"]
                )
                if in_separation_zone:
                    # ✅ ИСПРАВЛЕНО: Сбрасываем предыдущую цель перед установкой новой
                    self.separation_zone_tracker.target_position_set = False
                    self.separation_zone_tracker.target_position = None

                    self._set_target_position_if_needed(
                        int(optimal_position), "last_brick_precision"
                    )

                if self.current_game_state:
                    brick_x = getattr(target_brick, "x", 0)
                    brick_y = getattr(target_brick, "y", 0)
                    self._log_paddle_movement(
                        self.current_game_state.paddle_position.x,
                        int(optimal_position),
                        f"КРИТИЧНО: Точное прицеливание в ПОСЛЕДНИЙ кирпич ({brick_x:.0f}, {brick_y:.0f}), offset={optimal_offset:.2f}",
                        1.0,  # Максимальная уверенность
                    )
                return int(optimal_position)

        optimal_position = (
            self.position_calculator.calculate_precise_position_for_few_bricks(
                landing_x, self.current_game_state
            )
        )

        # КРИТИЧНО: Если метод вернул None, используем fallback с прицеливанием по координатам
        if optimal_position is None:
            if self.targeting_system.brick_coordinates:
                optimal_position = self._force_target_brick_from_coordinates(landing_x)
                if optimal_position is not None:
                    self._logger.warning(
                        f"[PRECISION FALLBACK] Используем _force_target_brick_from_coordinates "
                        f"для {bricks_count} кирпичей"
                    )
            else:
                # Если нет координат кирпичей, используем упрощенный расчет на основе текущего состояния
                if self.current_game_state and self.current_game_state.remaining_bricks:
                    bricks = self.current_game_state.remaining_bricks
                    closest_brick = min(
                        bricks,
                        key=lambda b: (
                            self.current_game_state.paddle_position.y
                            - getattr(b, "y", 0),
                            abs(
                                (getattr(b, "x", 0) + getattr(b, "width", 60) / 2)
                                - landing_x
                            ),
                        ),
                    )
                    brick_center_x = (
                        getattr(closest_brick, "x", 0)
                        + getattr(closest_brick, "width", 60) / 2
                    )
                    paddle_half_width = self.paddle_width / 2
                    dx = brick_center_x - landing_x
                    required_offset = max(
                        -1.5, min(1.5, dx / (paddle_half_width * 1.5))
                    )
                    optimal_position = landing_x - (required_offset * paddle_half_width)
                    min_position = paddle_half_width + 30
                    max_position = (
                        self.screen_width
                        - paddle_half_width
                        - 30
                        - self.config.paddle.boundary_offset
                    )
                    optimal_position = max(
                        min_position, min(max_position, optimal_position)
                    )
                    self._logger.warning(
                        f"[PRECISION FALLBACK] Используем упрощенный расчет для {bricks_count} кирпичей, "
                        f"brick_center_x={brick_center_x:.0f}, optimal_position={optimal_position:.0f}"
                    )

        if optimal_position is not None:
            if not self.current_game_state:
                return self._calculate_fallback_position(
                    landing_x, ball_y, zones, bricks_count
                )
            action_plan = {
                "ball_speed": ball_speed,
                "movement_distance": abs(
                    optimal_position - self.current_game_state.paddle_position.x
                ),
                "confidence": 0.8,
            }
            success_prob = 1.0
            if self.learning_system is not None:
                success_prob = self.learning_system.predict_success_probability(action_plan)
            if (
                success_prob > self.config.low_success_probability_threshold
                or bricks_count <= self.config.precision_priority_threshold
            ):
                in_separation_zone = (
                    zones["separation_zone_start"]
                    <= ball_y
                    < zones["paddle_zone_start"]
                )
                # ✅ ИСПРАВЛЕНИЕ v4: Удалена проверка target_position_set
                # (аналогично исправлению в _calculate_target_position)

                # КРИТИЧНО: Применяем защиту от попадания в углы платформы
                safe_margin = 30
                paddle_half_width = self.paddle_width / 2
                min_position = paddle_half_width + safe_margin
                max_position = (
                    self.screen_width
                    - paddle_half_width
                    - safe_margin
                    - self.config.paddle.boundary_offset
                )
                optimal_position = self._ensure_safe_paddle_position(
                    float(optimal_position), landing_x
                )
                optimal_position = max(
                    min_position, min(max_position, int(optimal_position))
                )

                if in_separation_zone:
                    self._set_target_position_if_needed(
                        int(optimal_position), "few_bricks"
                    )

                if user_rules.get("use_movement_log", True) and self.current_game_state:
                    brick_coords = [
                        f"({b.get('x', 0):.0f},{b.get('y', 0):.0f})"
                        for b in self.targeting_system.brick_coordinates
                    ]
                    self._log_paddle_movement(
                        self.current_game_state.paddle_position.x,
                        int(optimal_position),
                        f"Точное прицеливание в {bricks_count} блоков. Координаты: {', '.join(brick_coords[:5])}",
                        0.9,
                    )
                return int(optimal_position)

        return self._calculate_fallback_position(landing_x, ball_y, zones, bricks_count)

    def _calculate_position_with_target_brick(
        self,
        landing_x: float,
        ball_y: float,
        zones: Dict[str, float],
        bricks_count: int,
    ) -> int:
        """Рассчитывает позицию с учетом целевого кирпича."""
        if not self.current_game_state:
            return self._calculate_fallback_position(
                landing_x, ball_y, zones, bricks_count
            )
        game_state = self.current_game_state
        target_brick = self.target_selector.find_best_target_brick(
            game_state,
            game_state.paddle_position.y,
            game_state.ball_position.x,
        )

        if target_brick:
            optimal_offset = self.position_calculator.calculate_optimal_offset(
                landing_x, target_brick, game_state
            )
            self.targeting_system.target_brick = target_brick
            self.targeting_system.optimal_offset = optimal_offset

            paddle_half_width = self.paddle_width / 2
            optimal_position = landing_x - (optimal_offset * paddle_half_width)

            # Обеспечиваем безопасную позицию
            safe_margin = 30
            min_position = paddle_half_width + safe_margin
            from ai.config import PaddleConfig

            boundary_offset = (
                self.config.paddle.boundary_offset
                if hasattr(self, "config")
                else PaddleConfig.boundary_offset
            )
            max_position = self.screen_width - paddle_half_width - boundary_offset
            optimal_position = max(min_position, min(max_position, optimal_position))

            # Дополнительная проверка границ
            paddle_left_edge = optimal_position - paddle_half_width
            paddle_right_edge = optimal_position + paddle_half_width
            if paddle_left_edge < safe_margin:
                optimal_position = safe_margin + paddle_half_width
            elif paddle_right_edge > self.screen_width - safe_margin:
                optimal_position = self.screen_width - safe_margin - paddle_half_width

            # Учитываем предпочтения позиций
            if self.learning_system is not None:
                position_preference = self.learning_system.get_optimal_position_preference(
                    int(optimal_position)
                )
                if position_preference < 0.4:
                    if not self.separation_zone_tracker.target_position_set:
                        for offset in range(
                            self.config.paddle_zone_offset_range[0],
                            self.config.paddle_zone_offset_range[1],
                            self.config.paddle_zone_offset_step,
                        ):
                            test_x = int(optimal_position) + offset
                            if min_position <= test_x <= max_position:
                                pref = self.learning_system.get_optimal_position_preference(
                                    test_x
                                )
                                if pref > 0.6:
                                    return test_x

            in_separation_zone = (
                zones["separation_zone_start"] <= ball_y < zones["paddle_zone_start"]
            )
            if (
                in_separation_zone
                and not self.separation_zone_tracker.target_position_set
                and self.current_game_state
            ):
                self.separation_zone_tracker.target_position = int(optimal_position)
                self.separation_zone_tracker.target_position_set = True

            if self.current_game_state:
                self._log_paddle_movement(
                    self.current_game_state.paddle_position.x,
                    int(optimal_position),
                    f"Прицеливание в целевой блок (осталось {bricks_count} блоков)",
                    0.8,
                )
            return int(optimal_position)
        else:
            return self._calculate_fallback_position(
                landing_x, ball_y, zones, bricks_count
            )

    def _ensure_safe_paddle_position(
        self, paddle_center_x: float, landing_x: float
    ) -> float:
        """
        Обеспечивает безопасную позицию платформы, предотвращая попадание мяча в углы.

        Если предсказанная точка приземления (landing_x) слишком близко к краю платформы,
        смещает позицию платформы так, чтобы мяч попадал в безопасную зону (минимум 25px от края).

        Args:
            paddle_center_x: Текущая позиция центра платформы
            landing_x: Предсказанная X-координата приземления мяча

        Returns:
            Скорректированная позиция центра платформы
        """
        paddle_half_width = self.paddle_width / 2
        ball_radius = 8  # Радиус мяча
        safe_edge_distance = (
            25  # Минимальное расстояние от края платформы до точки попадания мяча
        )

        # Вычисляем края платформы при текущей позиции
        paddle_left_edge = paddle_center_x - paddle_half_width
        paddle_right_edge = paddle_center_x + paddle_half_width

        # Вычисляем расстояние от точки приземления до краев платформы
        distance_to_left_edge = landing_x - paddle_left_edge
        distance_to_right_edge = paddle_right_edge - landing_x

        # Если мяч попадает слишком близко к левому краю
        if distance_to_left_edge < safe_edge_distance:
            # Смещаем платформу вправо, чтобы мяч попадал в безопасную зону
            adjustment = safe_edge_distance - distance_to_left_edge
            paddle_center_x += adjustment
            self._logger.debug(
                f"[SAFE POSITION] Мяч слишком близко к левому краю (distance={distance_to_left_edge:.1f}px), "
                f"смещаем платформу вправо на {adjustment:.1f}px"
            )

        # Если мяч попадает слишком близко к правому краю
        elif distance_to_right_edge < safe_edge_distance:
            # Смещаем платформу влево, чтобы мяч попадал в безопасную зону
            adjustment = safe_edge_distance - distance_to_right_edge
            paddle_center_x -= adjustment
            self._logger.debug(
                f"[SAFE POSITION] Мяч слишком близко к правому краю (distance={distance_to_right_edge:.1f}px), "
                f"смещаем платформу влево на {adjustment:.1f}px"
            )

        # Ограничиваем границами экрана
        safe_margin = 30
        min_position = paddle_half_width + safe_margin
        max_position = (
            self.screen_width
            - paddle_half_width
            - safe_margin
            - self.config.paddle.boundary_offset
        )
        paddle_center_x = max(min_position, min(max_position, paddle_center_x))

        return paddle_center_x
