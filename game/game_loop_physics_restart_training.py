"""
Training/restart logic extracted from game_loop_physics_restart.
"""


import math
import random
import sys
import threading
import time
from typing import Tuple, Optional, Any

from game.game_config import (
    BRICK_COLS,
    BRICK_ROWS,
    MAX_LIVES,
    BALL_SPEED_MAX,
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MIN,
    BALL_SPEED_REDUCTION_ON_LOSS,
    RANDOM_BALL_START_DIRECTION,
    BALL_SIZE,
)
from game.game_models import Ball, Paddle
from game.game_utils import build_bricks
from ai.ai_player import AIPlayer
from game import game_state

def _run_restart_ai_processing(
    ai_player: Any,
    ai_result: dict,
    is_victory: bool,
    score: int,
    game_time_seconds: int,
    training_mode: bool,
    next_speed: int = 0,
    next_bricks: int = 0,
) -> None:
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
    if not getattr(sys, "frozen", False) and next_speed > 0:
        # Вычисляем количество кирпичей ИЗ НОВОГО состояния игры, а не из параметра.
        # Параметр берется ДО генерации нового уровня (= 0 после победы).
        actual_bricks = 0
        if ai_player and hasattr(ai_player, 'current_game_state') and ai_player.current_game_state:
            try:
                actual_bricks = len(ai_player.current_game_state.remaining_bricks)
            except Exception:
                actual_bricks = next_bricks
        else:
            actual_bricks = next_bricks
        print(f"[GAME RESTART] Скорость: {next_speed}  Кирпичей: {actual_bricks}")
        print()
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

    # ✅ ИСПРАВЛЕНО: Диапазон углов 35°-55°, исключены граничные 30° и 60°
    # Это убирает слишком горизонтальные полеты при которых платформа не успевает
    if use_left_sector:
        # Левый сектор: от -55° до -35°
        angle_degrees = random.uniform(-55, -35)
    else:
        # Правый сектор: от +35° до +55°
        angle_degrees = random.uniform(35, 55)

    # Конвертируем в радианы
    angle_radians = math.radians(angle_degrees)
    # Получаем скорость мяча
    speed = ball.get_speed()
    # Вычисляем компоненты скорости
    # vel_x = speed * sin(angle), vel_y = -speed * cos(angle) (отрицательный, т.к. мяч движется вверх)
    vel_x = round(speed * math.sin(angle_radians))
    vel_y = round(-speed * math.cos(angle_radians))

    # Убеждаемся, что vel_y всегда отрицательный (мяч движется вверх)
    if vel_y > 0:
        vel_y = -vel_y

    # Убеждаемся, что скорость не равна нулю
    if vel_x == 0 and vel_y == 0:
        vel_x = speed if random.choice([True, False]) else -speed
        vel_y = -speed

    return vel_x, vel_y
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
    _consecutive_perfect_wins = game_state.game.get("consecutive_perfect_wins", 0)

    # ✅ ИСПРАВЛЕНО: Увеличение скорости теперь ТОЛЬКО в on_game_end() в AIPlayer
    # Убрано дублирующее увеличение которое давало +2 скорости за победу
    if is_victory:
        victory_counter = game_state.game.get("victory_counter", 0)

        # Инкрементируем счетчик побед
        new_victory_counter = victory_counter + 1
        game_state.game.set("victory_counter", new_victory_counter)

        # ✅ Теперь используем уже обновленную скорость из AI (fallback = 25)
        if ai_player and hasattr(ai_player, "performance_metrics"):
            new_speed = ai_player.performance_metrics.get(
                "current_ball_speed", BALL_SPEED_DEFAULT
            )
            ball.set_speed(new_speed)

            logger.info(
                f"[SPEED] Используется обновленная скорость после победы: {new_speed}"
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

    # Обучаем AI на результате игры в отдельном потоке
    ai_result = {
        "action_type": "game_end",
        "success": is_victory,
        "final_score": score,
        "game_duration": game_time_seconds,
        "bricks_remaining": len(bricks) if not is_victory else 0,
        "bricks_destroyed": total_bricks_destroyed,
        "lives_lost": MAX_LIVES if not is_victory else lives_lost,
    }

    # Определяем скорость и количество кирпичей для следующего раунда (для [GAME RESTART])
    if ai_player and hasattr(ai_player, "performance_metrics"):
        _next_speed = ai_player.performance_metrics.get("current_ball_speed", 
            settings_manager.get_ball_speed() if settings_manager else 0)
    else:
        _next_speed = settings_manager.get_ball_speed() if settings_manager else 0
    _next_bricks = len(bricks)
    threading.Thread(
        target=_run_restart_ai_processing,
        args=(ai_player, ai_result, is_victory, score, game_time_seconds, training_mode, _next_speed, _next_bricks),
        daemon=True,
    ).start()

    # КРИТИЧНО: Сбрасываем все трекеры состояния AI перед новой игрой
    ai_player._reset_game_state_trackers()

    # Автоматически перезапускаем игру в режиме обучения
    new_paddle = Paddle()
    new_ball = Ball()
    # ✅ ИСПРАВЛЕНО: ПРИ ПЕРЕЗАПУСКЕ ИСПОЛЬЗУЕМ СКОРОСТЬ ИЗ performance_metrics
    # ✅ ТЕПЕРЬ ЗНАЧЕНИЕ ПО УМОЛЧАНИЮ = 25 (BALL_SPEED_DEFAULT)
    if ai_player and hasattr(ai_player, "performance_metrics"):
        target_speed = ai_player.performance_metrics.get(
            "current_ball_speed", BALL_SPEED_DEFAULT
        )
    else:
        target_speed = settings_manager.get_ball_speed()
    target_speed = max(BALL_SPEED_MIN, min(BALL_SPEED_MAX, int(target_speed)))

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

    # ⛔ [GAME RESTART] перенесён в _print_console_summary (печатается ПОСЛЕ статистики)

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
