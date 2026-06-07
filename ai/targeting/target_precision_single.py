"""
Single-brick precision aiming mixin for AIPlayer.
"""

from typing import Any, Dict, Optional

from ..ai_player_protocol import AIPlayerProtocol


class AIPlayerTargetPrecisionSingleBrickMixin(AIPlayerProtocol):
    """Mixin for single-brick precision targeting."""

    def _handle_single_brick_precision(
        self,
        landing_x: float,
        ball_y: float,
        zones: Dict[str, float],
        bricks_count: int,
        ball_speed: int,
        user_rules: Dict[str, Any],
    ) -> Optional[int]:
        if bricks_count == 1:
            target_brick = None
            if self.current_game_state.remaining_bricks:
                target_brick = (
                    self.current_game_state.remaining_bricks[0]
                )
            if target_brick:
                optimal_offset = (
                    self.position_calculator.calculate_optimal_offset(
                        landing_x, target_brick, self.current_game_state
                    )
                )
                paddle_half_width = self.paddle_width / 2
                optimal_position = landing_x - (
                    optimal_offset * paddle_half_width
                )
                safe_margin = 30
                min_position = paddle_half_width + safe_margin
                max_position = (
                    self.screen_width
                    - paddle_half_width
                    - safe_margin
                    - self.config.paddle.boundary_offset
                )
                optimal_position = self._ensure_safe_paddle_position(
                    float(optimal_position), landing_x
                )
                optimal_position = max(
                    min_position,
                    min(max_position, int(optimal_position)),
                )
                in_separation_zone = (
                    zones["separation_zone_start"]
                    <= ball_y
                    < zones["paddle_zone_start"]
                )
                if in_separation_zone:
                    self.separation_zone_tracker.target_position_set = (
                        False
                    )
                    self.separation_zone_tracker.target_position = None
                    self._set_target_position_if_needed(
                        int(optimal_position), "last_brick_precision"
                    )
                if self.current_game_state:
                    brick_x = getattr(target_brick, "x", 0)
                    brick_y = getattr(target_brick, "y", 0)
                    self._log_paddle_movement(
                        self.current_game_state.paddle_position.x,
                        int(optimal_position),
                        f"КРИТИЧНО: Точное прицеливание "
                        f"в ПОСЛЕДНИЙ кирпич "
                        f"({brick_x:.0f}, {brick_y:.0f}), "
                        f"offset={optimal_offset:.2f}",
                        1.0,
                    )
                return int(optimal_position)
        return None
