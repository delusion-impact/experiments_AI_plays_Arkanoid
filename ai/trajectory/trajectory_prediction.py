"""
Module: trajectory_prediction
Основной модуль предсказания траектории мяча.
"""

import math
from typing import Any, Dict, List, Optional, Tuple

import pygame

from ai.game_state import GameState, Point


class TrajectoryPredictor:
    """Класс для предсказания траектории мяча"""

    def __init__(self, screen_width: int = 800, screen_height: int = 600) -> None:
        self.screen_width: int = screen_width
        self.screen_height: int = screen_height
        self.gravity: float = 0.5  # Гравитация для более реалистичной траектории

        # Кэш для результатов расчетов траекторий
        # Ключ: хеш состояния игры, Значение: результат расчета
        self._trajectory_cache: Dict[str, List[Point]] = {}
        self._intersection_cache: Dict[str, Optional[Point]] = {}
        self._after_bounce_cache: Dict[str, List[Point]] = {}
        self._cache_max_size: int = 200
        self._cache_access_order: Dict[str, List[str]] = {
            "trajectory": [],
            "intersection": [],
            "after_bounce": [],
        }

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
        # ОПТИМИЗАЦИЯ: Уменьшаем количество точек для высоких скоростей
        ball_speed = (
            math.sqrt(game_state.ball_velocity.x**2 + game_state.ball_velocity.y**2)
            if hasattr(game_state, "ball_velocity")
            else 0
        )

        # При высоких скоростях уменьшаем количество точек
        if ball_speed >= 50:
            max_points = min(max_points, 40)
        elif ball_speed >= 40:
            max_points = min(max_points, 60)
        elif ball_speed >= 30:
            max_points = min(max_points, 80)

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
            if sim_bricks:
                for brick_data in sim_bricks[:]:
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
                            # Удаляем блок из симуляции
                            sim_bricks.remove(brick_data)
                            break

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

        Args:
            game_state: Текущее состояние игры
            paddle_y: Y-координата платформы

        Returns:
            Точка пересечения или None если пересечения не будет
        """
        # АДАПТИВНОЕ УСЛОВНОЕ УПРОЩЕНИЕ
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

        # Для последнего кирпича всегда используем полную симуляцию
        if bricks_count <= 1:
            return self._full_trajectory_simulation(game_state, paddle_y)

        # ОПТИМИЗАЦИЯ ДЛЯ ВЫСОКИХ СКОРОСТЕЙ
        # При very high speed (>=50) используем максимально упрощенный расчет
        if ball_speed >= 50 and bricks_count >= 15 and ball_y < 250:
            return self._ultra_fast_intersection(game_state, paddle_y)

        # Для высоких скоростей (>=40) используем упрощенный расчет
        # Расширили условия для более агрессивной оптимизации
        use_simple = ball_speed >= 40 and bricks_count >= 10 and ball_y < 300

        if use_simple:
            return self._simple_intersection_calculation(game_state, paddle_y)
        else:
            return self._full_trajectory_simulation(game_state, paddle_y)

    def _simple_intersection_calculation(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """
        УПРОЩЕННЫЙ РАСЧЕТ: Быстрый расчет без проверки всех блоков.
        Учитывает только отскоки от стен, без симуляции отскоков от блоков.
        Используется для высоких скоростей при безопасных условиях.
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

    def _ultra_fast_intersection(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """
        УЛЬТРА-БЫСТРЫЙ РАСЧЕТ: Максимально упрощенный расчет для very high speeds.
        Использует аналитическое решение без итераций.
        Подходит для скоростей >= 50.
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

        # Максимально упрощенный расчет - только один отскок от стены
        ball_radius = 8
        min_x = ball_radius
        max_x = self.screen_width - ball_radius

        # Рассчитываем позицию с учетом ОДНОГО отскока
        final_x = ball_x + vel_x * time_to_paddle

        # Проверяем, нужно ли отражение
        if final_x < min_x:
            # Отскок от левой стены
            distance_to_wall = ball_x - min_x
            time_to_wall = distance_to_wall / abs(vel_x) if vel_x < 0 else 0
            if time_to_wall > 0 and time_to_wall < time_to_paddle:
                remaining_time = time_to_paddle - time_to_wall
                reflected_x = min_x + abs(vel_x) * remaining_time
                # Второе отражение если нужно
                if reflected_x > max_x:
                    excess = reflected_x - max_x
                    final_x = max_x - excess
                else:
                    final_x = reflected_x
        elif final_x > max_x:
            # Отскок от правой стены
            distance_to_wall = max_x - ball_x
            time_to_wall = distance_to_wall / vel_x if vel_x > 0 else 0
            if time_to_wall > 0 and time_to_wall < time_to_paddle:
                remaining_time = time_to_paddle - time_to_wall
                reflected_x = max_x - abs(vel_x) * remaining_time
                # Второе отражение если нужно
                if reflected_x < min_x:
                    excess = min_x - reflected_x
                    final_x = min_x + excess
                else:
                    final_x = reflected_x

        # Ограничиваем результат
        final_x = max(ball_radius, min(max_x - ball_radius, final_x))

        return Point(int(final_x), int(paddle_y))

    def _full_trajectory_simulation(
        self, game_state: GameState, paddle_y: float
    ) -> Optional[Point]:
        """
        ПОЛНАЯ СИМУЛЯЦИЯ: Полный расчет с учетом всех отскоков от блоков и стен.
        Используется для низких скоростей и точного прицеливания.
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
        ball_x = game_state.ball_position.x
        ball_y = game_state.ball_position.y
        vel_x = game_state.ball_velocity.x
        vel_y = game_state.ball_velocity.y

        # Проверка физической корректности скорости
        if abs(vel_y) < 0.1:
            return None

        # Обычный расчет для мяча, движущегося вниз
        time_to_paddle = (paddle_y - ball_y) / vel_y

        if time_to_paddle <= 0:
            return None

        # Проверка на разумность времени
        if time_to_paddle > 1000:
            return None

        # ОПТИМИЗАЦИЯ: Уменьшаем max_iterations для высоких скоростей
        ball_speed = math.sqrt(vel_x**2 + vel_y**2)
        if ball_speed >= 50:
            max_iterations = 100  # Минимум итераций для very high speed
        elif ball_speed >= 40:
            max_iterations = 150
        else:
            max_iterations = 300

        # Улучшенная симуляция с учетом отскоков от боковых стен И блоков
        ball_radius = 8
        sim_x = float(ball_x)
        sim_y = float(ball_y)
        sim_vel_x = float(vel_x)
        sim_vel_y = float(vel_y)
        remaining_time = float(time_to_paddle)

        # Создаем копию списка блоков для симуляции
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

            # Рассчитываем время до следующего отскока от стены
            if sim_vel_x > 0:
                distance_to_right_wall = self.screen_width - ball_radius - sim_x
                time_to_wall = (
                    distance_to_right_wall / sim_vel_x
                    if sim_vel_x > 0
                    else float("inf")
                )
            elif sim_vel_x < 0:
                distance_to_left_wall = sim_x - ball_radius
                time_to_wall = (
                    distance_to_left_wall / abs(sim_vel_x)
                    if sim_vel_x < 0
                    else float("inf")
                )
            else:
                time_to_wall = float("inf")

            # Рассчитываем время до столкновения с блоком
            time_to_brick = float("inf")
            hit_brick = None
            if sim_bricks and sim_vel_y > 0:
                for brick_data in sim_bricks:
                    brick_left = brick_data["left"]
                    brick_right = brick_data["right"]
                    brick_top = brick_data["top"]
                    brick_data["bottom"]

                    if (
                        brick_top >= sim_y
                        and brick_left - ball_radius
                        <= sim_x
                        <= brick_right + ball_radius
                    ):
                        distance_to_brick_y = brick_top - ball_radius - sim_y
                        if distance_to_brick_y > 0 and sim_vel_y > 0:
                            time_to_this_brick = distance_to_brick_y / sim_vel_y
                            if time_to_this_brick < time_to_brick:
                                time_to_brick = time_to_this_brick
                                hit_brick = brick_data

            # Определяем, что произойдет раньше: стена, блок или платформа
            next_event_time = min(time_to_wall, time_to_brick, remaining_time)

            if next_event_time <= 0:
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
                sim_vel_y = -abs(sim_vel_y)

                # Убираем случайный шум - он приводит к ошибкам предсказания
                # Шум должен быть 0 для точного предсказания
                # if abs(sim_vel_x) > 0.1:
                #     import random
                #     noise = random.choice([-1, 1]) * random.uniform(0, 1)
                #     sim_vel_x = sim_vel_x * 0.95 + noise

                # Удаляем блок из симуляции
                if hit_brick and hit_brick in sim_bricks:
                    sim_bricks.remove(hit_brick)
            elif time_to_wall > 0 and time_to_wall <= remaining_time:
                # Мяч отскочит от стены до достижения платформы
                sim_x += sim_vel_x * time_to_wall
                sim_y += sim_vel_y * time_to_wall
                remaining_time -= time_to_wall
                sim_vel_x = -sim_vel_x
                from ai.config import PaddleConfig

                boundary_offset = (
                    self.config.paddle.boundary_offset
                    if hasattr(self, "config")
                    else PaddleConfig.boundary_offset
                )
                sim_x = max(
                    boundary_offset, min(self.screen_width - boundary_offset, sim_x)
                )
            else:
                # Мяч достигнет платформы раньше
                sim_x += sim_vel_x * remaining_time
                remaining_time = 0
                break

        # Ограничиваем результат границами экрана
        from ai.config import PaddleConfig

        boundary_offset = (
            self.config.paddle.boundary_offset
            if hasattr(self, "config")
            else PaddleConfig.boundary_offset
        )
        sim_x = max(boundary_offset, min(self.screen_width - boundary_offset, sim_x))
        result = Point(int(sim_x), int(paddle_y))

        # Сохраняем в кэш
        self._cache_result(self._intersection_cache, cache_key, result)

        return result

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
            if cache_key in self._cache_access_order["after_bounce"]:
                self._cache_access_order["after_bounce"].remove(cache_key)
            self._cache_access_order["after_bounce"].append(cache_key)
            return self._after_bounce_cache[cache_key]

        # Рассчитываем новую скорость после отскока
        new_vel_x = self._calculate_bounce_velocity_x(game_state, bounce_x)
        new_vel_y = -abs(game_state.ball_velocity.y)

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
        for offset in range(-50, 51, 10):
            test_x = intersection_point.x + offset
            test_x = max(0, min(self.screen_width - 1, test_x))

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
        """
        hit_count = 0
        hit_bricks = set()
        ball_radius = 8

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

                # Точная проверка пересечения мяча с границами кубика
                if (
                    brick_left - ball_radius <= point.x <= brick_right + ball_radius
                    and brick_top - ball_radius <= point.y <= brick_bottom + ball_radius
                ):
                    center_in_brick = (
                        brick_left <= point.x <= brick_right
                        and brick_top <= point.y <= brick_bottom
                    )

                    closest_x = max(brick_left, min(point.x, brick_right))
                    closest_y = max(brick_top, min(point.y, brick_bottom))
                    distance_to_brick = math.sqrt(
                        (point.x - closest_x) ** 2 + (point.y - closest_y) ** 2
                    )

                    if center_in_brick or distance_to_brick <= ball_radius:
                        hit_count += 1
                        hit_bricks.add(brick_id)
                        break

        return hit_count

    def visualize_trajectory(
        self,
        screen: pygame.Surface,
        trajectory: List[Point],
        color: Tuple[int, int, int] = (255, 255, 0),
    ) -> None:
        """
        Визуализирует траекторию на экране (для отладки)
        """
        if len(trajectory) < 2:
            return

        # Линии траектории отключены по запросу пользователя

    # ============= Методы для работы с кэшем =============

    def _create_cache_key(self, game_state: GameState, max_points: int) -> str:
        """Создает ключ кэша для траектории"""
        ball_x = round(game_state.ball_position.x / 5) * 5
        ball_y = round(game_state.ball_position.y / 5) * 5
        vel_x = round(game_state.ball_velocity.x)
        vel_y = round(game_state.ball_velocity.y)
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
                keys_to_remove = self._cache_access_order[cache_type][
                    : self._cache_max_size // 4
                ]
                for k in keys_to_remove:
                    if k in cache_dict:
                        del cache_dict[k]
                    if k in self._cache_access_order[cache_type]:
                        self._cache_access_order[cache_type].remove(k)
            else:
                keys_to_remove = list(cache_dict.keys())[: self._cache_max_size // 4]
                for k in keys_to_remove:
                    del cache_dict[k]

        # Добавляем новую запись в кэш и обновляем порядок доступа
        cache_dict[key] = value
        if cache_type:
            if key in self._cache_access_order[cache_type]:
                self._cache_access_order[cache_type].remove(key)
            self._cache_access_order[cache_type].append(key)

    def clear_cache(self) -> None:
        """Очищает все кэши"""
        self._trajectory_cache.clear()
        self._intersection_cache.clear()
        self._after_bounce_cache.clear()
        self._cache_access_order = {
            "trajectory": [],
            "intersection": [],
            "after_bounce": [],
        }

    def get_optimized_trajectory(
        self, game_state: GameState, max_relevant_points: int = 40
    ) -> List[Point]:
        """
        Получает оптимизированную траекторию, используя только нужные точки.
        """
        # Получаем полную траекторию (использует кэш)
        full_trajectory = self.predict_trajectory(game_state)

        # Если траектория короче запрошенного количества, возвращаем всю
        if len(full_trajectory) <= max_relevant_points:
            return full_trajectory

        # Возвращаем первые N точек (наиболее релевантные для ближайшего будущего)
        return full_trajectory[:max_relevant_points]

    def get_adaptive_trajectory(
        self, game_state: GameState, ball_y: float, paddle_y: float
    ) -> List[Point]:
        """
        Получает адаптивную траекторию в зависимости от расстояния мяча до платформы.
        """
        distance_to_paddle = paddle_y - ball_y if ball_y < paddle_y else 0

        # Адаптивное количество точек на основе расстояния
        if distance_to_paddle < 50:
            max_points = 100
        elif distance_to_paddle < 150:
            max_points = 80
        elif distance_to_paddle < 300:
            max_points = 60
        else:
            max_points = 40

        # Получаем полную траекторию и обрезаем до нужного размера
        full_trajectory = self.predict_trajectory(game_state)
        return full_trajectory[:max_points]
