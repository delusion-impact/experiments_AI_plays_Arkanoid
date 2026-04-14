"""
Module: trajectory_simulation_functions
Чистые функции симуляции движения мяча.
Ответственность: физические расчёты без состояния и побочных эффектов.
"""

import math
from typing import Dict, List, Optional, Tuple

from ai.game_state import GameState, Point

BALL_RADIUS = 8


def simulate_trajectory(
    game_state: GameState, max_points: int, screen_width: int, screen_height: int
) -> List[Point]:
    """Симулирует траекторию мяча"""
    # ✅ ПРИНУДИТЕЛЬНЫЙ ВЫВОД ПРИ КАЖДОМ ВЫЗОВЕ ФУНКЦИИ
    print("\n" + "="*80)
    print("[TRAJECTORY] 🔥 ФУНКЦИЯ calculate_trajectory() ВЫЗВАНА! Вход в simulate_trajectory()")
    print("[TRAJECTORY] 🎯 Позиция мяча: (%.2f, %.2f)" % (game_state.ball_position.x, game_state.ball_position.y))
    print("[TRAJECTORY] 🎮 Позиция платформы: x=%.2f, y=%.2f" % (game_state.paddle_position.x, game_state.paddle_position.y))
    print("[TRAJECTORY] ⚡ Скорость мяча: (%.2f, %.2f)" % (game_state.ball_velocity.x, game_state.ball_velocity.y))
    print("="*80 + "\n")
    
    print("[TRAJECTORY] ➡️ Вход в simulate_trajectory, начальная позиция: (%.2f, %.2f), скорость: (%.2f, %.2f)" %
          (game_state.ball_position.x, game_state.ball_position.y,
           game_state.ball_velocity.x, game_state.ball_velocity.y))
    
    trajectory = []
    sim_ball = Point(game_state.ball_position.x, game_state.ball_position.y)
    sim_vel = Point(game_state.ball_velocity.x, game_state.ball_velocity.y)

    sim_bricks = _create_bricks_copy(game_state)
    paddle_y = game_state.paddle_position.y

    for step_idx in range(max_points):
        print("[TRAJECTORY] 📌 Шаг %d: позиция мяча (%.2f, %.2f), скорость (%.2f, %.2f)" %
              (step_idx, sim_ball.x, sim_ball.y, sim_vel.x, sim_vel.y))
        
        # Рассчитываем следующую позицию
        next_x = sim_ball.x + sim_vel.x
        next_y = sim_ball.y + sim_vel.y
        
        # ✅ ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА: пересекет ли мяч платформу на этом шаге
        if sim_vel.y > 0:
            current_bottom = sim_ball.y + BALL_RADIUS
            next_bottom = next_y + BALL_RADIUS
            
            # ✅ ИСПРАВЛЕНИЕ ДЛЯ СКОРОСТИ >=5: Детектируем проход СКВОЗЬ всю платформу
            # Случай когда мяч пролетает всю высоту платформы за один кадр
            paddle_bottom = paddle_y + game_state.paddle_height
            
            print("[TRAJECTORY] 🔍 Проверка столкновения с платформой: current_bottom=%.2f, paddle_y=%.2f, paddle_bottom=%.2f, next_bottom=%.2f" %
                  (current_bottom, paddle_y, paddle_bottom, next_bottom))
            
            # Проверяем любое пересечение интервала [current_bottom, next_bottom] с интервалом [paddle_y, paddle_bottom]
            if (current_bottom < paddle_bottom) and (next_bottom > paddle_y):
                # ✅ ЛИНЕЙНАЯ ИНТЕРПОЛЯЦИЯ для точного расчета точки соприкосновения
                # Находим долю шага до столкновения
                distance_to_paddle = paddle_y - current_bottom
                step_distance_y = next_bottom - current_bottom
                t = distance_to_paddle / step_distance_y  # 0.0 ... 1.0
                
                # Точная позиция точки касания
                exact_x = sim_ball.x + sim_vel.x * t
                exact_y = paddle_y - BALL_RADIUS
                
                # ✅ ИСПРАВЛЕНИЕ: Проверка горизонтального попадания в платформу
                # Используется точно такая же логика как в реальной физике игры
                paddle_left = game_state.paddle_position.x
                paddle_right = game_state.paddle_position.x + game_state.paddle_width
                
                # Динамический допуск как в реальной физике
                left_tolerance = 75
                right_tolerance = 75
                
                # Увеличиваем допуск если платформа у края экрана
                if paddle_left <= 15:
                    left_tolerance = 200
                if paddle_right >= screen_width - 15:
                    right_tolerance = 200
                
                # Проверяем попадание точки в границы платформы с допусками
                paddle_hit = (paddle_left - left_tolerance <= exact_x <= paddle_right + right_tolerance)
                
                if paddle_hit:
                    print("[TRAJECTORY] 💥 Столкновение с платформой! t=%.4f, точка касания (%.2f, %.2f)" %
                          (t, exact_x, exact_y))
                    
                    # Добавляем текущую позицию (если еще не добавлена)
                    point1 = Point(sim_ball.x, sim_ball.y)
                    trajectory.append(point1)
                    print("[TRAJECTORY] ➕ Добавлена точка: (%.2f, %.2f)" % (point1.x, point1.y))
                    
                    # Добавляем ТОЧНОЕ место касания платформы
                    point2 = Point(exact_x, exact_y)
                    trajectory.append(point2)
                    print("[TRAJECTORY] ➕ Добавлена точка касания: (%.2f, %.2f)" % (point2.x, point2.y))
                    
                    # ✅ ИСПРАВЛЕНО: Расчет отскока от платформы
                    # Инвертируем вертикальную скорость
                    sim_vel.y = -abs(sim_vel.y)
                    
                    # Рассчитываем горизонтальную скорость по точке попадания
                    paddle_center = game_state.paddle_position.x + game_state.paddle_width / 2
                    relative_offset = (exact_x - paddle_center) / (game_state.paddle_width / 2)
                    relative_offset = max(-1.0, min(1.0, relative_offset))
                    
                    max_horizontal_speed = math.hypot(sim_vel.x, sim_vel.y) - 1
                    sim_vel.x = relative_offset * max_horizontal_speed
                    
                    # Устанавливаем мяч в точку касания и пропускаем оставшуюся часть шага
                    sim_ball = Point(exact_x, exact_y)
                    
                    # ✅ ИСПРАВЛЕНО: Обновляем позицию мяча напрямую перед переходом на следующий шаг
                    # Это исключает дублирование точек и удаляет артефакт траектории под платформой
                    next_x = exact_x + sim_vel.x
                    next_y = exact_y + sim_vel.y
                    
                    # ✅ Продолжаем симуляцию вместо выхода
                    print("[TRAJECTORY] ✅ Отскок от платформы выполнен, продолжаем симуляцию. Новая скорость: (%.2f, %.2f)" % (sim_vel.x, sim_vel.y))
                    continue
                else:
                    # ❌ Мяч летит мимо платформы - продолжаем симуляцию дальше
                    print("[TRAJECTORY] ➡️  Мяч пролетает мимо платформы! x=%.2f, границы [%.2f - %.2f] (допуски: -%d/+%d) - продолжаем симуляцию" %
                          (exact_x, paddle_left, paddle_right, left_tolerance, right_tolerance))
        # Если столкновения не произошло - всегда добавляем текущую точку
        point = Point(sim_ball.x, sim_ball.y)
        trajectory.append(point)
        print("[TRAJECTORY] ➕ Добавлена точка: (%.2f, %.2f)" % (point.x, point.y))


        # Обрабатываем отскоки и столкновения
        # Отскок от стен
        if next_x <= 0 or next_x >= screen_width:
            sim_vel.x *= -1
            next_x = max(0, min(screen_width, next_x))

        if next_y <= 0:
            sim_vel.y *= -1
            next_y = max(0, next_y)

        # Столкновение с блоками
        if sim_bricks:
            next_x, next_y, sim_vel = _handle_brick_collision(
                sim_bricks, next_x, next_y, sim_vel
            )

        sim_ball = Point(next_x, next_y)

        if next_y >= screen_height:
            print("[TRAJECTORY] ❌ Выход из цикла: мяч вышел за нижнюю границу экрана, итого точек: %d" % len(trajectory))
            break

    else:
        print("[TRAJECTORY] ❌ Выход из цикла: достигнуто максимальное количество шагов %d, итого точек: %d" % (max_points, len(trajectory)))

    print("[TRAJECTORY] ⬅️ Выход из simulate_trajectory, всего точек в траектории: %d" % len(trajectory))
    return trajectory


def simulate_intersection(
    game_state: GameState, paddle_y: float, screen_width: int
) -> Optional[Point]:
    """Симулирует движение до платформы"""
    ball_x = game_state.ball_position.x
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y

    if abs(vel_y) < 0.1 or vel_y <= 0:
        return None

    time_to_paddle = (paddle_y - game_state.ball_position.y) / vel_y
    if time_to_paddle <= 0 or time_to_paddle > 1000:
        return None

    min_x = BALL_RADIUS
    max_x = screen_width - BALL_RADIUS

    current_x = ball_x
    current_vel_x = vel_x
    remaining_time = time_to_paddle
    bounce_count = 0
    max_bounces = 3

    while (
        remaining_time > 0 and abs(current_vel_x) > 0.001 and bounce_count < max_bounces
    ):
        new_x = current_x + current_vel_x * remaining_time

        if new_x < min_x:
            time_to_wall = (
                (min_x - current_x) / current_vel_x if current_vel_x < 0 else 0
            )
            if time_to_wall > 0 and time_to_wall < remaining_time:
                current_x = min_x
                remaining_time -= time_to_wall
                current_vel_x = -current_vel_x
                bounce_count += 1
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
                bounce_count += 1
            else:
                current_x = new_x
                break
        else:
            current_x = new_x
            break

    return Point(int(current_x), int(paddle_y))


def _create_bricks_copy(game_state: GameState) -> List[Dict]:
    """Создает копию списка блоков для симуляции"""
    sim_bricks = []
    if not game_state.remaining_bricks:
        return sim_bricks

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

    return sim_bricks


def _handle_brick_collision(
    sim_bricks: List[Dict], next_x: float, next_y: float, sim_vel: Point
) -> Tuple[float, float, Point]:
    """Обрабатывает столкновение с блоками"""
    for brick_data in sim_bricks[:]:
        brick_left = brick_data["left"]
        brick_right = brick_data["right"]
        brick_top = brick_data["top"]
        brick_bottom = brick_data["bottom"]

        if (
            brick_left - BALL_RADIUS <= next_x <= brick_right + BALL_RADIUS
            and brick_top - BALL_RADIUS <= next_y <= brick_bottom + BALL_RADIUS
        ):
            center_in_brick = (
                brick_left <= next_x <= brick_right
                and brick_top <= next_y <= brick_bottom
            )
            closest_x = max(brick_left, min(next_x, brick_right))
            closest_y = max(brick_top, min(next_y, brick_bottom))
            distance = math.sqrt((next_x - closest_x) ** 2 + (next_y - closest_y) ** 2)

            if center_in_brick or distance <= BALL_RADIUS:
                # Определяем сторону столкновения
                overlap_left = next_x - brick_left
                overlap_right = brick_right - next_x
                overlap_top = next_y - brick_top
                overlap_bottom = brick_bottom - next_y
                
                min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)
                
                # Коррекция позиции мяча и инверсия соответствующей оси
                if min_overlap == overlap_top:
                    # Столкновение сверху блока
                    next_y = brick_top - BALL_RADIUS
                    sim_vel.y = -abs(sim_vel.y)
                elif min_overlap == overlap_bottom:
                    # Столкновение снизу блока
                    next_y = brick_bottom + BALL_RADIUS
                    sim_vel.y = abs(sim_vel.y)
                elif min_overlap == overlap_left:
                    # Столкновение слева блока
                    next_x = brick_left - BALL_RADIUS
                    sim_vel.x = -abs(sim_vel.x)
                elif min_overlap == overlap_right:
                    # Столкновение справа блока
                    next_x = brick_right + BALL_RADIUS
                    sim_vel.x = abs(sim_vel.x)
                
                # Удаляем блок из симуляции после столкновения
                sim_bricks.remove(brick_data)
                break

    return next_x, next_y, sim_vel
