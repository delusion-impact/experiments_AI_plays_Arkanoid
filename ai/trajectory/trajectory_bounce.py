"""
Module: trajectory_bounce
"""

from typing import Tuple, Optional, List, Dict, Any

    def predict_after_bounce_trajectory(

        self, game_state: GameState, bounce_point: Point, bounce_x: float

    ) -> List[Point]:

        """

        Предсказывает траекторию мяча после отскока от платформы с кэшированием



        Args:

            game_state: Текущее состояние игры

            bounce_point: Точка отскока

            bounce_x: X-координата точки отскока на платформе



        Returns:

            Траектория после отскока

        """

        # Создаем ключ кэша

        cache_key = self._create_after_bounce_cache_key(

            game_state, bounce_point, bounce_x

        )



        # Проверяем кэш

        if cache_key in self._after_bounce_cache:

            # Обновляем порядок доступа для LRU

            if cache_key in self._cache_access_order["after_bounce"]:

                self._cache_access_order["after_bounce"].remove(cache_key)

            self._cache_access_order["after_bounce"].append(cache_key)

            return self._after_bounce_cache[cache_key]



        # Рассчитываем новую скорость после отскока

        new_vel_x = self._calculate_bounce_velocity_x(game_state, bounce_x)

        new_vel_y = -abs(

            game_state.ball_velocity.y

        )  # Мяч всегда летит вверх после отскока



        # Создаем состояние для симуляции после отскока

        after_bounce_state = GameState(

            ball_position=bounce_point,

            ball_velocity=Point(new_vel_x, new_vel_y),

            paddle_position=game_state.paddle_position,

            paddle_width=game_state.paddle_width,

            remaining_bricks=game_state.remaining_bricks,

            game_score=game_state.game_score,

            game_time=game_state.game_time,

            ball_speed=game_state.ball_speed,

        )



        # Предсказываем траекторию после отскока

        # УВЕЛИЧЕНО с 40 до 80 для лучшего учета последующих отскоков от блоков

        trajectory = self.predict_trajectory(after_bounce_state, max_points=80)



        # Сохраняем в кэш

        self._cache_result(self._after_bounce_cache, cache_key, trajectory)



        return trajectory



    def _calculate_bounce_velocity_x(

        self, game_state: GameState, bounce_x: float

    ) -> float:

        """

        Рассчитывает горизонтальную скорость после отскока

        на основе точки попадания на платформе

        """

        paddle_center = game_state.paddle_position.x

        relative_offset = (bounce_x - paddle_center) / (game_state.paddle_width / 2)



        # Ограничиваем offset в диапазоне [-1, 1]

        relative_offset = max(-1.0, min(1.0, relative_offset))



        # Рассчитываем новую горизонтальную скорость

        max_horizontal_speed = game_state.ball_speed - 1

        new_vel_x = int(relative_offset * max_horizontal_speed)



        # Добавляем случайность для избежания слишком предсказуемого поведения

        if abs(relative_offset) < 0.2:

            import random



            new_vel_x += random.choice([-1, 1]) * random.randint(1, 2)



        # Ограничиваем горизонтальную скорость

        new_vel_x = max(-max_horizontal_speed, min(max_horizontal_speed, new_vel_x))



        return new_vel_x




    def find_optimal_bounce_position(

        self, game_state: GameState, paddle_y: float

    ) -> Optional[float]:

        """

        Находит оптимальную позицию на платформе для отскока



        Args:

            game_state: Текущее состояние игры

            paddle_y: Y-координата платформы



        Returns:

            Оптимальная X-координата для отскока или None

        """

        intersection_point = self.predict_paddle_intersection(game_state, paddle_y)

        if intersection_point is None:

            return None



        # Если нет кубиков, просто направляем в центр

        if not game_state.remaining_bricks:

            return intersection_point.x



        # Ищем лучшую позицию для попадания в кубики

        best_position = intersection_point.x

        best_score = -1.0



        # Проверяем несколько позиций вокруг предсказанной точки

        for offset in range(-50, 51, 10):  # Проверяем позиции с шагом 10 пикселей

            test_x = intersection_point.x + offset

            test_x = max(

                0, min(self.screen_width - 1, test_x)

            )  # Ограничиваем границами экрана



            # Рассчитываем траекторию после отскока с этой позицией

            after_bounce_trajectory = self.predict_after_bounce_trajectory(

                game_state, intersection_point, test_x

            )



            # Оцениваем, сколько кубиков попадет в траекторию

            score = self._evaluate_trajectory_effectiveness(

                after_bounce_trajectory, game_state.remaining_bricks

            )



            if score > best_score:

                best_score = score

                best_position = test_x



        return best_position



    def _evaluate_trajectory_effectiveness(

        self, trajectory: List[Point], bricks: List[pygame.Rect]

    ) -> float:

        """

        Оценивает эффективность траектории по количеству кубиков, в которые попадет мяч.

        Использует точные координаты кубиков для более точной оценки.



        Args:

            trajectory: Траектория мяча

            bricks: Список оставшихся кубиков



        Returns:

            Оценка эффективности (больше = лучше)

        """

        hit_count = 0

        hit_bricks = set()

        ball_radius = 8  # Радиус мяча



        for point in trajectory:

            if not hasattr(point, "x") or not hasattr(point, "y"):

                continue



            # Проверяем пересечение с каждым кубиком

            for brick in bricks:

                brick_id = id(brick)

                if brick_id in hit_bricks:

                    continue



                # Точные границы кубика

                brick_left = getattr(

                    brick, "left", brick.x if hasattr(brick, "x") else 0

                )

                brick_right = getattr(

                    brick, "right", brick_left + getattr(brick, "width", 60)

                )

                brick_top = getattr(brick, "top", brick.y if hasattr(brick, "y") else 0)

                brick_bottom = getattr(

                    brick, "bottom", brick_top + getattr(brick, "height", 20)

                )



                # Точная проверка пересечения мяча (с учетом радиуса) с границами кубика

                if (

                    brick_left - ball_radius <= point.x <= brick_right + ball_radius

                    and brick_top - ball_radius <= point.y <= brick_bottom + ball_radius

                ):

                    # Дополнительная проверка: мяч действительно попадает в кубик

                    center_in_brick = (

                        brick_left <= point.x <= brick_right

                        and brick_top <= point.y <= brick_bottom

                    )



                    # Проверяем расстояние от центра мяча до ближайшей точки кубика

                    closest_x = max(brick_left, min(point.x, brick_right))

                    closest_y = max(brick_top, min(point.y, brick_bottom))

                    distance_to_brick = math.sqrt(

                        (point.x - closest_x) ** 2 + (point.y - closest_y) ** 2

                    )



                    if center_in_brick or distance_to_brick <= ball_radius:

                        hit_count += 1

                        hit_bricks.add(brick_id)

                        break  # Считаем только первое попадание в кубик



        return hit_count




    def visualize_trajectory(

        self,

        screen: pygame.Surface,

        trajectory: List[Point],

        color: Tuple[int, int, int] = (255, 255, 0),

    ) -> None:

        """

        Визуализирует траекторию на экране (для отладки)



        Args:

            screen: Surface для отрисовки

            trajectory: Траектория для отрисовки

            color: Цвет линии траектории

        """

        if len(trajectory) < 2:

            return



        # Линии траектории отключены по запросу пользователя

        # Рисуем линии между точками траектории

        # for i in range(len(trajectory) - 1):

        #     start_point = (int(trajectory[i].x), int(trajectory[i].y))

        #     end_point = (int(trajectory[i + 1].x), int(trajectory[i + 1].y))

        #     pygame.draw.line(screen, color, start_point, end_point, 2)



        # Рисуем точки траектории

        # for point in trajectory[::5]:  # Рисуем каждую 5-ю точку

        #     pygame.draw.circle(screen, color, (int(point.x), int(point.y)), 3)



    def _create_cache_key(self, game_state: GameState, max_points: int) -> str:

        """Создает ключ кэша для траектории"""

        # Используем ключевые параметры состояния игры

        ball_x = round(game_state.ball_position.x / 5) * 5  # Округляем для группировки

        ball_y = round(game_state.ball_position.y / 5) * 5

        vel_x = round(game_state.ball_velocity.x)

        vel_y = round(game_state.ball_velocity.y)

        # КРИТИЧНО: Добавляем количество блоков в ключ кэша

        # Это необходимо, так как траектория зависит от блоков, от которых мяч может отскочить

        brick_count = (

            len(game_state.remaining_bricks) if game_state.remaining_bricks else 0

        )

        return f"traj_{ball_x}_{ball_y}_{vel_x}_{vel_y}_{brick_count}_{max_points}"



    def _create_intersection_cache_key(

        self, game_state: GameState, paddle_y: float

    ) -> str:

        """Создает ключ кэша для пересечения с платформой"""

        ball_x = round(game_state.ball_position.x / 5) * 5

        ball_y = round(game_state.ball_position.y / 5) * 5

        vel_x = round(game_state.ball_velocity.x)

        vel_y = round(game_state.ball_velocity.y)

        paddle_y_rounded = round(paddle_y / 5) * 5

        # КРИТИЧНО: Добавляем количество блоков в ключ кэша

        # Это необходимо, так как пересечение с платформой зависит от блоков, от которых мяч может отскочить

        brick_count = (

            len(game_state.remaining_bricks) if game_state.remaining_bricks else 0

        )

        return f"intersect_{ball_x}_{ball_y}_{vel_x}_{vel_y}_{brick_count}_{paddle_y_rounded}"



    def _create_after_bounce_cache_key(

        self, game_state: GameState, bounce_point: Point, bounce_x: float

    ) -> str:

        """Создает ключ кэша для траектории после отскока"""

        bounce_x_rounded = round(bounce_point.x / 5) * 5

        bounce_y_rounded = round(bounce_point.y / 5) * 5

        bounce_x_pos = round(bounce_x / 5) * 5

        vel_y = round(game_state.ball_velocity.y)

        return (

            f"after_bounce_{bounce_x_rounded}_{bounce_y_rounded}_{bounce_x_pos}_{vel_y}"

        )



    def _cache_result(self, cache_dict: Dict[str, Any], key: str, value: Any) -> None:

        """Сохраняет результат в кэш с ограничением размера (LRU стратегия)"""

        # Определяем тип кэша для обновления порядка доступа

        cache_type = None

        if cache_dict is self._trajectory_cache:

            cache_type = "trajectory"

        elif cache_dict is self._intersection_cache:

            cache_type = "intersection"

        elif cache_dict is self._after_bounce_cache:

            cache_type = "after_bounce"



        # Если кэш переполнен, удаляем наименее используемые записи (LRU)

        if len(cache_dict) >= self._cache_max_size:

            if cache_type and self._cache_access_order[cache_type]:

                # Удаляем 25% наименее используемых записей (старейшие в порядке доступа)

                keys_to_remove = self._cache_access_order[cache_type][

                    : self._cache_max_size // 4

                ]

                for k in keys_to_remove:

                    if k in cache_dict:

                        del cache_dict[k]

                    if k in self._cache_access_order[cache_type]:

                        self._cache_access_order[cache_type].remove(k)

            else:

                # Fallback: удаляем старые записи если нет информации о порядке доступа

                keys_to_remove = list(cache_dict.keys())[: self._cache_max_size // 4]

                for k in keys_to_remove:

                    del cache_dict[k]



        # Добавляем новую запись в кэш и обновляем порядок доступа

        cache_dict[key] = value

        if cache_type:

            if key in self._cache_access_order[cache_type]:

                self._cache_access_order[cache_type].remove(key)

            self._cache_access_order[cache_type].append(key)



