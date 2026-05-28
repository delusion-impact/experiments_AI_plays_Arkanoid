"""
Модуль инициализации игры для PyGameBall.py.

Содержит функции для инициализации pygame, создания объектов игры и настройки начального состояния.
"""

import os
import sys
import time
import random
import math
import pygame  # pyright: ignore[reportMissingImports]
from typing import Tuple, Optional, Any

try:
    from .game_config import (
        SCREEN_WIDTH,
        SCREEN_HEIGHT,
        MAX_LIVES,
        BALL_SPEED_MAX,
        BALL_SPEED_DEFAULT,
        RANDOM_BALL_START_DIRECTION,
        BRICK_ROWS,
        BRICK_COLS,
    )
    from .game_models import Paddle, Ball
    from .game_utils import build_bricks, create_ai_player, resource_path
    from .settings import SettingsManager
    from ai.ai_player import AIPlayer
except ImportError:
    from game.game_config import (
        SCREEN_WIDTH,
        SCREEN_HEIGHT,
        MAX_LIVES,
        BALL_SPEED_MAX,
        BALL_SPEED_DEFAULT,
        RANDOM_BALL_START_DIRECTION,
        BRICK_ROWS,
        BRICK_COLS,
    )
    from game.game_models import Paddle, Ball
    from game.game_utils import build_bricks, create_ai_player, resource_path
    from game.settings import SettingsManager
    from ai.ai_player import AIPlayer


def initialize_pygame() -> (
    Tuple[pygame.Surface, pygame.time.Clock, pygame.font.Font, pygame.font.Font]
):
    """
    Инициализирует pygame и создает основные объекты.

    Returns:
        Tuple: (screen, clock, font, big_font)
    """
    startup_start_time = time.time()

    pygame.init()
    pygame.mixer.init()  # Инициализация аудио микшера
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Арканоид")

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 20)
    big_font = pygame.font.SysFont("arial", 42, bold=True)

    # Сразу показываем фон, чтобы не было чёрной паузы во время загрузки
    screen.fill((10, 10, 30))
    pygame.display.flip()

    if not getattr(sys, "frozen", False):
        pygame_init_time = time.time() - startup_start_time
        # print(f"[STARTUP] pygame инициализирован за {pygame_init_time:.3f} сек")

    return screen, clock, font, big_font


def render_loading_message(
    screen: pygame.Surface,
    text: str,
    font: pygame.font.Font,
) -> None:
    """Рисует сообщение о загрузке на экране и вызывает flip."""
    try:
        lines = [
            "Игра Арканоид — загрузка...",
            "",
            text,
        ]
        y_start = SCREEN_HEIGHT // 2 - 30
        screen.fill((10, 10, 30))
        for i, line in enumerate(lines):
            rendered = font.render(line, True, (180, 180, 200))
            rect = rendered.get_rect(center=(SCREEN_WIDTH // 2, y_start + i * 24))
            screen.blit(rendered, rect)
        pygame.display.flip()
    except Exception:
        # Если что-то пошло не так с отрисовкой — не блокируем загрузку
        pass


def initialize_managers() -> SettingsManager:
    """
    Инициализирует менеджеры игры.

    Returns:
        SettingsManager: settings_manager
    """
    settings_manager = SettingsManager()
    return settings_manager


def load_background_music() -> None:
    """
    Загружает фоновую музыку для игры.
    """
    try:
        music_path = resource_path("FVCK_AI.mp3")
        # Нормализуем путь для корректной работы на Windows
        music_path = os.path.normpath(music_path)

        if os.path.exists(music_path):
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(0.3)
        else:
            # Файл не найден - выводим отладочную информацию только в режиме разработки
            if not getattr(sys, "frozen", False):
                print(f"[DEBUG] Файл музыки не найден по пути: {music_path}")
                # Пробуем альтернативный путь относительно текущей директории
                alt_path = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    ".resources",
                    "FVCK_AI.mp3",
                )
                alt_path = os.path.normpath(alt_path)
                if os.path.exists(alt_path):
                    print(f"[DEBUG] Найден альтернативный путь: {alt_path}")
                    pygame.mixer.music.load(alt_path)
                    pygame.mixer.music.set_volume(0.3)
    except (pygame.error, FileNotFoundError, OSError) as e:
        # Музыка не загружена - выводим информацию только в режиме разработки
        if not getattr(sys, "frozen", False):
            print(f"[DEBUG] Не удалось загрузить фоновую музыку: {e}")


def initialize_game_objects(
    settings_manager: SettingsManager,
) -> Tuple[Paddle, Ball, list, int]:
    """
    Создает начальные объекты игры.

    Args:
        settings_manager: Менеджер настроек игры.

    Returns:
        Tuple: (paddle, ball, bricks, score)
    """
    # ПОЛНЫЙ СБРОС СОСТОЯНИЯ ИГРЫ
    paddle = Paddle()
    ball = Ball()
    ball_speed = settings_manager.get_ball_speed()
    ball.set_speed(ball_speed)
    ball.reset(paddle.rect)
    ball.vel_y = 0
    bricks = build_bricks()
    score = 0

    return paddle, ball, bricks, score


def initialize_game_variables() -> dict:
    """
    Инициализирует переменные состояния игры.

    Returns:
        dict: Словарь с начальными значениями переменных игры.
    """
    return {
        "score": 0,
        "lives_left": MAX_LIVES,
        "game_over": False,
        "game_started": False,
        "running": True,
        "sound_enabled": True,
        "training_mode": True,  # Всегда режим обучения (режим 8)
        "training_rounds": 0,  # Счетчик раундов в режиме обучения
        "ai_player": None,  # Инициализация AI-игрока
    }


def create_ai_player_system(logger: Any) -> Optional[AIPlayer]:
    """
    Создает AI-систему для режима обучения.

    Args:
        logger: Логгер для записи сообщений.

    Returns:
        Optional[AIPlayer]: Созданный AI-игрок или None в случае ошибки.
    """
    # Логируем создание AIPlayer (только в файл, не в консоль)
    logger.debug(f"[AI DEBUG] Создание AIPlayer... training_mode=True")
    try:
        # КРИТИЧНО: Создаем AIPlayer БЕЗ блокирующего сообщения на экране
        # Сообщение может остаться на экране, если создание занимает время
        ai_player = create_ai_player(SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True)
        # Логируем создание AIPlayer (только в файл, не в консоль)
        logger.debug(f"[AI DEBUG] Новый AIPlayer создан. Обучение будет продолжено...")
        return ai_player
    except Exception as e:
        # Логируем ошибку (только в файл, не в консоль)
        logger.error(f"[ERROR] Ошибка при создании AIPlayer: {e}")
        import traceback

        traceback.print_exc()
        # Создаем базовый AI без логирования в случае ошибки
        try:
            ai_player = create_ai_player(SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True)
            return ai_player
        except:
            # Если и это не работает, создаем минимальный AI
            if not getattr(sys, "frozen", False):
                print(f"[ERROR] Критическая ошибка: не удалось создать AIPlayer")
            raise


def setup_ai_player_for_training(
    ai_player: Optional[AIPlayer],
    ball: Ball,
    settings_manager: SettingsManager,
    logger: Any,
) -> None:
    """
    Настраивает AI-игрока для режима обучения.

    Args:
        ai_player: AI-игрок для настройки.
        ball: Объект мяча для настройки скорости.
        settings_manager: Менеджер настроек игры.
        logger: Логгер для записи сообщений.
    """
    if ai_player is None:
        raise RuntimeError("ai_player должен быть создан в режиме обучения")

    # КРИТИЧНО: Сначала передаём settings_manager, ПОТОМ активируем!
    # PaddleMovementStrategy создаётся в activate() и наследует AIPlayerLoopPreventionMixin.
    # Если передать settings_manager после activate(), стратегия не получит его.
    if hasattr(ai_player, 'set_settings_manager'):
        ai_player.set_settings_manager(settings_manager)

    # Активируем AI систему для режима обучения
    ai_player.activate()  # ВАЖНО: активируем AI систему

    # ⛔ ИСПРАВЛЕНО: Никогда не передаём settings_manager в set_speed!
    # Файл настроек — ТОЛЬКО для чтения. Любая запись в него из кода игры — ошибка.
    ball_speed = settings_manager.get_ball_speed()
    ball.set_speed(ball_speed)

    if hasattr(ai_player, "performance_metrics"):
        ai_player.performance_metrics["current_ball_speed"] = ball_speed

    if not getattr(sys, "frozen", False):
        print(
            f"Режим обучения: Игра запущена. AI активен: {ai_player.is_active}, "
            f"Скорость мяча: {ball_speed}, Множитель платформы: {ai_player.get_optimal_paddle_speed_multiplier():.2f}"
        )

    # Предзагрузка LearningSystem в отдельном потоке с таймаутом 3 секунды.
    # Если импорт sklearn/numpy/scipy зависает (известная проблема на Python 3.14),
    # игра запускается без предзагрузки — библиотеки загрузятся лениво при первом
    # learn_from_result (с возможной паузой в 1-3 кадра, но без краша на старте).
    import threading
    _preload_done = [False]

    def _preload_task():
        try:
            from ai.lazy_learning_system import get_lazy_learning_system
            get_lazy_learning_system()
            _preload_done[0] = True
        except Exception:
            pass

    _t = threading.Thread(target=_preload_task, daemon=True)
    _t.start()
    if not getattr(sys, "frozen", False):
        print("[STARTUP] Предзагрузка LearningSystem... (press Ctrl+C to skip)")
    try:
        _t.join(timeout=3.0)
    except KeyboardInterrupt:
        pass
    if not _preload_done[0] and not getattr(sys, "frozen", False):
        print("[STARTUP] Предзагрузка LearningSystem пропущена (будет загружена лениво)")


def start_background_music(sound_enabled: bool, settings_manager: Any = None) -> None:
    """
    Запускает фоновую музыку, если звук включен.

    Args:
        sound_enabled: Флаг включения звука.
        settings_manager: Менеджер настроек для получения music_on_start.
    """
    # Проверяем настройку music_on_start из settings.json
    music_on_start = True
    if settings_manager is not None:
        try:
            music_on_start = settings_manager.get_music_on_start()
        except Exception:
            music_on_start = True  # По умолчанию включаем музыку

    if sound_enabled and music_on_start:
        try:
            pygame.mixer.music.play(-1)  # Цикличное воспроизведение фоновой музыки
        except pygame.error:
            # Не выводим в exe файле
            if not getattr(sys, "frozen", False):
                print("Не удалось запустить фоновую музыку")


def save_training_data_on_exit(
    training_mode: bool,
    ai_player: Optional[Any],
    training_rounds: int,
    logger: Any,
) -> None:
    """
    Сохраняет данные обучения перед выходом из игры.

    Args:
        training_mode: Режим обучения
        ai_player: Объект AI игрока
        training_rounds: Количество раундов обучения
        logger: Логгер
    """
    if training_mode:
        # Сохраняем данные обучения
        try:
            if ai_player and ai_player.performance_metrics.get("games_played", 0) > 0:
                ai_player.save_learning_data()
                if not getattr(sys, "frozen", False):
                    print(
                        f"[AI] Режим обучения завершен. Сыграно матчей: {training_rounds}"
                    )
                    print("[AI] Данные обучения сохранены.")
            else:
                # КРИТИЧНО: Не сохраняем данные, если не было сыграно ни одной игры (только в файл, не в консоль)
                logger.debug(
                    f"[AI DEBUG] Данные обучения не сохранены - не было сыграно игр (games_played={ai_player.performance_metrics.get('games_played', 0) if ai_player else 0})"
                )
        except Exception as e:
            if not getattr(sys, "frozen", False):
                print(f"[AI] Предупреждение: не удалось сохранить данные обучения: {e}")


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


def finalize_game_setup(
    ball: Ball,
    paddle: Paddle,
    training_mode: bool,
    ai_player: Optional[Any],
    settings_manager: Any,
    logger: Any,
    game_start_time: float,
) -> None:
    """
    Завершает настройку игры перед входом в основной цикл.

    Args:
        ball: Объект мяча
        paddle: Объект платформы
        training_mode: Режим обучения
        ai_player: Объект AI игрока
        settings_manager: Менеджер настроек
        logger: Логгер
        game_start_time: Время начала игры
    """
    # Настраиваем AI-систему для режима обучения
    if training_mode and ai_player is not None:
        setup_ai_player_for_training(ai_player, ball, settings_manager, logger)

    # Игра начинается сразу
    # ✅ Рандомизация направления мяча при старте (если включена)
    if RANDOM_BALL_START_DIRECTION:
        ball.vel_x, ball.vel_y = set_random_ball_angle(ball)
    else:
        ball.vel_x = ball.get_speed()  # Направление вправо (по умолчанию)
        ball.vel_y = -ball.get_speed()

    # Логируем настройку игры
    logger.debug(
        f"[AI DEBUG] Игра настроена, game_started=True, ball.vel_x={ball.vel_x}, ball.vel_y={ball.vel_y}, random_start={RANDOM_BALL_START_DIRECTION}"
    )

    # Логируем в консоль при первом запуске
    if not getattr(sys, "frozen", False):
        direction_info = "рандом" if RANDOM_BALL_START_DIRECTION else "фикс"
        angle_degrees = int(math.degrees(math.atan2(ball.vel_x, -ball.vel_y)))
        direction_text = (
            "влево" if ball.vel_x < 0 else "вправо" if ball.vel_x > 0 else "прямо"
        )
        print()
        print(f"[GAME START] Игра запущена!")
        print(
            f"[GAME START] Мяч: скорость={ball.get_speed()}, направление={direction_text} ({direction_info}), угол={angle_degrees}°, vel_x={ball.vel_x}, vel_y={ball.vel_y} | Платформа: x={paddle.rect.x} | Кирпичей: {BRICK_ROWS * BRICK_COLS}"
        )
        print()
