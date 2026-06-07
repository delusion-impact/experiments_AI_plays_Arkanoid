"""
Модуль вычисления целей для AIPlayer.
Содержит методы поиска оптимальных целей, обнаружения коридоров и выбора целей.
"""

from typing import Any, Dict, Optional

from ..ai_player_protocol import AIPlayerProtocol


class AIPlayerTargetingCalculationMixin(AIPlayerProtocol):
    """
    Миксин для методов вычисления целей наведения.
    Содержит алгоритмы поиска оптимальных целей и коридоров.
    """

    def _find_best_target_brick(self) -> Optional[Any]:
        """
        Находит лучший кубик для прицеливания с учётом видимости, позиции платформы и траектории.

        Приоритеты:
        1. На поздних этапах (<= 15 блоков) - максимизация разрушений в следующем цикле.
        2. При наличии коридоров - выбор блока по краю коридора для изменения траектории.
        3. Кубики, видимые для текущей траектории.
        4. Кубики в нижних рядах (ближе к платформе).
        5. Кубики ближе к центру экрана (стабильнее).
        6. Кубики с хорошей историей попаданий.
        """
        if (
            not self.current_game_state
            or not self.current_game_state.remaining_bricks
        ):
            return None

        bricks_count = len(self.current_game_state.remaining_bricks)

        # На поздних этапах используем стратегию максимизации разрушений
        if bricks_count <= 15:
            return self._find_optimal_angle_for_max_destruction()

        # ✅ НОВОЕ: Проверяем наличие коридоров и выбираем цель с учетом этого
        corridor_info = self._detect_corridors()
        if corridor_info and corridor_info["has_corridors"]:
            # Если есть коридоры, приоритетно выбираем блок по краю коридора
            edge_brick = self._find_corridor_edge_brick(corridor_info)
            if edge_brick:
                self._logger.debug(
                    f"[CORRIDOR] Выбираем блок по краю коридора: "
                    f"x={getattr(edge_brick, 'x', 0)}, y={getattr(edge_brick, 'y', 0)}"
                )
                return edge_brick

        visible_targets = self.targeting_system.visible_targets
        paddle_y = self.current_game_state.paddle_position.y

        # 1. Сначала рассматриваем только видимые цели
        if visible_targets:
            best_visible_brick = None
            best_visible_score = -float("inf")

            # Получаем историю последних выбранных целей для проверки симметрии
            recent_targets = self.targeting_system.recent_target_positions
            screen_center = self.screen_width // 2

            for target in visible_targets:
                brick = target["brick"]
                brick_x = getattr(brick, "x", 0)
                brick_y = getattr(brick, "y", 0)
                brick_width = getattr(
                    brick, "width", self.config.brick.default_width
                )
                brick_center_x = brick_x + brick_width / 2

                score = 1000.0  # базовый бонус за видимость

                # Бонус за близость к платформе
                distance_to_paddle = paddle_y - brick_y
                if distance_to_paddle > 0:
                    score += (1.0 / distance_to_paddle) * 500.0

                # Штраф за удалённость от центра
                center_distance = abs(brick_center_x - screen_center)
                score -= center_distance * 0.3

                # Проверка на симметричные паттерны
                if recent_targets:
                    for prev_target_x in recent_targets[-3:]:
                        symmetry_distance = abs(
                            abs(brick_center_x - screen_center)
                            - abs(prev_target_x - screen_center)
                        )
                        if symmetry_distance < 20:
                            score -= 300.0

                        if (
                            abs(brick_center_x - screen_center) < 30
                            and abs(prev_target_x - screen_center) < 30
                            and (brick_center_x - screen_center)
                            * (prev_target_x - screen_center)
                            < 0
                        ):
                            score -= 400.0

                # Бонус за успешную историю попаданий
                brick_key = target["key"]
                if brick_key in self.targeting_system.hit_patterns:
                    pattern = self.targeting_system.hit_patterns[brick_key]
                    score += pattern.get("success_rate", 0.0) * 200.0

                if score > best_visible_score:
                    best_visible_score = score
                    best_visible_brick = brick

            if best_visible_brick:
                # Сохраняем позицию выбранной цели
                selected_brick_x = (
                    getattr(best_visible_brick, "x", 0)
                    + getattr(
                        best_visible_brick,
                        "width",
                        self.config.brick.default_width,
                    )
                    / 2
                )
                if not self.targeting_system.recent_target_positions:
                    self.targeting_system.recent_target_positions = []
                self.targeting_system.recent_target_positions.append(
                    selected_brick_x
                )
                if (
                    len(self.targeting_system.recent_target_positions)
                    > self.config.recent_targets_max
                ):
                    self.targeting_system.recent_target_positions = (
                        self.targeting_system.recent_target_positions[
                            -self.config.recent_targets_max :
                        ]
                    )
                return best_visible_brick

        # 2. Резервная логика, если нет видимых целей
        bricks = self.current_game_state.remaining_bricks
        ball_x = self.current_game_state.ball_position.x
        ball_y = self.current_game_state.ball_position.y

        # Если кубиков мало — отдельная логика
        if len(bricks) <= 5:
            return self._find_best_target_for_few_bricks(
                bricks, paddle_y, ball_x
            )

        # Проверяем, отбивается ли мяч от потолка
        is_ceiling_bounce = (
            ball_y < 100 and self.current_game_state.ball_velocity.y > 0
        )

        best_brick = None
        best_score = -float("inf")

        recent_targets = self.targeting_system.recent_target_positions
        screen_center = self.screen_width // 2

        for brick in bricks:
            score = 0.0
            brick_y = getattr(brick, "y", 0)
            distance_to_paddle = paddle_y - brick_y

            if distance_to_paddle > 0:
                score += (1.0 / distance_to_paddle) * 1000.0

            brick_center_x = (
                getattr(brick, "x", 0) + getattr(brick, "width", 60) / 2
            )

            # Проверка на симметричные паттерны
            if recent_targets:
                for prev_target_x in recent_targets[-3:]:
                    symmetry_distance = abs(
                        abs(brick_center_x - screen_center)
                        - abs(prev_target_x - screen_center)
                    )
                    if symmetry_distance < 20:
                        score -= 200.0

                    if (
                        abs(brick_center_x - screen_center) < 30
                        and abs(prev_target_x - screen_center) < 30
                        and (brick_center_x - screen_center)
                        * (prev_target_x - screen_center)
                        < 0
                    ):
                        score -= 300.0

            if is_ceiling_bounce:
                center_distance = abs(brick_center_x - screen_center)
                score -= center_distance * 0.3
                edge_distance = min(
                    brick_center_x, self.screen_width - brick_center_x
                )
                score += edge_distance * 0.2
            else:
                horizontal_distance = abs(brick_center_x - ball_x)
                score -= horizontal_distance * 0.5

            # Бонус за историю попаданий
            brick_key = f"{int(brick_center_x / 60)}_{int(brick_y / 30)}"
            if brick_key in self.targeting_system.hit_patterns:
                pattern = self.targeting_system.hit_patterns[brick_key]
                score += pattern.get("success_rate", 0.0) * 100.0

            if score > best_score:
                best_score = score
                best_brick = brick

        if best_brick:
            selected_brick_x = (
                getattr(best_brick, "x", 0)
                + getattr(best_brick, "width", 60) / 2
            )
            if not self.targeting_system.recent_target_positions:
                self.targeting_system.recent_target_positions = []
            self.targeting_system.recent_target_positions.append(
                selected_brick_x
            )
            if (
                len(self.targeting_system.recent_target_positions)
                > self.config.recent_targets_max
            ):
                self.targeting_system.recent_target_positions = (
                    self.targeting_system.recent_target_positions[
                        -self.config.recent_targets_max :
                    ]
                )

        return best_brick

    def _detect_corridors(self) -> Optional[Dict[str, Any]]:
        """
        Обнаруживает вертикальные коридоры между блоками.

        Коридор - это вертикальный проход, где мяч может лететь не задевая блоки.

        Returns:
            Словарь с информацией о коридорах или None, если коридоров нет.
        """
        if (
            not self.current_game_state
            or not self.current_game_state.remaining_bricks
        ):
            return None

        bricks = self.current_game_state.remaining_bricks
        if len(bricks) < 2:
            return None

        # Определяем ширину колонки (все блоки примерно одинаковой ширины)
        brick_width = self.config.brick.default_width  # обычно 60
        brick_height = self.config.brick.default_height  # обычно 30

        # Группируем блоки по Y-координате (рядам)
        rows: dict[int, list] = {}
        for brick in bricks:
            brick_y = getattr(brick, "y", 0)
            row_key = int(brick_y / brick_height)
            if row_key not in rows:
                rows[row_key] = []
            rows[row_key].append(brick)

        if len(rows) < 2:
            return None

        # Находим X-координаты всех блоков
        brick_x_positions = set()
        for brick in bricks:
            brick_x = getattr(brick, "x", 0)
            brick_x_positions.add(brick_x)

        # Сортируем позиции блоков
        sorted_x_positions = sorted(brick_x_positions)

        # Ищем коридоры - промежутки между блоками больше обычного
        corridors = []
        min_corridor_width = brick_width * 0.8  # Минимальная ширина коридора

        for i in range(len(sorted_x_positions) - 1):
            gap = sorted_x_positions[i + 1] - sorted_x_positions[i]
            if gap >= min_corridor_width:
                # Нашли коридор
                corridor_start = sorted_x_positions[i] + brick_width
                corridor_end = sorted_x_positions[i + 1]
                corridors.append(
                    {
                        "start": corridor_start,
                        "end": corridor_end,
                        "width": corridor_end - corridor_start,
                        "center": (corridor_start + corridor_end) / 2,
                    }
                )

        if not corridors:
            return None

        # Проверяем, есть ли коридоры, которые проходят через несколько рядов
        # (это настоящие вертикальные коридоры)
        vertical_corridors = []
        for corridor in corridors:
            # Проверяем, есть ли блоки слева и справа от коридора в большинстве рядов
            left_count = 0
            right_count = 0

            for row_bricks in rows.values():
                left_bricks = [
                    b
                    for b in row_bricks
                    if getattr(b, "x", 0) < corridor["start"]
                ]
                right_bricks = [
                    b
                    for b in row_bricks
                    if getattr(b, "x", 0) > corridor["end"]
                ]

                if left_bricks:
                    left_count += 1
                if right_bricks:
                    right_count += 1

            # Если коридор имеет блоки с обеих сторон в большинстве рядов - это вертикальный коридор
            if (
                left_count >= len(rows) * 0.5
                and right_count >= len(rows) * 0.5
            ):
                vertical_corridors.append(corridor)

        if not vertical_corridors:
            return None

        return {
            "has_corridors": True,
            "corridors": vertical_corridors,
            "total_rows": len(rows),
        }

    def _find_corridor_edge_brick(
        self, corridor_info: Dict[str, Any]
    ) -> Optional[Any]:
        """
        Находит блок по краю коридора для изменения траектории мяча.

        Принцип: мяч летит вдоль коридора, поэтому нужно ударить в блок
        с краю коридора, чтобы изменить его траекторию.

        Args:
            corridor_info: Информация о коридорах из _detect_corridors

        Returns:
            Ближайший к платформе блок по краю коридора или None.
        """
        if (
            not self.current_game_state
            or not self.current_game_state.remaining_bricks
        ):
            return None

        bricks = self.current_game_state.remaining_bricks
        paddle_y = self.current_game_state.paddle_position.y
        ball_x = self.current_game_state.ball_position.x

        corridors = corridor_info.get("corridors", [])

        # Находим ближайший к мячу коридор
        nearest_corridor = None
        min_distance = float("inf")

        for corridor in corridors:
            distance = abs(ball_x - corridor["center"])
            if distance < min_distance:
                min_distance = distance
                nearest_corridor = corridor

        if not nearest_corridor:
            return None

        # Выбираем блоки слева или справа от коридора
        # Приоритет - ближайший к платформе
        left_candidates = []
        right_candidates = []

        for brick in bricks:
            brick_x = getattr(brick, "x", 0)
            brick_y = getattr(brick, "y", 0)

            if (
                brick_x + self.config.brick.default_width
                <= nearest_corridor["start"]
            ):
                # Блок слева от коридора
                left_candidates.append(
                    {
                        "brick": brick,
                        "distance_to_paddle": paddle_y - brick_y,
                        "distance_to_corridor": nearest_corridor["start"]
                        - (brick_x + self.config.brick.default_width),
                    }
                )
            elif brick_x >= nearest_corridor["end"]:
                # Блок справа от коридора
                right_candidates.append(
                    {
                        "brick": brick,
                        "distance_to_paddle": paddle_y - brick_y,
                        "distance_to_corridor": brick_x
                        - nearest_corridor["end"],
                    }
                )

        # Выбираем лучший candidate_brick
        best_brick = None
        best_score = -float("inf")

        for candidate in left_candidates + right_candidates:
            brick = candidate["brick"]
            brick_y = getattr(brick, "y", 0)

            # Скоринг: приоритет ближайшим к платформе, но также учитываем близость к коридору
            score = 10000.0 / max(candidate["distance_to_paddle"], 1)

            # Бонус за близость к коридору (чтобы изменить траекторию)
            score += 1000.0 / max(candidate["distance_to_corridor"], 1)

            # Штраф за далекие от платформы блоки
            if brick_y < 100:
                score *= 0.5

            if score > best_score:
                best_score = score
                best_brick = brick

        return best_brick
