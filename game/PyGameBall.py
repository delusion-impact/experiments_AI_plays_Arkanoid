# Игра Арканоид
# Версия импортируется из централизованного файла version.py


import os
import sys

# Исправление для запуска файла напрямую: добавляем корневую директорию проекта в sys.path
# Это должно быть ПЕРЕД всеми относительными импортами
if __name__ == "__main__":
    # Получаем путь к директории, содержащей этот файл
    current_file = os.path.abspath(__file__)
    current_dir = os.path.dirname(current_file)
    # Поднимаемся на один уровень вверх: game -> project_root
    project_root = os.path.dirname(current_dir)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

# Импортируем утилиты из модуля (с поддержкой как относительных, так и абсолютных импортов)
try:
    from .game_utils import suppress_pkg_resources_warnings
except ImportError:
    from game.game_utils import suppress_pkg_resources_warnings


# Примечание: функции из game_main_helpers больше не используются,
# так как они заменены на модули game_loop_*

# Импортируем функции инициализации игры
try:
    from .game_loop_initialization import (
        initialize_pygame,
        initialize_managers,
        load_background_music,
        initialize_game_objects,
        initialize_game_variables,
        create_ai_player_system,
        start_background_music,
        save_training_data_on_exit,
        finalize_game_setup,
    )
except ImportError:
    from game.game_loop_initialization import (
        initialize_pygame,
        initialize_managers,
        load_background_music,
        initialize_game_objects,
        initialize_game_variables,
        create_ai_player_system,
        start_background_music,
        save_training_data_on_exit,
        finalize_game_setup,
    )

# Импортируем функции обработки событий
try:
    from .game_loop_events import process_keyboard_events
except ImportError:
    from game.game_loop_events import process_keyboard_events

# Импортируем функции физики и столкновений
try:
    from .game_loop_physics import (
        position_ball_on_paddle,
        process_ball_physics_and_collisions,
        apply_restart_result,
    )
except ImportError:
    from game.game_loop_physics import (
        position_ball_on_paddle,
        process_ball_physics_and_collisions,
        apply_restart_result,
    )

# Импортируем генератор уровней
try:
    from .level_generator import generate_new_level
except ImportError:
    from game.level_generator import generate_new_level

# Импортируем функции отрисовки
try:
    from .game_loop_rendering import (
        render_game_frame,
    )
except ImportError:
    from game.game_loop_rendering import (
        render_game_frame,
    )

# Импортируем функции логики AI
try:
    from .game_loop_ai import (
        update_ai_logic,
        initialize_ai_before_game_loop,
        process_paddle_control,
    )
except ImportError:
    from game.game_loop_ai import (
        update_ai_logic,
        initialize_ai_before_game_loop,
        process_paddle_control,
    )

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"  # Скрыть сообщение поддержки pygame

import time
import threading
from typing import Dict, Any


class FreezeMonitor:
    """Мониторинг зависаний game loop"""

    def __init__(
        self,
        logger: Any,
        freeze_threshold_ms: float = 100.0,
        critical_threshold_ms: float = 500.0,
    ) -> None:
        self.logger = logger
        self.freeze_threshold_ms = freeze_threshold_ms  # Порог предупреждения (ms)
        self.critical_threshold_ms = critical_threshold_ms  # Критический порог (ms)
        self._last_frame_time = time.perf_counter()
        self._frame_times: list = []
        self._max_frame_times = 60  # Храним последние 60 замеров
        self._freeze_count = 0
        self._critical_freeze_count = 0
        self._lock = threading.Lock()

    def check_frame_time(self, frame_num: int) -> Dict[str, Any]:
        """Проверяет время кадра и возвращает статус"""
        current_time = time.perf_counter()
        elapsed_ms = (current_time - self._last_frame_time) * 1000.0

        result = {"elapsed_ms": elapsed_ms, "is_freeze": False, "is_critical": False}

        with self._lock:
            # Добавляем в историю
            self._frame_times.append(elapsed_ms)
            if len(self._frame_times) > self._max_frame_times:
                self._frame_times.pop(0)

            # Проверяем на зависание
            if elapsed_ms >= self.critical_threshold_ms:
                self._critical_freeze_count += 1
                result["is_critical"] = True
                result["is_freeze"] = True
                self.logger.warning(
                    f"[FREEZE] КРИТИЧЕСКОЕ ЗАВИСАНИЕ! Кадр {frame_num}, "
                    f"время: {elapsed_ms:.1f}ms (порог: {self.critical_threshold_ms}ms)"
                )
            elif elapsed_ms >= self.freeze_threshold_ms:
                self._freeze_count += 1
                result["is_freeze"] = True
                self.logger.warning(
                    f"[FREEZE] Зависание! Кадр {frame_num}, "
                    f"время: {elapsed_ms:.1f}ms (порог: {self.freeze_threshold_ms}ms)"
                )

            self._last_frame_time = current_time

        return result

    def get_stats(self) -> Dict[str, Any]:
        """Возвращает статистику"""
        with self._lock:
            avg_time = (
                sum(self._frame_times) / len(self._frame_times)
                if self._frame_times
                else 0
            )
            max_time = max(self._frame_times) if self._frame_times else 0
            return {
                "avg_frame_time_ms": avg_time,
                "max_frame_time_ms": max_time,
                "freeze_count": self._freeze_count,
                "critical_freeze_count": self._critical_freeze_count,
                "total_frames": len(self._frame_times),
            }


import threading
from typing import Dict, Any

# КРИТИЧНО: Настраиваем логирование ПЕРЕД импортом всех модулей
# Это гарантирует, что ВСЕ модули используют централизованную конфигурацию
try:
    import logging
    from ai.logging_config import setup_root_logger, get_logger

    setup_root_logger()
    # Создаем logger для PyGameBall
    logger = get_logger(__name__)
    # ✅ ИЗМЕНЕНО: НЕ отключаем propagate и НЕ удаляем StreamHandler
    # Консольный вывод теперь нужен для онлайн-логирования
    # logger.propagate = False
    # handlers_to_remove = []
    # for handler in logger.handlers:
    #     if isinstance(handler, logging.StreamHandler) and not isinstance(
    #         handler, logging.FileHandler
    #     ):
    #         handlers_to_remove.append(handler)
    # for handler in handlers_to_remove:
    #     logger.removeHandler(handler)
    #     handler.close()
except (ImportError, ModuleNotFoundError):
    # Если модуль недоступен, настраиваем базовое логирование
    import logging

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger(__name__)

# Импортируем pygame с ограниченным подавлением предупреждений
with suppress_pkg_resources_warnings():
    import pygame  # type: ignore[reportMissingImports]

# Note: SettingsManager, Ball, Paddle, and AIPlayer are not directly imported
# as they are created by factory functions (initialize_managers, initialize_game_objects, etc.)


# Импортируем конфигурацию из централизованного файла
try:
    from .game_config import (
        MAX_LIVES,
        SCREEN_HEIGHT,  # pyright: ignore[reportUnusedImport]
        SCREEN_WIDTH,  # pyright: ignore[reportUnusedImport]
    )
except ImportError:
    from game.game_config import (
        MAX_LIVES,
        SCREEN_HEIGHT,  # pyright: ignore[reportUnusedImport]
        SCREEN_WIDTH,  # pyright: ignore[reportUnusedImport]
    )


# Note: Rendering functions (draw_bricks, draw_hud, etc.) are not directly imported
# as they are called through render_game_frame from game_loop_rendering


def main() -> None:
    # Настройка кодировки консоли для Windows (исправление отображения русских символов)
    # В exe файле не выполняем os.system, чтобы не открывать консоль
    if getattr(sys, "frozen", False):
        # В exe файле перенаправляем stdout и stderr в никуда, чтобы не открывать консоль
        import io

        try:
            sys.stdout = io.StringIO()
            sys.stderr = io.StringIO()
        except (AttributeError, ValueError):
            # Если не удалось, пробуем другой способ
            try:
                import os

                devnull = os.devnull
                sys.stdout = open(devnull, "w")
                sys.stderr = open(devnull, "w")
            except:
                pass
    elif sys.platform == "win32":
        try:
            # Пытаемся установить UTF-8 для консоли
            import io

            sys.stdout = io.TextIOWrapper(
                sys.stdout.buffer, encoding="utf-8", errors="replace",
                line_buffering=True, write_through=True
            )
            sys.stderr = io.TextIOWrapper(
                sys.stderr.buffer, encoding="utf-8", errors="replace",
                line_buffering=True, write_through=True
            )
        except (AttributeError, ValueError):
            # Если не удалось, пробуем через os (только в режиме разработки)
            try:
                import os

                os.system("chcp 65001 >nul 2>&1")  # Устанавливаем UTF-8 в консоли
            except:
                pass

    # Инициализация pygame и создание основных объектов
    screen, clock, font, big_font = initialize_pygame()

    # Инициализация менеджеров
    settings_manager = initialize_managers()

    # Загрузка фоновой музыки
    load_background_music()

    # Инициализация переменных состояния игры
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

    # Создание объектов игры
    paddle, ball, bricks, score = initialize_game_objects(settings_manager)
    game_over = False
    game_started = False

    # Создаем AI-систему для режима обучения
    if training_mode:
        ai_player = create_ai_player_system(logger)

    # Устанавливаем жизни для режима обучения
    lives_left = MAX_LIVES  # Всегда 3 жизни в режиме обучения

    # Запускаем музыку (если звук включен)
    start_background_music(sound_enabled, settings_manager)

    # Отсчет времени игры
    game_start_time = time.time()

    # Завершаем настройку игры перед входом в основной цикл используя модуль game_loop_initialization
    game_started = True  # Игра начинается сразу
    finalize_game_setup(
        ball,
        paddle,
        training_mode,
        ai_player,
        settings_manager,
        logger,
        game_start_time,
    )

    # Счетчик кадров для обновления скорости в режиме обучения
    frame_counter = 0

    # Инициализируем AI перед входом в основной цикл используя модуль game_loop_ai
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

    # КРИТИЧНО: Логируем вход в основной цикл (только в файл, не в консоль)
    logger.debug(
        f"[AI DEBUG] Вход в основной цикл игры, running={running}, game_started={game_started}"
    )

    # Инициализируем мониторинг зависаний
    freeze_monitor = FreezeMonitor(
        logger, freeze_threshold_ms=100.0, critical_threshold_ms=500.0
    )
    logger.info("[FREEZE_MONITOR] Мониторинг зависаний инициализирован")

    # Очистка экрана выполняется в основном цикле для корректной отрисовки

    while running:
        frame_counter += 1

        # Проверка времени кадра для мониторинга зависаний
        freeze_monitor.check_frame_time(frame_counter)

        # Отладочное сообщение только в первых 3 кадрах
        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] Кадр {frame_counter}, running={running}, game_started={game_started}"
            )

        # КРИТИЧНО: Обработка событий должна быть первой и всегда выполняться
        events = pygame.event.get()
        running, exit_game, toggle_music = process_keyboard_events(events)

        # Обработка переключения музыки (временное, не меняет настройки в файле)
        if toggle_music:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
            else:
                pygame.mixer.music.play(-1)

        # Обработка выхода из игры
        if exit_game:
            pygame.quit()
            return

        # Отладочное сообщение только в первых 3 кадрах
        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] После обработки событий, game_started={game_started}, game_over={game_over}, training_mode={training_mode}"
            )

        # Позиционируем мяч на платформе используя модуль game_loop_physics
        position_ball_on_paddle(ball, paddle, game_started)

        if not game_over:
            # Отладочное сообщение только в первых 3 кадрах
            if frame_counter <= 3:
                logger.debug(
                    f"[AI DEBUG] В блоке if not game_over, обновляем состояние игры"
                )

            # Обновляем логику AI используя модуль game_loop_ai
            if training_mode:
                assert (
                    ai_player is not None
                ), "ai_player должен быть создан в режиме обучения"
                update_ai_logic(
                    ai_player,
                    ball,
                    paddle,
                    bricks,
                    score,
                    lives_left,
                    game_start_time,
                    frame_counter,
                    training_mode,
                    settings_manager,
                    logger,
                )

            # Обрабатываем управление платформой используя модуль game_loop_ai
            process_paddle_control(
                paddle,
                training_mode,
                ai_player,
                ball,
                frame_counter,
                logger,
            )

            # Обрабатываем физику мяча и столкновения используя модуль game_loop_physics
            if game_started:
                (
                    should_exit,
                    new_paddle,
                    new_ball,
                    new_bricks,
                    new_score,
                    new_lives_left,
                    new_game_over,
                    new_game_started,
                    new_game_start_time,
                    new_ai_player,
                    new_training_rounds,
                ) = process_ball_physics_and_collisions(
                    ball,
                    paddle,
                    bricks,
                    score,
                    lives_left,
                    game_over,
                    game_started,
                    game_start_time,
                    frame_counter,
                    training_mode,
                    ai_player,
                    logger,
                    settings_manager,
                    training_rounds,
                )
                if should_exit:
                    pygame.quit()
                    return
                if new_paddle is not None:
                    # Проверяем, является ли это победой (все кирпичи уничтожены)
                    # Если это победа и включена генерация уровней - создаем новые кирпичи
                    if new_bricks is not None and len(new_bricks) == 0:
                        # Это победа, пробуем сгенерировать новый уровень
                        try:
                            from .game_config import ENABLE_LEVEL_GENERATION
                        except ImportError:
                            try:
                                from game.game_config import ENABLE_LEVEL_GENERATION
                            except ImportError:
                                ENABLE_LEVEL_GENERATION = False

                        if ENABLE_LEVEL_GENERATION and generate_new_level is not None:
                            print(
                                f"[DEBUG] Генерация уровня: ENABLE={ENABLE_LEVEL_GENERATION}, func={generate_new_level}"
                            )
                            new_bricks = generate_new_level()
                            print(
                                f"[DEBUG] Сгенерировано кирпичей: {len(new_bricks) if new_bricks else 0}"
                            )

                    (
                        paddle,
                        ball,
                        bricks,
                        score,
                        lives_left,
                        game_over,
                        game_started,
                        game_start_time,
                        ai_player,
                    ) = apply_restart_result(
                        new_paddle,
                        new_ball,
                        new_bricks,
                        new_score,
                        new_lives_left,
                        new_game_over,
                        new_game_started,
                        new_game_start_time,
                        new_ai_player,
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
                    if new_training_rounds is not None:
                        training_rounds = new_training_rounds
                    continue  # Пропускаем остальную обработку кадра
                if new_score is not None:
                    score = new_score
                if new_lives_left is not None:
                    lives_left = new_lives_left
                if new_game_over is not None:
                    game_over = new_game_over
                if new_game_started is not None:
                    game_started = new_game_started

        # Отрисовка игры используя модуль game_loop_rendering
        render_game_frame(
            screen,
            ball,
            paddle,
            bricks,
            score,
            lives_left,
            font,
            big_font,
            clock,
            frame_counter,
            game_started,
            training_mode,
            training_rounds,
            ai_player,
            logger,
        )

        # Проверка зависаний (каждые 60 кадров)
        if frame_counter % 60 == 0:
            freeze_status = freeze_monitor.check_frame_time(frame_counter)
            if freeze_status["is_freeze"]:
                stats = freeze_monitor.get_stats()
                logger.info(
                    f"[FREEZE_STATS] Avg: {stats['avg_frame_time_ms']:.1f}ms, "
                    f"Max: {stats['max_frame_time_ms']:.1f}ms, "
                    f"Freezes: {stats['freeze_count']}, "
                    f"Critical: {stats['critical_freeze_count']}"
                )

        # В режиме обучения игра продолжается до завершения

    # Сохраняем данные обучения перед выходом используя модуль game_loop_initialization
    save_training_data_on_exit(
        training_mode,
        ai_player,
        training_rounds,
        logger,
    )

    # Выводим общую статистику по времени реакции перед выходом
    if training_mode and ai_player is not None:
        if hasattr(ai_player, "reaction_time_tracker"):
            ai_player.reaction_time_tracker.print_total_summary()

    # Выводим статистику мониторинга зависаний
    freeze_stats = freeze_monitor.get_stats()
    logger.info(
        f"[FREEZE_MONITOR] Финальная статистика: "
        f"Avg={freeze_stats['avg_frame_time_ms']:.1f}ms, "
        f"Max={freeze_stats['max_frame_time_ms']:.1f}ms, "
        f"Freezes={freeze_stats['freeze_count']}, "
        f"Critical={freeze_stats['critical_freeze_count']}"
    )

    # Закрываем игру
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
