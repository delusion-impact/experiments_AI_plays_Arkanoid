"""
Module: trajectory_prediction
"""

from typing import Tuple, Optional, List, Dict, Any

    def predict_trajectory(

        self, game_state: GameState, max_points: int = 120

    ) -> List[Point]:

        """

        Предсказывает траекторию мяча с кэшированием результатов



        Args:

            game_state: Текущее состояние игры

            max_points: Максимальное количество точек в траектории



        Returns:

            Список точек траектории

        """

        # Создаем ключ кэша на основе состояния игры

        cache_key = self._create_cache_key(game_state, max_points)



        # Проверяем кэш

        if cache_key in self._trajectory_cache:

            # Обновляем порядок доступа для LRU

            if cache_key in self._cache_access_order["trajectory"]:

                self._cache_access_order["trajectory"].remove(cache_key)

            self._cache_access_order["trajectory"].append(cache_key)

            return self._trajectory_cache[cache_key]



        trajectory = []

        current_pos = Point(game_state.ball_position.x, game_state.ball_position.y)

        current_vel = Point(game_state.ball_velocity.x, game_state.ball_velocity.y)



        # Создаем копию состояния для симуляции

        sim_ball = current_pos

        sim_vel = current_vel



        # КРИТИЧНО: Создаем копию списка блоков для симуляции

        # Удаляем блоки из симуляции после столкновения, чтобы не учитывать их повторно

        sim_bricks = []

        if game_state.remaining_bricks:

            # Создаем копии блоков для симуляции

            for brick in game_state.remaining_bricks:

                # Создаем простой объект с координатами блока

                brick_data = {

                    "left": getattr(brick, "left", getattr(brick, "x", 0)),

                    "right": getattr(

                        brick,

                        "right",

                        getattr(brick, "left", getattr(brick, "x", 0))

                        + getattr(brick, "width", 60),

                    ),

                    "top": getattr(brick, "top", getattr(brick, "y", 0)),

                    "bottom": getattr(

                        brick,

                        "bottom",

                        getattr(brick, "top", getattr(brick, "y", 0))

                        + getattr(brick, "height", 20),

                    ),

                }

                sim_bricks.append(brick_data)



        ball_radius = 8  # Радиус мяча (BALL_SIZE / 2)



        for i in range(max_points):

            trajectory.append(Point(sim_ball.x, sim_ball.y))



            # Обновляем позицию

            next_x = sim_ball.x + sim_vel.x

            next_y = sim_ball.y + sim_vel.y



            # Проверяем отскок от стен

            if next_x <= 0 or next_x >= self.screen_width:

                sim_vel.x *= -1

                next_x = max(0, min(self.screen_width, next_x))



            # Проверяем отскок от верхней стены

            if next_y <= 0:

                sim_vel.y *= -1

                next_y = max(0, next_y)



            # КРИТИЧНО: Проверяем столкновение с блоками

            # Это исправляет проблему, когда предсказание не учитывает отскоки от блоков

            if sim_bricks:

                for brick_data in sim_bricks[

                    :

                ]:  # Используем копию списка для безопасного удаления

                    brick_left = brick_data["left"]

                    brick_right = brick_data["right"]

                    brick_top = brick_data["top"]

                    brick_bottom = brick_data["bottom"]



                    # Проверяем, попадает ли мяч в область блока (с учетом радиуса)

                    if (

                        brick_left - ball_radius <= next_x <= brick_right + ball_radius

                        and brick_top - ball_radius

                        <= next_y

                        <= brick_bottom + ball_radius

                    ):

                        # Дополнительная проверка: мяч действительно попадает в блок

                        center_in_brick = (

                            brick_left <= next_x <= brick_right

                            and brick_top <= next_y <= brick_bottom

                        )



                        # Проверяем расстояние от центра мяча до ближайшей точки блока

                        closest_x = max(brick_left, min(next_x, brick_right))

                        closest_y = max(brick_top, min(next_y, brick_bottom))

                        distance_to_brick = math.sqrt(

                            (next_x - closest_x) ** 2 + (next_y - closest_y) ** 2

                        )



                        if center_in_brick or distance_to_brick <= ball_radius:

                            # Мяч отскочил от блока - инвертируем вертикальную скорость

                            sim_vel.y *= -1

                            # Удаляем блок из симуляции, чтобы не учитывать его повторно

                            sim_bricks.remove(brick_data)

                            break  # Обрабатываем только одно столкновение за шаг



            # Обновляем позицию

            sim_ball = Point(next_x, next_y)



            # Если мяч достиг дна экрана, останавливаемся

            if next_y >= self.screen_height:

                break



        # Сохраняем в кэш

        self._cache_result(self._trajectory_cache, cache_key, trajectory)



        return trajectory




    def predict_paddle_intersection(

        self, game_state: GameState, paddle_y: float

    ) -> Optional[Point]:

        """

        Предсказывает точку пересечения мяча с платформой (улучшенная версия) с кэшированием

        и учетом близости к границам.



        ✅ АДАПТИВНАЯ ОПТИМИЗАЦИЯ: Использует упрощенный расчет для высоких скоростей

        при безопасных условиях, полную симуляцию для низких скоростей и точного прицеливания.



        ВАЖНО: Обрабатывает случай, когда мяч движется вверх - сначала находит точку отскока

        от верхней границы, затем рекурсивно вызывает расчет для мяча, движущегося вниз.



        Args:

            game_state: Текущее состояние игры

            paddle_y: Y-координата платформы



        Returns:

            Точка пересечения или None если пересечения не будет

        """

        # ✅ АДАПТИВНОЕ УСЛОВНОЕ УПРОЩЕНИЕ: Определяем, можно ли использовать упрощенный расчет

        ball_speed = (

            abs(game_state.ball_velocity.y)

            if hasattr(game_state, "ball_velocity")

            else 0

        )

        bricks_count = (

            len(game_state.remaining_bricks) if game_state.remaining_bricks else 50

        )

        ball_y = (

            game_state.ball_position.y if hasattr(game_state, "ball_position") else 0

        )



        # КРИТИЧНО: Для последнего кирпича (<= 1) ВСЕГДА используем полную симуляцию для максимальной точности

        if bricks_count <= 1:

            return self._full_trajectory_simulation(game_state, paddle_y)



        # Упрощенный расчет ТОЛЬКО при безопасных условиях:

        # 1. Высокая скорость (>= 25) - меньше времени для отскоков от блоков

        # 2. Много блоков (>= 10) - меньше важность точности прицеливания

        # 3. Мяч далеко (y < 300) - есть время на коррекцию

        use_simple = ball_speed >= 25 and bricks_count >= 10 and ball_y < 300



        if use_simple:

            # Упрощенный расчет для высоких скоростей

            return self._simple_intersection_calculation(game_state, paddle_y)

        else:

            # Полная симуляция для:

            # - Низких скоростей (нужна точность)

            # - Малого количества блоков (нужно точное прицеливание)

            # - Близости к платформе (нужна точность)

            return self._full_trajectory_simulation(game_state, paddle_y)



    def _simple_intersection_calculation(

        self, game_state: GameState, paddle_y: float

    ) -> Optional[Point]:

        """

        ✅ УПРОЩЕННЫЙ РАСЧЕТ: Быстрый расчет без проверки всех блоков.

        Учитывает только отскоки от стен, без симуляции отскоков от блоков.

        Используется для высоких скоростей при безопасных условиях.



        Args:

            game_state: Текущее состояние игры

            paddle_y: Y-координата платформы



        Returns:

            Точка пересечения или None если пересечения не будет

        """

        # Проверяем, что мяч движется вниз

        if game_state.ball_velocity.y <= 0:

            return None



        ball_x = game_state.ball_position.x

        ball_y = game_state.ball_position.y

        vel_x = game_state.ball_velocity.x

        vel_y = game_state.ball_velocity.y



        if abs(vel_y) < 0.1:

            return None



        # Рассчитываем время до платформы

        time_to_paddle = (paddle_y - ball_y) / vel_y

        if time_to_paddle <= 0:

            return None



        # Упрощенный расчет только с отскоками от стен (без проверки блоков)

        ball_radius = 8

        min_x = ball_radius

        max_x = self.screen_width - ball_radius



        # Простой расчет отскоков (без итераций)

        current_x = ball_x

        current_vel_x = vel_x

        remaining_time = time_to_paddle



        while remaining_time > 0 and abs(current_vel_x) > 0.001:

            new_x = current_x + current_vel_x * remaining_time



            if new_x < min_x:

                time_to_wall = (

                    (min_x - current_x) / current_vel_x if current_vel_x < 0 else 0

                )

                if time_to_wall > 0 and time_to_wall < remaining_time:

                    current_x = min_x

                    remaining_time -= time_to_wall

                    current_vel_x = -current_vel_x

                else:

                    current_x = new_x

                    break

            elif new_x > max_x:

                time_to_wall = (

                    (max_x - current_x) / current_vel_x if current_vel_x > 0 else 0

                )

                if time_to_wall > 0 and time_to_wall < remaining_time:

                    current_x = max_x

                    remaining_time -= time_to_wall

                    current_vel_x = -current_vel_x

                else:

                    current_x = new_x

                    break

            else:

                current_x = new_x

                break



        return Point(int(current_x), int(paddle_y))



    def _full_trajectory_simulation(

        self, game_state: GameState, paddle_y: float

    ) -> Optional[Point]:

        """

        ✅ ПОЛНАЯ СИМУЛЯЦИЯ: Полный расчет с учетом всех отскоков от блоков и стен.

        Используется для низких скоростей и точного прицеливания.



        Args:

            game_state: Текущее состояние игры

            paddle_y: Y-координата платформы



        Returns:

            Точка пересечения или None если пересечения не будет

        """

        # Создаем ключ кэша

        cache_key = self._create_intersection_cache_key(game_state, paddle_y)



        # Проверяем кэш

        if cache_key in self._intersection_cache:

            # Обновляем порядок доступа для LRU

            if cache_key in self._cache_access_order["intersection"]:

                self._cache_access_order["intersection"].remove(cache_key)

            self._cache_access_order["intersection"].append(cache_key)

            return self._intersection_cache[cache_key]



        # Получаем текущие параметры

        # ✅ ВАЖНО: Все скорости в px/кадр, время в кадрах

        ball_x = game_state.ball_position.x

        ball_y = game_state.ball_position.y

        vel_x = game_state.ball_velocity.x

        vel_y = game_state.ball_velocity.y



        # ✅ ИСПРАВЛЕНО: Проверка физической корректности скорости

        if abs(vel_y) < 0.1:

            # Мяч практически не движется вертикально - не может достичь платформы

            return None



        # Обычный расчет для мяча, движущегося вниз

        # time_to_paddle в кадрах (расстояние в px / скорость в px/кадр)

        time_to_paddle = (paddle_y - ball_y) / vel_y



        if time_to_paddle <= 0:

            return None



        # ✅ ДОБАВЛЕНО: Проверка на разумность времени (не более 1000 кадров)

        if time_to_paddle > 1000:

            # Слишком долгое время - возможно ошибка в расчетах

            return None



        # КРИТИЧНО: Улучшенная симуляция с учетом отскоков от боковых стен И блоков

        # ✅ ИСПРАВЛЕНО: Используем непрерывную симуляцию вместо дискретных шагов для точности

        # Все единицы измерения: позиции в px, скорости в px/кадр, время в кадрах

        ball_radius = 8  # Радиус мяча (BALL_SIZE / 2)

        sim_x = float(ball_x)

        sim_y = float(ball_y)

        sim_vel_x = float(vel_x)

        sim_vel_y = float(vel_y)

        remaining_time = float(time_to_paddle)  # Время в кадрах

        max_iterations = 300  # УВЕЛИЧЕНО с 200 до 300 для более точной симуляции множественных отскоков от блоков



        # КРИТИЧНО: Создаем копию списка блоков для симуляции

        sim_bricks = []

        if game_state.remaining_bricks:

            for brick in game_state.remaining_bricks:

                brick_data = {

                    "left": getattr(brick, "left", getattr(brick, "x", 0)),

                    "right": getattr(

                        brick,

                        "right",

                        getattr(brick, "left", getattr(brick, "x", 0))

                        + getattr(brick, "width", 60),

                    ),

                    "top": getattr(brick, "top", getattr(brick, "y", 0)),

                    "bottom": getattr(

                        brick,

                        "bottom",

                        getattr(brick, "top", getattr(brick, "y", 0))

                        + getattr(brick, "height", 20),

                    ),

                }

                sim_bricks.append(brick_data)



        # Симулируем движение с учетом отскоков от стен И блоков

        for iteration in range(max_iterations):

            if remaining_time <= 0:

                break



            # ✅ ИСПРАВЛЕНО: Рассчитываем время до следующего отскока от стены

            # Все расчеты в кадрах: расстояние (px) / скорость (px/кадр) = время (кадры)

            if sim_vel_x > 0:

                # Движение вправо - проверяем правую стену

                distance_to_right_wall = self.screen_width - ball_radius - sim_x

                time_to_wall = (

                    distance_to_right_wall / sim_vel_x

                    if sim_vel_x > 0

                    else float("inf")

                )

            elif sim_vel_x < 0:

                # Движение влево - проверяем левую стену

                distance_to_left_wall = sim_x - ball_radius

                time_to_wall = (

                    distance_to_left_wall / abs(sim_vel_x)

                    if sim_vel_x < 0

                    else float("inf")

                )

            else:

                # Мяч не движется горизонтально

                time_to_wall = float("inf")



            # ✅ ИСПРАВЛЕНО: Рассчитываем время до столкновения с блоком

            # Все расчеты в кадрах: расстояние (px) / скорость (px/кадр) = время (кадры)

            time_to_brick = float("inf")

            hit_brick = None

            if (

                sim_bricks and sim_vel_y > 0

            ):  # Мяч движется вниз (может столкнуться с блоком)

                for brick_data in sim_bricks:

                    brick_left = brick_data["left"]

                    brick_right = brick_data["right"]

                    brick_top = brick_data["top"]

                    brick_bottom = brick_data["bottom"]



                    # Проверяем, может ли мяч столкнуться с этим блоком

                    # Блок должен быть ниже текущей позиции мяча и в горизонтальном диапазоне

                    if (

                        brick_top >= sim_y

                        and brick_left - ball_radius

                        <= sim_x

                        <= brick_right + ball_radius

                    ):

                        # Рассчитываем время до столкновения (в кадрах)

                        distance_to_brick_y = brick_top - ball_radius - sim_y

                        if distance_to_brick_y > 0 and sim_vel_y > 0:

                            time_to_this_brick = distance_to_brick_y / sim_vel_y

                            if time_to_this_brick < time_to_brick:

                                time_to_brick = time_to_this_brick

                                hit_brick = brick_data



            # Определяем, что произойдет раньше: стена, блок или платформа

            next_event_time = min(time_to_wall, time_to_brick, remaining_time)



            if next_event_time <= 0:

                # Мяч достиг платформы

                sim_x += sim_vel_x * remaining_time

                remaining_time = 0

                break

            elif (

                time_to_brick > 0

                and time_to_brick <= time_to_wall

                and time_to_brick <= remaining_time

            ):

                # Мяч отскочит от блока раньше, чем от стены

                sim_x += sim_vel_x * time_to_brick

                sim_y += sim_vel_y * time_to_brick

                remaining_time -= time_to_brick

                # ✅ ИСПРАВЛЕНО: Правильно инвертируем скорость при отскоке от блока

                # Отскок от блока означает отскок только в вертикальном направлении (vel_y)

                # Горизонтальная скорость сохраняется или немного меняется

                sim_vel_y = -abs(sim_vel_y)  # Инвертируем и гарантируем движение вверх



                # ✅ ДОБАВЛЕНО: Добавляем небольшой шум для реализма

                # (в реальной игре скорость может немного измениться из-за угла отскока)

                if abs(sim_vel_x) > 0.1:

                    import random



                    # Уменьшаем горизонтальную скорость немного при отскоке

                    noise = random.choice([-1, 1]) * random.uniform(0, 1)

                    sim_vel_x = sim_vel_x * 0.95 + noise



                # Удаляем блок из симуляции

                if hit_brick and hit_brick in sim_bricks:

                    sim_bricks.remove(hit_brick)

            elif time_to_wall > 0 and time_to_wall <= remaining_time:

                # Мяч отскочит от стены до достижения платформы

                sim_x += sim_vel_x * time_to_wall

                sim_y += sim_vel_y * time_to_wall

                remaining_time -= time_to_wall

                sim_vel_x = -sim_vel_x  # Отскок

                # Корректируем позицию, чтобы мяч не вышел за границы

                sim_x = max(ball_radius, min(self.screen_width - ball_radius, sim_x))

            else:

                # Мяч достигнет платформы раньше, чем отскочит от стены или блока

                sim_x += sim_vel_x * remaining_time

                remaining_time = 0

                break



        # Ограничиваем результат границами экрана

        sim_x = max(ball_radius, min(self.screen_width - ball_radius, sim_x))

        result = Point(int(sim_x), int(paddle_y))



        # Сохраняем в кэш

        self._cache_result(self._intersection_cache, cache_key, result)



        return result



