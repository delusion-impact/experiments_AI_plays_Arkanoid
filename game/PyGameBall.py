# -*- coding: utf-8 -*-
# Игра Арканоид
# Версия импортируется из централизованного файла version.py


import os
import sys

# КРИТИЧНО: Отключаем генерацию .pyc файлов, чтобы избежать проблем с правами доступа и устаревшими байт-кодами при разработке и в exe сборке
sys.dont_write_bytecode = True


# Настройка кодировки консоли ДО любого вывода
def _setup_console_encoding() -> None:
    """Настройка кодировки консоли для Windows и перенаправление вывода в exe сборке"""
    if getattr(sys, "frozen", False):
        import io

        try:
            sys.stdout = io.StringIO()
            sys.stderr = io.StringIO()
        except (AttributeError, ValueError):
            try:
                import os

                devnull = os.devnull
                sys.stdout = open(devnull, "w")
                sys.stderr = open(devnull, "w")
            except:
                pass
    elif sys.platform == "win32":
        try:
            import io

            # Check if stdout has buffer attribute (skip when running unbuffered)
            if not hasattr(sys.stdout, 'buffer') or not hasattr(sys.stderr, 'buffer'):
                # Running in unbuffered mode, cannot wrap with TextIOWrapper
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
            except:
                pass

_setup_console_encoding()

# Скрыть сообщение поддержки pygame ДО импорта pygame
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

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

from game.game_utils import suppress_pkg_resources_warnings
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
    render_loading_message,
)
from game.game_loop_events import process_keyboard_events
from game.game_loop_physics import (
    position_ball_on_paddle,
    process_ball_physics_and_collisions,
    apply_restart_result,
)
from game.level_generator import generate_new_level
from game.game_loop_rendering import (
    render_game_frame,
)
from game.game_loop_ai import (
    update_ai_logic,
    initialize_ai_before_game_loop,
    process_paddle_control,
)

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
        self._last_frame_time: Optional[float] = None  # Инициализируем None - первый кадр не проверяем
        self._frame_times: list = []
        self._max_frame_times = 60  # Храним последние 60 замеров
        self._freeze_count = 0
        self._critical_freeze_count = 0
        self._lock = threading.Lock()

    def check_frame_time(self, frame_num: int) -> Dict[str, Any]:
        """Проверяет время кадра и возвращает статус"""
        current_time = time.perf_counter()
        
        # ✅ ИСПРАВЛЕНИЕ: Пропускаем первый кадр — время включает всю инициализацию
        # (pygame, AI, логи), что гарантированно превышает порог, создавая ложный freeze
        if self._last_frame_time is None:
            self._last_frame_time = current_time
            return {"elapsed_ms": 0.0, "is_freeze": False, "is_critical": False}
        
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
        format="%(asctime)s - %(name)s - %(level�vel)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger(__name__)

# Импортируем pygame с ограниченным подавлением предупреждений
with suppress_pkg_resources_warnings():
    import pygame  # type: ignore[reportMissingImports]

# Note: SettingsManager, Ball, Paddle, and AIPlayer are not directly imported
# as they are created by factory functions (initialize_managers, initialize_game_objects, etc.)


from game.game_config import MAX_LIVES


# Note: Rendering functions (draw_bricks, draw_hud, etc.) are not directly imported
# as they are called through render_game_frame from game_loop_rendering


def _handle_level_generation(new_bricks):
    """Обработка генерации нового уровня при победе"""
    if new_bricks is not None and len(new_bricks) == 0:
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
    return new_bricks


def _log_freeze_stats(frame_counter, freeze_monitor, logger):
    """Логирование статистики зависаний каждые 60 кадров"""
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


def _finalize_game_exit(
    training_mode, ai_player, training_rounds, logger, freeze_monitor
):
    """Финальная обработка при выходе из игры"""
    save_training_data_on_exit(
        training_mode,
        ai_player,
        training_rounds,
        logger,
    )

    if training_mode and ai_player is not None:
        if hasattr(ai_player, "reaction_time_tracker"):
            ai_player.reaction_time_tracker.print_total_summary()

    freeze_stats = freeze_monitor.get_stats()
    logger.info(
        f"[FREEZE_MONITOR] Финальная статистика: "
        f"Avg={freeze_stats['avg_frame_time_ms']:.1f}ms, "
        f"Max={freeze_stats['max_frame_time_ms']:.1f}ms, "
        f"Freezes={freeze_stats['freeze_count']}, "
        f"Critical={freeze_stats['critical_freeze_count']}"
    )

    pygame.quit()
    sys.exit(0)


def main() -> None:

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

    render_loading_message(screen, "Инициализация объектов игры...", font)

    # Создание объектов игры
    paddle, ball, bricks, score = initialize_game_objects(settings_manager)
    game_over = False
    game_started = False

    # Создаем AI-систему для режима обучения
    if training_mode:
        render_loading_message(screen, "Создание AI-системы...", font)
        ai_player = create_ai_player_system(logger)
        render_loading_message(screen, "AI-система готова.", font)

    # Устанавливаем жизни для режима обучения
    lives_left = MAX_LIVES  # Всегда 3 жизни в режиме обучения

    # Запускаем музыку (если звук включен)
    start_background_music(sound_enabled, settings_manager)

    # Отсчет времени игры
    game_start_time = time.time()

    # Завершаем настройку игры перед входом в основной цикл используя модуль game_loop_initialization
    game_started = True  # Игра начинается сразу
    render_loading_message(screen, "Настройка AI-игрока (загрузка библиотек)...", font)
    # Принудительная загрузка LearningSystem на старте (в главном потоке),
    # чтобы избежать 5-секундного фриза посередине игры при первом learn_from_result.
    # В EXE импорт sklearn/numpy требует распаковки нативных DLL и длится 3-5 секунд.
    if training_mode and ai_player is not None:
        try:
            from ai.lazy_learning_system import get_lazy_learning_system
            get_lazy_learning_system()
        except Exception:
            pass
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
        running, exit_game, toggle_music, user_flag_undesirable = process_keyboard_events(events)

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

        # Пользователь нажал Space — флаг нежелательного поведения
        if user_flag_undesirable:
            msg = (
                f"[USER FLAG] НЕЖЕЛАТЕЛЬНОЕ ПОВЕДЕНИЕ (Space) кадр={frame_counter} | "
                f"Ракетка: x={paddle.rect.x} y={paddle.rect.y} cx={paddle.rect.centerx} | "
                f"Мяч: cx={ball.rect.centerx} cy={ball.rect.centery} "
                f"vx={ball.vel_x} vy={ball.vel_y} speed={ball.get_speed()} | "
                f"Отскок: type={ball.last_bounce_type} "
                f"pos=({ball.last_bounce_x},{ball.last_bounce_y}) f={ball.last_bounce_frame} | "
                f"score={score} lives={lives_left} bricks={len(bricks)}"
            )
            print(msg)
            if ai_player is not None:
                if hasattr(ai_player, "_logger") and ai_player._logger:
                    ai_player._logger.warning(msg)
                if hasattr(ai_player, "performance_logger"):
                    ai_player.performance_logger.log_ball_paddle_positions(
                        ball.rect.centerx,
                        ball.rect.centery,
                        ball.vel_x,
                        ball.vel_y,
                        paddle.rect.x,
                        paddle.rect.y,
                        paddle.rect.width,
                        paddle.rect.height,
                        "USER_FLAG_UNDESIRABLE_BEHAVIOR",
                    )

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

            # Обрабатываем физику мяча и столкновения используя модуль game_loop_physics
            if game_started:
                # DEBUG: Логируем training_rounds перед вызовом process_ball_physics_and_collisions
                logger.debug(
                    f"[MAIN LOOP] Перед process_ball_physics_and_collisions: "
                    f"training_rounds={training_rounds} (type={type(training_rounds)})"
                )
                physics_result = process_ball_physics_and_collisions(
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
                should_exit = physics_result[0]

                if should_exit:
                    pygame.quit()
                    return

                new_paddle = physics_result[1]
                if new_paddle is not None:
                    processed_bricks = _handle_level_generation(physics_result[3])

                    restart_params = list(physics_result[1:10])
                    restart_params[2] = processed_bricks
                    restart_params = tuple(restart_params) + (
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
                    ) = apply_restart_result(*restart_params)

                    new_training_rounds = physics_result[10]
                    if new_training_rounds is not None:
                        training_rounds = new_training_rounds
                    continue

                # Обновляем логику AI ПОСЛЕ физики (исправление T-1 задержки)
                if training_mode:
                    assert ai_player is not None, "ai_player должен быть создан в режиме обучения"
                    if ai_player is None:
                        logger.error("[CRITICAL ERROR] ai_player is None in training mode! Recreating...")
                        ai_player = create_ai_player_system(logger)
                    assert ai_player is not None, "ai_player guaranteed non-None after checks and recreation"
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

                # Обновляем отдельные переменные состояния
                score = physics_result[4] if physics_result[4] is not None else score
                lives_left = (
                    physics_result[5] if physics_result[5] is not None else lives_left
                )
                game_over = (
                    physics_result[6] if physics_result[6] is not None else game_over
                )
                game_started = (
                    physics_result[7] if physics_result[7] is not None else game_started
                )

            # Обрабатываем управление платформой (всегда, независимо от game_started)
            process_paddle_control(
                paddle,
                training_mode,
                ai_player,
                ball,
                frame_counter,
                logger,
            )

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

        # Проверка зависаний и логирование статистики
        _log_freeze_stats(frame_counter, freeze_monitor, logger)

        # В режиме обучения игра продолжается до завершения

    _finalize_game_exit(
        training_mode, ai_player, training_rounds, logger, freeze_monitor
    )


if __name__ == "__main__":
    main()
