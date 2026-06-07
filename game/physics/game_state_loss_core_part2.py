"""
Module: game_state_loss_core_part2
"""

import sys
from typing import Any, Optional, Tuple

from ai.ai_player import AIPlayer

from ..game_models import Ball, Paddle
from .game_state_loss_helpers import (
    _collect_loss_diagnostic_data,
    _handle_ai_training_on_loss,
    _log_loss_to_file,
    _print_loss_diagnostic_report,
)


def handle_ball_loss(
    ball: Ball,
    paddle: Paddle,
    ball_hits_paddle_top: bool,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    bricks: list,
) -> Tuple[bool, bool]:
    if ball.rect.bottom > paddle.rect.top and not ball_hits_paddle_top:
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] Мяч потерян! Обрабатываем...")

        if training_mode and ai_player is not None:
            if not getattr(sys, "frozen", False):
                diagnostic_data = _collect_loss_diagnostic_data(
                    ball, paddle, ai_player
                )
                _print_loss_diagnostic_report(diagnostic_data, ai_player)
                _log_loss_to_file(
                    diagnostic_data["ball_x"],
                    diagnostic_data["paddle_x"],
                    diagnostic_data["predicted_landing_x"],
                    diagnostic_data["prediction_error"],
                    diagnostic_data["optimal_x"],
                    ai_player,
                )

            _handle_ai_training_on_loss(ball, paddle, bricks, ai_player)

        return True, True

    return False, False
