"""
Логика перезапуска игры, обработки потери жизней и победы
в отдельном модуле, выделенном из game_loop_physics.py.
"""

import math
import random
import sys
import time
from typing import Tuple, Optional, Any

from .game_config import (
    BRICK_COLS,
    BRICK_ROWS,
    MAX_LIVES,
    BALL_SPEED_MAX,
    BALL_SPEED_DEFAULT,
    BALL_SPEED_REDUCTION_ON_LOSS,
    RANDOM_BALL_START_DIRECTION,
)
from .game_models import Ball, Paddle
from .game_utils import build_bricks
from ai.ai_player import AIPlayer


def set_random_ball_angle(ball: Ball) -> Tuple[int, int]:
    """
    Устанавливает рандомный угол для мяча.

    ✅ ИСПРАВЛЕНО: Использует секторы 30-60° влево или вправо, исключая почти вертикальные углы (-30° до +30°).
    Это предотвращает вертикальное движение мяча и дает платформе больше времени на реакцию.

    Args:
        ball: Объект мяча

    Returns:
        Tuple[int, int]: (vel_x, vel_y) - компоненты скорости
    """
    # ✅ НОВАЯ ЛОГИКА: Секторы от 30° до 60° влево или вправо, исключая -30° до +30°
    # Сектор 1: от -60° до -30° (влево)
    # Сектор 2: от +30° до +60° (вправо)
    # Исключен: от -30° до +30° (почти вертикально)

    # Выбираем случайно левый или правый сектор
    use_left_sector = random.choice([True, False])

    if use_left_sector:
        # Левый сектор: от -60° до -30°
        angle_degrees = random.uniform(-60, -30)
    else:
        # Правый сектор: от +30° до +60°
        angle_degrees = random.uniform(30, 60)

    # Конвертируем в радианы
    angle_radians = math.radians(angle_degrees)
    # Получаем скорость мяча
    speed = ball.get_speed()
    # Вычисляем компоненты скорости
    # vel_x = speed * sin(angle), vel_y = -speed * cos(angle) (отрицательный, т.к. мяч движется вверх)
    vel_x = int(speed * math.sin(angle_radians))
    vel_y = int(-speed * math.cos(angle_radians))

    # Убеждаемся, что vel_y всегда отрицательный (мяч движется вверх)
    if vel_y > 0:
        vel_y = -vel_y

    # Убеждаемся, что скорость не равна нулю
    if vel_x == 0 and vel_y == 0:
        vel_x = speed if random.choice([True, False]) else -speed
        vel_y = -speed

    return vel_x, vel_y


# Глобальные переменные для отслеживания последовательных побед с сохранением жизней
_consecutive_perfect_wins: int = (
    0  # Количество последовательных побед без потери жизней
)


def handle_game_restart_training(
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    lives_left: int,
    game_start_time: float,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    settings_manager: Any,
    logger: Any,
    is_victory: bool = False,
) -> Tuple[Paddle, Ball, list, int, int, bool, bool, float]:
    """
    Обрабатывает перезапуск игры в режиме обучения.

    Args:
        ball: Объект мяча
        paddle: Объект платформы
        bricks: Список кирпичей
        score: Текущий счет
        lives_left: Количество жизней
        game_start_time: Время начала игры
        training_mode: Режим обучения
        ai_player: Объект AI игрока
        settings_manager: Менеджер настроек
        logger: Логгер
        is_victory: Победа (True) или проигрыш (False)

    Returns:
        Tuple: (new_paddle, new_ball, new_bricks, new_score, new_lives_left, game_over, game_started, new_game_start_time)
    """
    global _consecutive_perfect_wins

    # Проверяем условие для увеличения скорости мяча:
    # - Это победа
    # - Все жизни сохранены (lives_left == MAX_LIVES)
    # - Уже есть хотя бы одна последовательная победа с сохранением жизней
    if is_victory and lives_left == MAX_LIVES:
        # Увеличиваем счетчик последовательных побед без потери жизней
        _consecutive_perfect_wins += 1
        logger.info(
            f"[PERFECT WIN] Последовательных побед без потери жизней: {_consecutive_perfect_wins}"
        )
    else:
        # Сбрасываем счетчик, если условие не выполнено
        _consecutive_perfect_wins = 0

    # Если было хотя бы 6 последовательных побед без потери жизней (2 игры по 3 матча), увеличиваем скорость мяча
    if _consecutive_perfect_wins >= 6:
        # Увеличиваем скорость мяча на 1 (до максимума)
        # Получаем текущую скорость из AI и увеличиваем её
        current_ai_speed = (
            ai_player.get_optimal_ball_speed() if ai_player else ball.current_speed
        )
        if current_ai_speed < BALL_SPEED_MAX:
            new_speed = min(BALL_SPEED_MAX, current_ai_speed + 1)
            # Обновляем скорость в AI
            if ai_player and hasattr(ai_player, "training_parameters"):
                ai_player.training_parameters["ball_speed"] = new_speed
            logger.info(
                f"[SPEED RESTORE] Скорость мяча увеличена до {new_speed} после {_consecutive_perfect_wins} последовательных побед"
            )
    if not training_mode or ai_player is None:
        # В обычном режиме не перезапускаем автоматически
        return paddle, ball, bricks, score, lives_left, True, False, game_start_time

    # Рассчитываем время игры
    game_time_seconds = int(time.time() - game_start_time)

    # В режиме обучения считаем кубики за весь матч
    total_bricks_destroyed = (BRICK_ROWS * BRICK_COLS) - len(bricks)
    lives_lost = MAX_LIVES - lives_left if not is_victory else MAX_LIVES - lives_left

    # Обновляем финальную статистику обучения
    ai_player.update_training_stats(
        total_bricks_destroyed,
        game_time_seconds,
        MAX_LIVES if not is_victory else lives_lost,
    )

    # Обучаем AI на результате игры
    ai_result = {
        "action_type": "game_end",
        "success": is_victory,
        "final_score": score,
        "game_duration": game_time_seconds,
        "bricks_remaining": len(bricks) if not is_victory else 0,
        "bricks_destroyed": total_bricks_destroyed,
        "lives_lost": MAX_LIVES if not is_victory else lives_lost,
    }

    try:
        ai_player.learn_from_result(ai_result)
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[GAME RESTART ERROR] Ошибка в learn_from_result: {e}")
            import traceback

            traceback.print_exc()

    try:
        if hasattr(ai_player, "on_game_end"):
            ai_player.on_game_end(
                is_victory, score, game_time_seconds, training_mode=training_mode
            )
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[GAME RESTART ERROR] Ошибка в on_game_end: {e}")
            import traceback

            traceback.print_exc()

    # КРИТИЧНО: Сбрасываем все трекеры состояния AI перед новой игрой
    ai_player._reset_game_state_trackers()

    # Автоматически перезапускаем игру в режиме обучения
    new_paddle = Paddle()
    new_ball = Ball()
    # ✅ ИСПРАВЛЕНО: При перезапуске игры после поражения СОХРАНЯЕМ достигнутую скорость минус значение константы
    # Скорость никогда не сбрасывается ниже базового значения и выше максимального
    target_speed = max(
        BALL_SPEED_DEFAULT,
        min(BALL_SPEED_MAX, ball.current_speed - BALL_SPEED_REDUCTION_ON_LOSS),
    )
    new_ball.set_speed(target_speed)
    new_ball.reset(new_paddle.rect)
    new_ball.vel_y = 0

    # Генерация кирпичей при победе или дефолтные
    try:
        from .level_generator import generate_new_level
    except ImportError:
        try:
            from game.level_generator import generate_new_level
        except ImportError:
            generate_new_level = None

    try:
        from .game_config import ENABLE_LEVEL_GENERATION
    except ImportError:
        try:
            from game.game_config import ENABLE_LEVEL_GENERATION
        except ImportError:
            ENABLE_LEVEL_GENERATION = False

    if is_victory and ENABLE_LEVEL_GENERATION and generate_new_level is not None:
        new_bricks = generate_new_level()
        print(f"[LEVEL GEN] Сгенерировано кирпичей: {len(new_bricks)}")
    else:
        new_bricks = build_bricks()

    new_score = 0
    new_lives_left = MAX_LIVES  # Восстанавливаем жизни для нового матча
    game_over = False
    game_started = True  # Автоматически запускаем
    # ✅ Рандомизация направления мяча при перезапуске (если включена)
    if RANDOM_BALL_START_DIRECTION:
        new_ball.vel_x, new_ball.vel_y = set_random_ball_angle(new_ball)
    else:
        new_ball.vel_x = new_ball.get_speed()  # Направление вправо (по умолчанию)
        new_ball.vel_y = -new_ball.get_speed()
    new_game_start_time = time.time()

    # КРИТИЧНО: Сразу обновляем состояние игры для AI после перезапуска
    ai_player.update_game_state(
        new_ball, new_paddle, new_bricks, new_score, int(new_game_start_time)
    )

    # КРИТИЧНО: Логируем перезапуск игры
    if not getattr(sys, "frozen", False):
        restart_type = "ПОБЕДА" if is_victory else "ПОРАЖЕНИЕ"

        # Генерация нового уровня при победе
        if is_victory:
            # Кирпичи уже сгенерированы выше (new_bricks)
            # Здесь только логируем информацию
            pass

        direction_info = "рандом" if RANDOM_BALL_START_DIRECTION else "фикс"
        angle_degrees = int(math.degrees(math.atan2(new_ball.vel_x, -new_ball.vel_y)))
        direction_text = (
            "влево"
            if new_ball.vel_x < 0
            else "вправо" if new_ball.vel_x > 0 else "прямо"
        )
        print(f"[GAME RESTART] Игра перезапущена после {restart_type}!")
        print(
            f"[GAME RESTART] Мяч: скорость={new_ball.get_speed()}, направление={direction_text} ({direction_info}), "
            f"угол={angle_degrees}°, vel_x={new_ball.vel_x}, vel_y={new_ball.vel_y} | Платформа: x={new_paddle.rect.x} | Кирпичей: {len(new_bricks)}"
        )

    ai_player.performance_logger.log_ball_paddle_positions(
        new_ball.rect.centerx,
        new_ball.rect.centery,
        new_ball.vel_x,
        new_ball.vel_y,
        new_paddle.rect.x,
        new_paddle.rect.y,
        new_paddle.rect.width,
        new_paddle.rect.height,
        "GAME_RESTART_AFTER_WIN" if is_victory else "GAME_RESTART_AFTER_LOSS",
    )

    # Логируем начало новой игры
    if ai_player.current_game_state:
        ai_player.performance_logger.log_game_start(ai_player.current_game_state)

    return (
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_lives_left,
        game_over,
        game_started,
        new_game_start_time,
    )


def handle_paddle_side_collision(
    ball: Ball,
    paddle: Paddle,
    lives_left: int,
    game_over: bool,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    bricks: list,
    score: int,
    game_start_time: float,
    settings_manager: Any,
) -> Tuple[
    bool,
    int,
    bool,
    Optional[Paddle],
    Optional[Ball],
    Optional[list],
    Optional[int],
    Optional[AIPlayer],
    Optional[float],
]:
    """
    Обрабатывает боковое столкновение мяча с платформой (потеря мяча).

    Args:
        ball: Объект мяча
        paddle: Объект платформы
        lives_left: Текущее количество жизней
        game_over: Флаг окончания игры
        frame_counter: Счетчик кадров
        training_mode: Режим обучения
        ai_player: Объект AI игрока
        logger: Логгер
        bricks: Список кирпичей
        score: Текущий счет
        game_start_time: Время начала игры
        settings_manager: Менеджер настроек

    Returns:
        Tuple: (should_continue, new_lives_left, new_game_over, new_paddle, new_ball, new_bricks, new_score, new_ai_player, new_game_start_time)
        should_continue: Продолжить обработку кадра (False если нужно пропустить)
        new_lives_left: Новое количество жизней
        new_game_over: Новый флаг окончания игры
        new_paddle: Новая платформа (если перезапуск)
        new_ball: Новый мяч (если перезапуск)
        new_bricks: Новые кирпичи (если перезапуск)
        new_score: Новый счет (если перезапуск)
        new_ai_player: Новый AI игрок (если перезапуск)
        new_game_start_time: Новое время начала игры (если перезапуск)
    """
    if frame_counter <= 3:
        logger.debug(
            f"[AI DEBUG] ball_hits_paddle_side=True, обрабатываем боковое столкновение"
        )
    # Мяч попал на боковую сторону платформы - это потеря мяча
    new_lives_left = lives_left - 1
    # ✅ ИСПРАВЛЕНО: Скорость уже уменьшается в game_loop_physics.py строка 226
    # Убрали дублирующий вызов который снижал скорость в 2 раза больше чем нужно
    if new_lives_left > 0:
        # КРИТИЧНО: Правильно сбрасываем мяч после бокового удара
        ball.reset(paddle.rect)
        # КРИТИЧНО: Принудительно устанавливаем мяч ВЫШЕ платформы, чтобы избежать прилипания
        ball_radius = BALL_SIZE // 2
        ball.rect.centery = paddle.rect.top - ball_radius - 5
        # КРИТИЧНО: Убеждаемся, что мяч не находится внутри платформы
        if ball.rect.colliderect(paddle.rect):
            ball.rect.centery = paddle.rect.top - ball_radius - 15
        # КРИТИЧНО: Сбрасываем все трекеры после бокового удара
        if training_mode and ai_player is not None:
            ai_player._reset_game_state_trackers()

        # Логируем потерю мяча из-за бокового удара
        if training_mode and ai_player is not None:
            ai_result = {
                "action_type": "paddle_side_hit",
                "success": False,
                "confidence": 0.0,
                "ball_speed": ball.get_speed(),
                "remaining_bricks": len(bricks),
            }
            ai_player.learn_from_result(ai_result)
            ai_player._log_paddle_movement(
                paddle.rect.centerx,
                paddle.rect.centerx,
                f"ПОТЕРЯ МЯЧА: боковой удар о платформу. Мяч X={ball.rect.centerx}, "
                f"Платформа X={paddle.rect.centerx}, Платформа left={paddle.rect.left}, right={paddle.rect.right}",
                0.0,
            )

        return True, new_lives_left, False, None, None, None, None, None, None
    else:
        # Все жизни потрачены - перезапускаем в режиме обучения
        new_game_over = True
        if training_mode and ai_player is not None:
            # Перезапускаем игру в режиме обучения
            (
                new_paddle,
                new_ball,
                new_bricks,
                new_score,
                new_lives_left,
                new_game_over,
                _,
                new_game_start_time,
            ) = handle_game_restart_training(
                ball,
                paddle,
                bricks,
                score,
                new_lives_left,
                game_start_time,
                training_mode,
                ai_player,
                settings_manager,
                logger,
                is_victory=False,
            )
            return (
                False,
                new_lives_left,
                new_game_over,
                new_paddle,
                new_ball,
                new_bricks,
                new_score,
                ai_player,
                new_game_start_time,
            )
        else:
            return (
                True,
                new_lives_left,
                new_game_over,
                None,
                None,
                None,
                None,
                None,
                None,
            )


def handle_all_lives_lost_after_ball_loss(
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    lives_left: int,
    game_start_time: float,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    settings_manager: Any,
) -> Tuple[
    bool,
    Optional[Paddle],
    Optional[Ball],
    Optional[list],
    Optional[int],
    Optional[int],
    Optional[bool],
    Optional[bool],
    Optional[float],
    Optional[AIPlayer],
]:
    """
    Обрабатывает потерю всех жизней после потери мяча (ball.rect.bottom > paddle.rect.top).

    Args:
        ball: Объект мяча
        paddle: Объект платформы
        bricks: Список кирпичей
        score: Текущий счет
        lives_left: Текущее количество жизней (должно быть 0)
        game_start_time: Время начала игры
        frame_counter: Счетчик кадров
        training_mode: Режим обучения
        ai_player: Объект AI игрока
        logger: Логгер
        settings_manager: Менеджер настроек

    Returns:
        Tuple: (should_continue, new_paddle, new_ball, new_bricks, new_score, new_lives_left, new_game_over, new_game_started, new_game_start_time, new_ai_player)
        should_continue: Продолжить обработку кадра (False если нужно пропустить)
        new_paddle: Новая платформа (если перезапуск)
        new_ball: Новый мяч (если перезапуск)
        new_bricks: Новые кирпичи (если перезапуск)
        new_score: Новый счет (если перезапуск)
        new_lives_left: Новое количество жизней (если перезапуск)
        new_game_over: Новый флаг окончания игры (если перезапуск)
        new_game_started: Новый флаг запуска игры (если перезапуск)
        new_game_start_time: Новое время начала игры (если перезапуск)
        new_ai_player: Новый AI игрок (если перезапуск)
    """
    if lives_left > 0:
        return True, None, None, None, None, None, None, None, None, None

    # КРИТИЧНО: Логируем окончание жизней
    if training_mode:
        if not getattr(sys, "frozen", False):
            print(
                f"[GAME END] Все жизни потрачены (ball.rect.bottom > paddle.rect.top)! lives_left={lives_left}, training_mode={training_mode}"
            )
    new_game_over = True
    # Рассчитываем время игры и сохраняем результат
    game_time_seconds = int(time.time() - game_start_time)

    # Обучаем AI на результате игры (проигрыш)
    if training_mode and ai_player is not None:
        # В режиме обучения считаем кубики за весь матч (пока не потратятся все жизни)
        total_bricks_destroyed = (BRICK_ROWS * BRICK_COLS) - len(bricks)

        # Обновляем финальную статистику обучения
        ai_player.update_training_stats(
            total_bricks_destroyed,
            game_time_seconds,
            MAX_LIVES,  # Все жизни потрачены
        )

        ai_result = {
            "action_type": "game_end",
            "success": False,  # Игра проиграна
            "final_score": score,
            "game_duration": game_time_seconds,
            "bricks_remaining": len(bricks),
            "bricks_destroyed": total_bricks_destroyed,
            "lives_lost": MAX_LIVES,  # Все жизни потрачены
        }
        try:
            ai_player.learn_from_result(ai_result)
        except Exception as e:
            if not getattr(sys, "frozen", False):
                print(f"[GAME RESTART ERROR] Ошибка в learn_from_result: {e}")
                import traceback

                traceback.print_exc()

        try:
            if hasattr(ai_player, "on_game_end"):
                ai_player.on_game_end(
                    False, score, game_time_seconds, training_mode=training_mode
                )
        except Exception as e:
            if not getattr(sys, "frozen", False):
                print(f"[GAME RESTART ERROR] Ошибка в on_game_end: {e}")
                import traceback

                traceback.print_exc()

    # В режиме обучения не показываем экран результатов, сразу перезапускаем
    if training_mode and ai_player is not None:
        # Перезапускаем игру в режиме обучения
        (
            new_paddle,
            new_ball,
            new_bricks,
            new_score,
            new_lives_left,
            new_game_over,
            new_game_started,
            new_game_start_time,
        ) = handle_game_restart_training(
            ball,
            paddle,
            bricks,
            score,
            lives_left,
            game_start_time,
            training_mode,
            ai_player,
            settings_manager,
            logger,
            is_victory=False,
        )
        return (
            False,
            new_paddle,
            new_ball,
            new_bricks,
            new_score,
            new_lives_left,
            new_game_over,
            new_game_started,
            new_game_start_time,
            ai_player,
        )

    return False, None, None, None, None, None, new_game_over, None, None, None


def apply_restart_result(
    new_paddle: Optional[Paddle],
    new_ball: Optional[Ball],
    new_bricks: Optional[list],
    new_score: Optional[int],
    new_lives_left: Optional[int],
    new_game_over: Optional[bool],
    new_game_started: Optional[bool],
    new_game_start_time: Optional[float],
    new_ai_player: Optional[AIPlayer],
    paddle: Paddle,
    ball: Ball,
    bricks: list,
    score: int,
    lives_left: int,
    game_over: bool,
    game_started: bool,
    game_start_time: float,
    ai_player: Optional[AIPlayer],
) -> Tuple[Paddle, Ball, list, int, int, bool, bool, float, Optional[AIPlayer]]:
    """
    Применяет результаты перезапуска игры.

    Args:
        new_paddle: Новая платформа (если перезапуск)
        new_ball: Новый мяч (если перезапуск)
        new_bricks: Новые кирпичи (если перезапуск)
        new_score: Новый счет (если перезапуск)
        new_lives_left: Новое количество жизней (если перезапуск)
        new_game_over: Новый флаг окончания игры (если перезапуск)
        new_game_started: Новый флаг запуска игры (если перезапуск)
        new_game_start_time: Новое время начала игры (если перезапуск)
        new_ai_player: Новый AI игрок (если перезапуск)
        paddle: Текущая платформа
        ball: Текущий мяч
        bricks: Текущие кирпичи
        score: Текущий счет
        lives_left: Текущее количество жизней
        game_over: Текущий флаг окончания игры
        game_started: Текущий флаг запуска игры
        game_start_time: Текущее время начала игры
        ai_player: Текущий AI игрок

    Returns:
        Tuple: (paddle, ball, bricks, score, lives_left, game_over, game_started, game_start_time, ai_player)
    """
    if new_paddle is not None:
        # Type narrowing: if new_paddle is not None, all other new_* values should also be not None
        # This is guaranteed by the calling code (handle_game_restart_training returns all values together)
        assert (
            new_ball is not None
        ), "new_ball must not be None when new_paddle is not None"
        assert (
            new_bricks is not None
        ), "new_bricks must not be None when new_paddle is not None"
        assert (
            new_score is not None
        ), "new_score must not be None when new_paddle is not None"
        assert (
            new_lives_left is not None
        ), "new_lives_left must not be None when new_paddle is not None"
        assert (
            new_game_over is not None
        ), "new_game_over must not be None when new_paddle is not None"
        assert (
            new_game_started is not None
        ), "new_game_started must not be None when new_paddle is not None"
        assert (
            new_game_start_time is not None
        ), "new_game_start_time must not be None when new_paddle is not None"
        # Защитная проверка: если new_ai_player None - используем существующий
        if new_ai_player is None:
            new_ai_player = ai_player
            
        return (
            new_paddle,
            new_ball,
            new_bricks,
            new_score,
            new_lives_left,
            new_game_over,
            new_game_started,
            new_game_start_time,
            new_ai_player,
        )
    return (
        paddle,
        ball,
        bricks,
        score,
        lives_left,
        game_over,
        game_started,
        game_start_time,
        ai_player,
    )


def handle_victory_check(
    bricks: list,
    ball: Ball,
    paddle: Paddle,
    score: int,
    lives_left: int,
    game_start_time: float,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    training_rounds: int,
    settings_manager: Any,
) -> Tuple[
    bool,
    Optional[Paddle],
    Optional[Ball],
    Optional[list],
    Optional[int],
    Optional[int],
    Optional[bool],
    Optional[bool],
    Optional[float],
    Optional[AIPlayer],
    Optional[int],
]:
    """
    Обрабатывает проверку победы (все кирпичи сбиты).
    В авторежиме сразу перезапускает игру без показа экранов результатов.

    Args:
        bricks: Список кирпичей
        ball: Объект мяча
        paddle: Объект платформы
        score: Текущий счет
        lives_left: Количество жизней
        game_start_time: Время начала игры
        frame_counter: Счетчик кадров
        training_mode: Режим обучения (всегда True)
        ai_player: Объект AI игрока
        logger: Логгер
        settings_manager: Менеджер настроек
        training_rounds: Количество раундов обучения

    Returns:
        Tuple: (should_exit, new_paddle, new_ball, new_bricks, new_score, new_lives_left, new_game_over, new_game_started, new_game_start_time, new_ai_player, new_training_rounds)
    """
    # DEBUG: Логируем входящие параметры для диагностики
    logger.debug(
        f"[HANDLE_VICTORY_CHECK] START - training_rounds type={type(training_rounds)}, "
        f"value={training_rounds}, ai_player type={type(ai_player) if ai_player else None}"
    )
    # ✅ Безопасная проверка типа параметра training_rounds
    if isinstance(training_rounds, AIPlayer):
        # Логируем ошибку ТОЛЬКО ОДИН РАЗ при первом возникновении
        if not hasattr(handle_victory_check, '_error_logged'):
            logger.error(
                f"[CRITICAL BUG] training_rounds передан как AIPlayer! Используем training_rounds=0. "
                f"Это означает ошибку порядка параметров при вызове функции."
            )
            handle_victory_check._error_logged = True
        actual_training_rounds = 0
    elif not isinstance(training_rounds, int) or training_rounds < 0:
        if not hasattr(handle_victory_check, '_type_error_logged'):
            logger.error(
                f"[BUG] Некорректное значение training_rounds: тип={type(training_rounds)}, значение={training_rounds}. Используем 0."
            )
            handle_victory_check._type_error_logged = True
        actual_training_rounds = 0
    else:
        actual_training_rounds = training_rounds
        
    if len(bricks) > 0:
        return False, None, None, None, None, None, None, None, None, None, None

    # В режиме обучения не показываем экран результатов, сразу перезапускаем
    # Перезапускаем игру в режиме обучения
    (
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_lives_left,
        new_game_over,
        new_game_started,
        new_game_start_time,
    ) = handle_game_restart_training(
        ball,
        paddle,
        bricks,
        score,
        lives_left,
        game_start_time,
        training_mode,
        ai_player,
        settings_manager,
        logger,
        is_victory=True,
    )
    # ✅ ИСПРАВЛЕНО: Используем actual_training_rounds вместо training_rounds
    # для корректного инкрементирования счётчика раундов
    return (
        False,
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_lives_left,
        new_game_over,
        new_game_started,
        new_game_start_time,
        ai_player,
        actual_training_rounds + 1,
    )
