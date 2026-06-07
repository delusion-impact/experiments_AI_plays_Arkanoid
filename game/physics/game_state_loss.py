"""
Module: game_state_loss (combiner)
Re-exports all loss-handling functions from their canonical modules.
"""

from .game_state_loss_core import (  # noqa: F401
    _run_loss_ai_processing,
    handle_all_lives_lost_after_ball_loss,
)
from .game_state_loss_core_part2 import (  # noqa: F401
    handle_ball_loss,
)
from .game_state_loss_helpers import (  # noqa: F401
    _collect_loss_diagnostic_data,
    _handle_ai_training_on_loss,
    _log_loss_to_file,
    _print_loss_diagnostic_report,
)
