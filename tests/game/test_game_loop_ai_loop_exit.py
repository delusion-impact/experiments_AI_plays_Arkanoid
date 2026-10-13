"""
Тесты для защиты финальной фазы подлёта от подмены цели
антизацикливанием в game/game_loop_ai.py.
"""

from types import SimpleNamespace

from game.game_config import SCREEN_WIDTH
from game.game_loop_ai import (
    _apply_loop_exit_target,
    _apply_retarget_suppression,
    _is_final_approach,
    _tick_emergency_exit,
)
from game.game_models import Ball, Paddle


def _make_ball(x: int, y: int, vel_y: int) -> Ball:
    ball = Ball()
    ball.rect.centerx = x
    ball.rect.centery = y
    ball.vel_x = 0
    ball.vel_y = vel_y
    return ball


def _make_paddle() -> Paddle:
    paddle = Paddle()
    return paddle


def _make_player(**loop_values) -> SimpleNamespace:
    system = {
        "emergency_loop_exit": False,
        "emergency_target_position": None,
        "emergency_hold_frames": 120,
        "emergency_exit_count": 0,
        "loop_exit_offset": 0,
        "loop_exit_cooldown": 0,
    }
    system.update(loop_values)
    player = SimpleNamespace(loop_prevention_system=system)
    player.current_game_state = None
    return player


class TestIsFinalApproach:
    def test_ball_below_paddle_top_soon(self):
        """Мяч в 100px над платформой при vel_y=10 → ~10 кадров."""
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 100, vel_y=10)
        assert _is_final_approach(ball, paddle) is True

    def test_ball_far_away(self):
        """Мяч высоко и медленный — не финальная фаза."""
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, 50, vel_y=1)
        assert _is_final_approach(ball, paddle) is False

    def test_ball_moving_up(self):
        """Мяч летит вверх — не финальная фаза."""
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 20, vel_y=-5)
        assert _is_final_approach(ball, paddle) is False

    def test_slow_ball_close_uses_gap(self):
        """Медленный мяч близко к платформе считается финальной фазой."""
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 40, vel_y=1)
        assert _is_final_approach(ball, paddle) is True


class TestApplyLoopExitTarget:
    def test_offset_applied_away_from_final_phase(self):
        """Вне финальной фазы смещение анти-лупа применяется."""
        player = _make_player(loop_exit_offset=-100, loop_exit_cooldown=300)
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, 50, vel_y=1)
        assert _apply_loop_exit_target(player, 600, ball, paddle) == 500

    def test_offset_ignored_in_final_phase(self):
        """В финальной фазе цель остаётся точкой приземления."""
        player = _make_player(loop_exit_offset=-100, loop_exit_cooldown=300)
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 40, vel_y=8)
        assert _apply_loop_exit_target(player, 640, ball, paddle) == 640

    def test_emergency_target_ignored_in_final_phase(self):
        """Аварийная цель не перекрывает точку приземления на подлёте."""
        player = _make_player(
            emergency_loop_exit=True,
            emergency_target_position=510,
        )
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 40, vel_y=8)
        assert _apply_loop_exit_target(player, 641, ball, paddle) == 641

    def test_emergency_target_applied_far_away(self):
        """Вне финальной фазы аварийная цель применяется."""
        player = _make_player(
            emergency_loop_exit=True,
            emergency_target_position=510,
        )
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, 50, vel_y=1)
        assert _apply_loop_exit_target(player, 641, ball, paddle) == 510

    def test_confirmed_loop_overrides_final_phase(self):
        """Подтверждённый цикл без блоков важнее финального подлёта."""
        player = _make_player(
            emergency_loop_exit=True,
            emergency_target_position=510,
            _bounce_without_brick_detected=True,
        )
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 40, vel_y=8)
        # Даже на подлёте берём аварийную цель.
        assert _apply_loop_exit_target(player, 641, ball, paddle) == 510


class TestApplyRetargetSuppression:
    def test_aim_never_suppressed(self):
        """Прицел в блок не подавляется — берётся новое значение."""
        rs = {
            "last_target_x": 740,
            "last_target_frame": 100,
            "retarget_cooldown": 3,
            "large_change_threshold": 40,
        }
        # |711-740|=29 < 40 и cooldown активен, но has_aim=True
        target, accepted = _apply_retarget_suppression(711.0, True, rs, 100)
        assert target == 711
        assert accepted is True

    def test_formula_suppressed_within_cooldown(self):
        rs = {
            "last_target_x": 740,
            "last_target_frame": 100,
            "retarget_cooldown": 3,
            "large_change_threshold": 40,
        }
        target, accepted = _apply_retarget_suppression(715.0, False, rs, 100)
        assert target == 740
        assert accepted is False

    def test_formula_applied_after_cooldown(self):
        """После кулдауна цель обновляется — латч не вечен."""
        rs = {
            "last_target_x": 740,
            "last_target_frame": 100,
            "retarget_cooldown": 3,
            "large_change_threshold": 40,
        }
        target, accepted = _apply_retarget_suppression(715.0, False, rs, 103)
        assert target == 715
        assert accepted is True

    def test_formula_applied_on_large_jump(self):
        rs = {
            "last_target_x": 740,
            "last_target_frame": 100,
            "retarget_cooldown": 3,
            "large_change_threshold": 40,
        }
        target, accepted = _apply_retarget_suppression(640.0, False, rs, 100)
        assert target == 640
        assert accepted is True

    def test_first_ever_target_accepted(self):
        rs = {
            "last_target_x": None,
            "last_target_frame": -60,
            "retarget_cooldown": 3,
            "large_change_threshold": 40,
        }
        target, accepted = _apply_retarget_suppression(715.0, False, rs, 5)
        assert target == 715
        assert accepted is True


class TestTickEmergencyExit:
    def test_released_in_final_phase(self):
        """На финальном подлёте аварийный режим снимается."""
        player = _make_player(
            emergency_loop_exit=True,
            emergency_target_position=510,
        )
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 40, vel_y=8)
        _tick_emergency_exit(player, paddle, ball)
        assert player.loop_prevention_system["emergency_loop_exit"] is False
        assert (
            player.loop_prevention_system["emergency_target_position"] is None
        )

    def test_hold_decrements_when_not_final(self):
        """Вне финальной фазы удержание тикает."""
        player = _make_player(
            emergency_loop_exit=True,
            emergency_target_position=510,
            emergency_hold_frames=5,
        )
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, 50, vel_y=1)
        _tick_emergency_exit(player, paddle, ball)
        assert player.loop_prevention_system["emergency_hold_frames"] == 4
        assert player.loop_prevention_system["emergency_loop_exit"] is True

    def test_not_released_in_final_phase_when_confirmed_loop(self):
        """При подтверждённом цикле финальный подлёт не снимает удержание."""
        player = _make_player(
            emergency_loop_exit=True,
            emergency_target_position=510,
            emergency_hold_frames=60,
            _bounce_without_brick_detected=True,
        )
        paddle = _make_paddle()
        ball = _make_ball(SCREEN_WIDTH // 2, paddle.rect.top - 40, vel_y=8)
        _tick_emergency_exit(player, paddle, ball)
        assert player.loop_prevention_system["emergency_loop_exit"] is True
        assert (
            player.loop_prevention_system["emergency_target_position"] == 510
        )
