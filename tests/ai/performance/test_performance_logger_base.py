"""
Tests for PerformanceLogger (ai/performance/logging_core_base.py).
"""

import json
from unittest.mock import Mock

from ai.performance.logging_core_base import PerformanceLogger


class TestPerformanceLoggerInit:
    def test_default_init(self):
        logger = PerformanceLogger()
        assert logger.session_id is not None
        assert logger.actions_log == []
        assert logger.game_results == []
        assert logger.enable_session_logging is False
        assert logger.session_log_file is None

    def test_init_with_session_logging(self):
        logger = PerformanceLogger(enable_session_logging=True)
        assert logger.enable_session_logging is True
        assert logger.session_log_file is not None
        assert "session_" in logger.session_log_file

    def test_init_with_custom_session_id(self):
        logger = PerformanceLogger(session_id="custom_123")
        assert logger.session_id == "custom_123"


class TestPerformanceLoggerActions:
    def test_log_action_appends(self):
        logger = PerformanceLogger(enable_session_logging=True)
        logger.log_action({"type": "test", "value": 42})
        assert len(logger.actions_log) == 1
        assert logger.actions_log[0]["type"] == "test"

    def test_log_action_disabled_when_no_session(self):
        logger = PerformanceLogger()
        logger.log_action({"type": "test", "value": 42})
        assert len(logger.actions_log) == 0

    def test_log_game_start(self):
        logger = PerformanceLogger(enable_session_logging=True)
        gs = Mock()
        gs.ball_position = Mock(x=400, y=300)
        gs.ball_velocity = Mock(x=5, y=-3)
        gs.paddle_position = Mock(x=400, y=550)
        gs.remaining_bricks = [Mock() for _ in range(50)]
        logger.log_game_start(gs)
        assert len(logger.actions_log) >= 1
        assert logger.actions_log[0]["type"] == "game_start"


class TestPerformanceLoggerPart2:
    def test_log_ball_paddle_positions(self):
        logger = PerformanceLogger()
        logger.log_action = Mock()

        logger.log_ball_paddle_positions(
            ball_x=400,
            ball_y=300,
            ball_vel_x=5,
            ball_vel_y=-3,
            paddle_x=380,
            paddle_y=550,
            paddle_width=120,
            paddle_height=15,
        )

        logger.log_action.assert_called_once()
        data = logger.log_action.call_args[0][0]
        assert data["type"] == "ball_paddle_positions"
        assert data["ball"]["centerx"] == 400
        assert data["paddle"]["centerx"] == 440

    def test_log_trajectory_prediction(self):
        logger = PerformanceLogger()
        logger.log_action = Mock()

        logger.log_trajectory_prediction(
            predicted_trajectory=[{"x": 400, "y": 300}],
            actual_result={"hit": True},
        )

        logger.log_action.assert_called_once()
        data = logger.log_action.call_args[0][0]
        assert data["type"] == "trajectory_prediction"
        assert data["predicted_points_count"] == 1

    def test_log_brick_interaction(self):
        logger = PerformanceLogger()
        logger.log_action = Mock()

        logger.log_brick_interaction(
            brick_hit=True,
            bricks_destroyed=[{"x": 200, "y": 100}],
            predicted_bricks=[{"x": 200, "y": 100}],
        )

        logger.log_action.assert_called_once()
        data = logger.log_action.call_args[0][0]
        assert data["type"] == "brick_interaction"
        assert data["brick_hit"] is True
        assert data["destroyed_count"] == 1

    def test_log_decision_making(self):
        logger = PerformanceLogger()
        logger.log_action = Mock()

        logger.log_decision_making(
            decision_reason="target_change",
            considered_options=[{"opt": "A"}, {"opt": "B"}],
            chosen_option={"opt": "A"},
            decision_confidence=0.85,
        )

        logger.log_action.assert_called_once()
        data = logger.log_action.call_args[0][0]
        assert data["type"] == "decision_making"
        assert data["decision_confidence"] == 0.85

    def test_log_performance_metrics(self):
        logger = PerformanceLogger()
        logger.log_action = Mock()

        logger.log_performance_metrics({"fps": 60.0, "accuracy": 0.9})

        logger.log_action.assert_called_once()
        data = logger.log_action.call_args[0][0]
        assert data["type"] == "performance_metrics"
        assert data["fps"] == 60.0

    def test_sticking_detection_auto_classify(self):
        logger = PerformanceLogger()
        logger.log_action = Mock()

        logger.log_ball_paddle_positions(
            ball_x=440,
            ball_y=555,
            ball_vel_x=0,
            ball_vel_y=0,
            paddle_x=380,
            paddle_y=550,
            paddle_width=120,
            paddle_height=15,
            event_type="frame_update",
        )

        data = logger.log_action.call_args[0][0]
        assert data["event_type"] == "BALL_STICKING_DETECTED"

    def test_calculate_prediction_accuracy(self):
        from types import SimpleNamespace

        logger = PerformanceLogger()
        actual = [SimpleNamespace(x=100, y=200), SimpleNamespace(x=300, y=400)]
        predicted = [SimpleNamespace(x=100, y=200)]

        acc = logger._calculate_prediction_accuracy(actual, predicted)
        assert acc == 0.5

    def test_calculate_prediction_accuracy_no_prediction(self):
        from types import SimpleNamespace

        logger = PerformanceLogger()
        actual = [SimpleNamespace(x=100, y=200)]

        acc = logger._calculate_prediction_accuracy(actual, None)
        assert acc == 0.0


class TestPerformanceLoggerSaveGameResult:
    def test_save_session_log_disabled_by_default(self):
        logger = PerformanceLogger()
        logger.save_session_log()
        # No exception = OK. Session logging is disabled by default.

    def test_game_results_appended_on_game_end(self):
        logger = PerformanceLogger(enable_session_logging=True)
        gs = Mock()
        gs.ball_position.x = 400
        gs.ball_position.y = 300
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = -3
        gs.paddle_position.x = 400
        gs.remaining_bricks = [Mock() for _ in range(48)]

        logger.log_game_start(gs)
        logger.log_game_end(gs, success=False, final_score=10)

        assert len(logger.game_results) == 1
        assert logger.game_results[0]["type"] == "game_end"


class TestPerformanceLoggerGameStartEnd:
    def test_log_game_end_adds_result(self):
        logger = PerformanceLogger(enable_session_logging=True)
        gs = Mock()
        gs.ball_position.x = 400
        gs.ball_position.y = 300
        gs.ball_velocity.x = 5
        gs.ball_velocity.y = -3
        gs.paddle_position.x = 400
        gs.remaining_bricks = [Mock() for _ in range(30)]

        logger.log_game_start(gs)
        logger.log_game_end(gs, success=False, final_score=50)

        assert len(logger.game_results) == 1
        assert logger.game_results[0]["final_score"] == 50


class TestCustomJSONEncoder:
    def test_encode_point(self):
        from ai.game_state import Point
        from ai.performance.logging_core_utils import CustomJSONEncoder

        data = {"pos": Point(100, 200)}
        result = json.dumps(data, cls=CustomJSONEncoder)
        assert '"x": 100' in result
        assert '"y": 200' in result
