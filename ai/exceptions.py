"""
Кастомные исключения для AI системы.
"""


class AIPlayerError(Exception):
    """Базовое исключение для AIPlayer."""



class InvalidStateError(AIPlayerError):
    """Ошибка недопустимого состояния игры."""



class ConfigurationError(AIPlayerError):
    """Ошибка конфигурации AI."""



class PredictionError(AIPlayerError):
    """Ошибка при предсказании траектории или позиции."""



class LearningError(AIPlayerError):
    """Ошибка в системе обучения."""



class DataError(AIPlayerError):
    """Ошибка при работе с данными (загрузка/сохранение)."""

