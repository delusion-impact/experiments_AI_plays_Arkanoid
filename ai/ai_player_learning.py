"""
Модуль для обучения и метрик в AIPlayer.
Содержит методы обучения, обновления метрик и обработки результатов игры.
"""

from .ai_player_learning_core_part1 import AIPlayerLearningCorePart1Mixin
from .ai_player_learning_core_part2 import AIPlayerLearningCorePart2Mixin
from .ai_player_match_processing import AIPlayerMatchProcessingMixin


class AIPlayerLearningMixin(
    AIPlayerLearningCorePart1Mixin,
    AIPlayerLearningCorePart2Mixin,
    AIPlayerMatchProcessingMixin,
):
    """
    Миксин для методов обучения и метрик.
    Добавляет методы обучения, обновления метрик и обработки результатов игры.
    """

    # Методы learn_from_result и _update_performance_metrics теперь в ai_player_learning_core_part1.py
    # Методы on_game_end, _reset_game_state_trackers,
    # _reset_current_game_stats теперь в ai_player_learning_core_part2.py

    # Методы get_optimal_ball_speed, get_optimal_paddle_speed_multiplier, get_adjusted_paddle_speed,
    # update_training_stats, _get_average_efficiency, _process_training_match,
    # _print_ml_system_metrics, _save_session_metrics, _print_training_parameters,
    # _print_console_summary теперь в ai_player_match_processing.py
