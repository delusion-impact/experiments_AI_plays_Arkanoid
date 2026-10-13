# -*- coding: utf-8 -*-
# Игра Арканоид
# Версия импортируется из централизованного файла version.py


import os
import sys

# КРИТИЧНО: Отключаем генерацию .pyc файлов, чтобы избежать проблем
# с правами доступа и устаревшими байт-кодами при разработке и в exe сборке
sys.dont_write_bytecode = True


# Настройка кодировки консоли ДО любого вывода
def _setup_console_encoding(os=None) -> None:
    """Настройка кодировки консоли для Windows и перенаправление вывода
    в exe сборке"""
    if getattr(sys, "frozen", False):
        import io

        try:
            sys.stdout = io.StringIO()
            sys.stderr = io.StringIO()
        except (AttributeError, ValueError):
            try:
                devnull = os.devnull
                sys.stdout = open(devnull, "w")
                sys.stderr = open(devnull, "w")
            except Exception:
                pass
    elif sys.platform == "win32":
        try:
            import io

            if not hasattr(sys.stdout, "buffer") or not hasattr(
                sys.stderr, "buffer"
            ):
                return

            sys.stdout = io.TextIOWrapper(
                sys.stdout.buffer,
                encoding="utf-8",
                errors="replace",
                line_buffering=True,
                write_through=True,
            )
            sys.stderr = io.TextIOWrapper(
                sys.stderr.buffer,
                encoding="utf-8",
                errors="replace",
                line_buffering=True,
                write_through=True,
            )
        except (AttributeError, ValueError):
            try:
                import os

                os.system("chcp 65001 >nul 2>&1")
            except Exception:
                pass


_setup_console_encoding()

# Скрыть сообщение поддержки pygame ДО импорта pygame
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

# Исправление для запуска файла напрямую: добавляем корневую директорию
# проекта в sys.path. Это должно быть ПЕРЕД всеми относительными импортами
if __name__ == "__main__":
    current_file = os.path.abspath(__file__)
    current_dir = os.path.dirname(current_file)
    project_root = os.path.dirname(current_dir)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

import logging
import logging.handlers

# КРИТИЧНО: Настраиваем логирование ПЕРЕД импортом всех модулей
import queue
import time

from ai.rotating_file_handler import RotatingLinesFileHandler
from ai.utils.loggers_async import get_async_logging_setup
from game.freeze_monitor import FreezeMonitor
from game.game_loop_ai import (
    initialize_ai_before_game_loop,
)
from game.game_loop_initialization import (
    create_ai_player_system,
    finalize_game_setup,
    init_pygame_and_display,
    initialize_game_objects,
    initialize_game_variables,
    render_loading_message,
    setup_logging,
    start_background_music,
)
from game.game_loop_main import run_game_loop
from game.game_utils import suppress_pkg_resources_warnings

logger = setup_logging()

# Импортируем pygame с ограниченным подавлением предупреждений
with suppress_pkg_resources_warnings():
    import pygame  # type: ignore[reportMissingImports]

from game.game_config import MAX_LIVES


def _initialize_game_environment(
    logger: logging.Logger,
) -> tuple:
    """Выполняет полную инициализацию игры и возвращает все объекты
    и переменные состояния.

    Returns:
        (screen, clock, font, big_font, settings_manager, score,
         lives_left, game_over, game_started, running, sound_enabled,
         training_mode, training_rounds, ai_player, paddle, ball, bricks,
         game_start_time, frame_counter, freeze_monitor)
    """
    screen, clock, font, big_font, settings_manager = init_pygame_and_display()

    game_vars = initialize_game_variables()
    score = game_vars["score"]
    lives_left = game_vars["lives_left"]
    game_over = game_vars["game_over"]
    game_started = game_vars["game_started"]
    running = game_vars["running"]
    sound_enabled = game_vars["sound_enabled"]
    training_mode = game_vars["training_mode"]
    training_rounds = game_vars["training_rounds"]
    ai_player = game_vars["ai_player"]

    render_loading_message(screen, "Инициализация объектов игры...", font)
    paddle, ball, bricks, score = initialize_game_objects(settings_manager)
    game_over = False
    game_started = False

    if training_mode:
        render_loading_message(screen, "Создание AI-системы...", font)
        ai_player = create_ai_player_system(logger)
        render_loading_message(screen, "AI-система готова.", font)

    lives_left = MAX_LIVES
    start_background_music(sound_enabled, settings_manager)
    game_start_time = time.time()

    game_started = True
    render_loading_message(
        screen,
        "Настройка AI-игрока (загрузка библиотек)...",
        font,
    )
    if training_mode and ai_player is not None:
        try:
            from ai.lazy_learning_system import get_lazy_learning_system

            get_lazy_learning_system()
        except Exception:
            logger.debug(
                "[AI DEBUG] Lazy learning system preload failed "
                "(non-critical)"
            )

    finalize_game_setup(
        ball,
        paddle,
        training_mode,
        ai_player,
        settings_manager,
        logger,
        game_start_time,
    )

    frame_counter = 0
    if training_mode and ai_player is not None:
        initialize_ai_before_game_loop(
            ai_player,
            ball,
            paddle,
            bricks,
            score,
            game_start_time,
            logger,
        )

    logger.debug(
        f"[AI DEBUG] Вход в основной цикл игры, "
        f"running={running}, game_started={game_started}"
    )

    freeze_monitor = FreezeMonitor(
        logger,
        freeze_threshold_ms=100.0,
        critical_threshold_ms=500.0,
    )
    logger.info("[FREEZE_MONITOR] Мониторинг зависаний инициализирован")

    # P0.5.1 FIX: Асинхронное логирование через QueueHandler + QueueListener
    # Разблокирует игровой цикл — логи записываются в отдельном потоке, не
    # блокируя pygame loop
    async_logger = get_async_logging_setup()

    # Настраиваем асинхронное логирование для game logger (он НЕ имеет
    # файлового handler)
    import os

    project_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..")
    )
    base_logs_dir = os.path.join(project_root, "logs", "game")
    import re
    from datetime import datetime

    base_date_folder = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    max_number = 0
    try:
        for item in os.listdir(base_logs_dir):
            item_path = os.path.join(base_logs_dir, item)
            if os.path.isdir(item_path):
                pattern = re.compile(
                    r"^" + re.escape(base_date_folder) + r"_(\d{4})$"
                )
                match = pattern.match(item)
                if match:
                    number = int(match.group(1))
                    max_number = max(max_number, number)
    except Exception:
        pass

    date_folder = f"{base_date_folder}_{max_number + 1:04d}"
    logs_dir = os.path.join(base_logs_dir, date_folder)

    try:
        os.makedirs(logs_dir, exist_ok=True)
    except (OSError, PermissionError):
        logs_dir = base_logs_dir

    base_log_file = os.path.join(logs_dir, "game.log")
    file_handler = RotatingLinesFileHandler(
        base_log_file, max_lines=5000, encoding="utf-8"
    )
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(formatter)

    # Создаем очередь ПЕРЕД созданием QueueListener (критично для избежания
    # race condition)
    async_logger.log_queue = queue.Queue(-1)

    # Настраиваем асинхронное логирование с QueueHandler + QueueListener
    queue_listener: logging.handlers.QueueListener = (
        logging.handlers.QueueListener(
            async_logger.log_queue,
            file_handler,
            respect_handler_level=True,
        )
    )

    async_logger.setup_async_logging(
        file_handler=file_handler,
        log_level=logging.INFO,
        logger=logger,
        queue_listener=queue_listener,
    )

    return (
        screen,
        clock,
        font,
        big_font,
        settings_manager,
        score,
        lives_left,
        game_over,
        game_started,
        running,
        sound_enabled,
        training_mode,
        training_rounds,
        ai_player,
        paddle,
        ball,
        bricks,
        game_start_time,
        frame_counter,
        freeze_monitor,
    )


def main() -> None:
    (
        screen,
        clock,
        font,
        big_font,
        settings_manager,
        score,
        lives_left,
        game_over,
        game_started,
        running,
        sound_enabled,
        training_mode,
        training_rounds,
        ai_player,
        paddle,
        ball,
        bricks,
        game_start_time,
        frame_counter,
        freeze_monitor,
    ) = _initialize_game_environment(logger)

    run_game_loop(
        screen,
        clock,
        font,
        big_font,
        settings_manager,
        score,
        lives_left,
        game_over,
        game_started,
        running,
        sound_enabled,
        training_mode,
        training_rounds,
        ai_player,
        paddle,
        ball,
        bricks,
        game_start_time,
        frame_counter,
        freeze_monitor,
        logger,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("[GAME] Игра прервана пользователем (KeyboardInterrupt)")
        pygame.quit()
        sys.exit(0)
