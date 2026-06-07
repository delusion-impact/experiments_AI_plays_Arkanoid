# -*- coding: utf-8 -*-
"""Диагностика game loop — обработка флагов нежелательного поведения"""

from typing import Any, Dict


def _collect_diagnostic_data(
    ai_player: Any,
    ball: Any,
    paddle: Any,
    score: int,
    lives_left: int,
    bricks: list,
    frame_counter: int,
) -> Dict[str, Any]:
    """Собирает диагностические данные о состоянии игры и AI"""
    data: Dict[str, Any] = {
        "frame_counter": frame_counter,
        "ball_cx": ball.rect.centerx,
        "ball_cy": ball.rect.centery,
        "ball_vx": ball.vel_x,
        "ball_vy": ball.vel_y,
        "ball_speed": ball.get_speed(),
        "paddle_x": paddle.rect.x,
        "paddle_y": paddle.rect.y,
        "paddle_cx": paddle.rect.centerx,
        "score": score,
        "lives_left": lives_left,
        "bricks_count": len(bricks),
        "last_bounce_type": ball.last_bounce_type,
        "last_bounce_x": ball.last_bounce_x,
        "last_bounce_y": ball.last_bounce_y,
        "last_bounce_frame": ball.last_bounce_frame,
        "gs_ball_x": -1,
        "gs_ball_y": -1,
        "gs_paddle_x": -1,
        "post_last_x": -1,
        "post_last_y": -1,
        "inter_x": -1,
        "offset_ratio": 0.0,
    }

    if ai_player is None:
        return data

    try:
        has_traj = (
            hasattr(ai_player, "trajectory_predictor")
            and ai_player.trajectory_predictor is not None
            and hasattr(ai_player, "current_game_state")
            and ai_player.current_game_state is not None
        )
        if not has_traj:
            return data

        gs = ai_player.current_game_state
        data["gs_ball_x"] = int(gs.ball_position.x)
        data["gs_ball_y"] = int(gs.ball_position.y)
        data["gs_paddle_x"] = int(gs.paddle_position.x)

        predictor = ai_player.trajectory_predictor
        traj = predictor.get_optimized_trajectory(
            gs, max_relevant_points=2000
        )
        if not traj:
            return data

        inter = predictor.predict_paddle_intersection(
            gs, gs.paddle_position.y
        )
        if inter is None or not hasattr(inter, "x"):
            return data

        data["inter_x"] = inter.x
        paddle_top_y = (
            inter.y
            if hasattr(inter, "y")
            else gs.paddle_position.y - 15
        )
        predicted_cx = predictor.predict_paddle_center(gs, inter.x)

        from ai.game_state import Point as GSPt  # noqa: E402

        bp = GSPt(inter.x, paddle_top_y)
        post_traj = predictor.predict_after_bounce_trajectory(
            gs, bp, inter.x, paddle_center_x=predicted_cx,
        )
        if post_traj:
            mi = min(
                range(len(post_traj)),
                key=lambda j: post_traj[j].y,
            )
            post_traj = post_traj[: mi + 1]
            last = post_traj[-1]
            data["post_last_x"] = int(last.x)
            data["post_last_y"] = int(last.y)
    except Exception:
        pass

    return data


def _print_diagnostics(
    data: Dict[str, Any], ai_player: Any, logger: Any
) -> None:
    """Форматирует и выводит диагностические данные"""
    offset_ratio = (
        (data["inter_x"] - data["gs_paddle_x"]) / 60
        if data["inter_x"] > 0 and data["gs_paddle_x"] > 0
        else 0
    )
    msg = (
        f"[USER FLAG] НЕЖЕЛАТЕЛЬНОЕ ПОВЕДЕНИЕ (Space) "
        f"кадр={data['frame_counter']} | "
        f"Ракетка: real.x={data['paddle_x']} y={data['paddle_y']} "
        f"cx={data['paddle_cx']} | "
        f"Мяч: real.cx={data['ball_cx']} cy={data['ball_cy']} "
        f"gs.cx={data['gs_ball_x']} cy={data['gs_ball_y']} "
        f"vx={data['ball_vx']} vy={data['ball_vy']} "
        f"speed={data['ball_speed']} | "
        f"Отскок: type={data['last_bounce_type']} "
        f"pos=({data['last_bounce_x']},{data['last_bounce_y']}) "
        f"f={data['last_bounce_frame']} | "
        f"score={data['score']} lives={data['lives_left']} "
        f"bricks={data['bricks_count']} | "
        f"post_last=({data['post_last_x']},{data['post_last_y']}) | "
        f"paddle_cx={data['gs_paddle_x']} int_x={data['inter_x']} "
        f"offset_ratio={offset_ratio:.2f}"
    )
    print(msg)
    if ai_player is not None:
        if hasattr(ai_player, "_logger") and ai_player._logger:
            ai_player._logger.warning(msg)
        if hasattr(ai_player, "performance_logger"):
            ai_player.performance_logger.log_ball_paddle_positions(
                data["ball_cx"],
                data["ball_cy"],
                data["ball_vx"],
                data["ball_vy"],
                data["paddle_x"],
                data["paddle_y"],
                0,
                0,
                "USER_FLAG_UNDESIRABLE_BEHAVIOR",
            )


def process_user_flag_diagnostic(
    ai_player: Any,
    ball: Any,
    paddle: Any,
    score: int,
    lives_left: int,
    bricks: list,
    frame_counter: int,
    logger: Any,
) -> None:
    """Обрабатывает флаг нежелательного поведения (Space) — диагностика."""
    data = _collect_diagnostic_data(
        ai_player, ball, paddle, score, lives_left, bricks, frame_counter
    )
    _print_diagnostics(data, ai_player, logger)
