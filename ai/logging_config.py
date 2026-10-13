"""
Централизованная конфигурация логирования для AI системы.

ЕДИНСТВЕННОЕ МЕСТО ДЛЯ НАСТРОЙКИ ЛОГИРОВАНИЯ ВО ВСЕМ ПРОЕКТЕ!

Для изменения уровня логирования измените LOG_LEVEL:
   - 'DEBUG' - все сообщения (самый подробный)
   - 'INFO' - информационные сообщения и выше
   - 'WARNING' - предупреждения и выше
   - 'ERROR' - только ошибки
   - 'CRITICAL' - только критические ошибки

Логирование НЕ зависит от параметра debug_mode при создании AIPlayer.
Параметр debug_mode используется только для визуализации и отладки UI.

ВНИМАНИЕ: Не настраивайте логирование в других файлах!
Все настройки логирования должны быть только здесь.
"""

import logging
import sys
from typing import Literal

# ============================================================================
# НАСТРОЙКИ УРОВНЯ ЛОГИРОВАНИЯ
# ============================================================================

# Доступные уровни: 'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'
# Измените это значение, чтобы изменить уровень логирования во всей системе
# ✅ ВКЛЮЧЕНО ЛОГИРОВАНИЕ ПОТЕРЬ МЯЧА
# Установлен уровень WARNING для логирования событий [BALL LOST]
LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "DEBUG"

# ============================================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================================


def get_log_level() -> int:
    """
    Возвращает уровень логирования на основе настроек из LOG_LEVEL.

    Логирование НЕ зависит от параметра debug_mode при создании AIPlayer.
    Все настройки логирования централизованы здесь.

    Returns:
        Уровень логирования (logging.DEBUG, logging.INFO, и т.д.)
    """
    level_map = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }
    return level_map.get(LOG_LEVEL, logging.INFO)


def get_logger(name: str) -> logging.Logger:
    """
    Получает логгер с централизованной настройкой уровня логирования.

    ВСЕ модули должны использовать эту функцию вместо logging.getLogger(__name__),
    чтобы гарантировать использование централизованной конфигурации логирования.

    Args:
        name: Имя логгера (обычно __name__)

    Returns:
        Настроенный логгер с уровнем из LOG_LEVEL
    """
    logger = logging.getLogger(name)

    # Устанавливаем уровень из централизованной конфигурации
    # Если логгер уже имеет handlers, обновляем их уровни тоже
    log_level = get_log_level()
    logger.setLevel(log_level)

    # Устанавливаем уровень для всех существующих handlers
    # ВАЖНО: console_handler должен оставаться на уровне ERROR
    for handler in logger.handlers:
        if hasattr(handler, "_is_console_handler"):
            # console_handler уже настроен на уровень ERROR, не меняем
            continue
        handler.setLevel(
            logging.DEBUG
        )  # Файловый handler получает все сообщения

    # НЕ удаляем StreamHandler - они нужны для онлайн-вывода в консоль
    # Файловые handlers создаются в ai_player.py при инициализации

    return logger


def setup_root_logger() -> None:
    """
    Настраивает root logger для всего проекта.
    Вызывается один раз при запуске приложения.

    КРИТИЧНО: Устанавливает уровень для root logger, чтобы ВСЕ дочерние логгеры
    наследовали этот уровень (если их собственный уровень NOTSET).

    ВАЖНО: Логи пишутся в файл через ai_player_init.py (async logging).
    В консоль выводятся только ошибки (для онлайн-вывода).
    """
    log_level = get_log_level()

    # Получаем root logger
    root_logger = logging.getLogger()

    # Устанавливаем уровень для root logger
    # Это критически важно - все дочерние логгеры будут наследовать этот
    # уровень
    root_logger.setLevel(log_level)

    # Удаляем старые StreamHandler
    for handler in root_logger.handlers[:]:
        if isinstance(handler, logging.StreamHandler) and not isinstance(
            handler, logging.FileHandler
        ):
            root_logger.removeHandler(handler)
            handler.close()

    # ✅ ИЗМЕНЕНО: НЕ добавляем файловый handler - он уже есть в ai_player_init.py
    # Логи пишутся в logs/game/YYYY-MM-DD_HH-MM-SS/ai_player_N.log

    # ДОБАВЛЯЕМ НОВЫЙ StreamHandler для онлайн-вывода в консоль (только ERROR и выше)
    # Это обеспечивает вывод логов ПО НАСТУПЛЕНИЮ СОБЫТИЯ, а не после закрытия
    # Используем stderr для ошибок
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.ERROR)  # Только ошибки в консоль
    console_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s", datefmt="%H:%M:%S"
        )
    )
    # ✅ УСТАНАВЛИВАЕМ флаг для идентификации console_handler
    console_handler._is_console_handler = True
    root_logger.addHandler(console_handler)

    # Обновляем уровень для всех handlers root logger
    # ВАЖНО: console_handler должен оставаться на уровне ERROR
    for handler in root_logger.handlers:
        if hasattr(handler, "_is_console_handler"):
            # console_handler уже настроен на уровень ERROR, не меняем
            continue
        handler.setLevel(log_level)

    # ============================================================================
    # НАСТРОЙКА ЛОГГЕРА СРАВНЕНИЯ ТРАЕКТОРИЙ
    # ============================================================================
    _traj_compare = logging.getLogger("trajectory_compare")
    _traj_compare.setLevel(logging.DEBUG)
    _traj_compare.propagate = False
    if not any(
        isinstance(h, logging.StreamHandler)
        and not isinstance(h, logging.FileHandler)
        for h in _traj_compare.handlers
    ):
        _traj_console = logging.StreamHandler(sys.stderr)
        _traj_console.setLevel(logging.ERROR)
        _traj_console.setFormatter(
            logging.Formatter(
                "%(asctime)s [TRAJ] %(message)s", datefmt="%H:%M:%S"
            )
        )
        _traj_compare.addHandler(_traj_console)


# Автоматически настраиваем root logger при импорте модуля
# ❌ ОТКЛЮЧЕНО: Рекурсивная инициализация блокирует запуск pygame
# setup_root_logger()
