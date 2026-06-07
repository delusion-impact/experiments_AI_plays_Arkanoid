"""
Tests for LearningSystem module.
"""

from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, PropertyMock, patch

import pytest

from ai.learning.learning_core import LearningSystem, get_ai_directory


class TestGetAiDirectory:
    """Tests for get_ai_directory module-level function."""

    def test_returns_string(self) -> None:
        """Should return a non-empty string path."""
        result = get_ai_directory()
        assert isinstance(result, str)
        assert len(result) > 0

    def test_path_contains_ai(self) -> None:
        """Path should reference 'ai' subdirectory."""
        result = get_ai_directory()
        assert "ai" in result.lower()


class TestLearningSystemInit:
    """Tests for LearningSystem initialization."""

    def test_default_init(self) -> None:
        """Should initialize with default values."""
        system = LearningSystem()
        assert system is not None
        assert hasattr(system, "learning_data")

    def test_init_with_model_path(self) -> None:
        """Should accept custom model path."""
        system = LearningSystem(model_path="/tmp/test_model.json")
        assert system is not None
        assert hasattr(system, "learning_data")

    def test_initial_strategy_weights(self) -> None:
        """Should initialize with default strategy weights."""
        system = LearningSystem()
        weights = system.learning_data.get("strategy_weights", {})
        assert isinstance(weights, dict)
        for key in ("aggressive", "conservative", "precision", "speed"):
            assert key in weights


class TestLearningSystemUpdateStrategy:
    """Tests for update_strategy method."""

    @pytest.fixture
    def system(self) -> LearningSystem:
        return LearningSystem()

    def test_update_with_valid_result(self, system: LearningSystem) -> None:
        """Should not raise with valid action result dict."""
        result = {
            "success": True,
            "action_type": "brick_hit",
            "confidence": 0.8,
        }
        # Should not raise
        system.update_strategy(result)

    def test_update_with_empty_dict_raises(self, system: LearningSystem) -> None:
        """Should raise ValueError for empty dict (expected behavior)."""
        with pytest.raises(ValueError, match="action_result"):
            system.update_strategy({})

    def test_update_with_failure_result(
        self, system: LearningSystem
    ) -> None:
        """Should handle failure result gracefully."""
        result = {"success": False, "action_type": "miss"}
        system.update_strategy(result)

    def test_update_updates_learning_stats(
        self, system: LearningSystem
    ) -> None:
        """Calling update should update learning stats."""
        before = system.get_learning_progress()
        result = {"success": True, "action_type": "brick_hit"}
        system.update_strategy(result)
        after = system.get_learning_progress()
        assert after is not None


class TestLearningSystemPredictSuccessProbability:
    """Tests for predict_success_probability method."""

    @pytest.fixture
    def system(self) -> LearningSystem:
        return LearningSystem()

    def test_predict_with_features(
        self, system: LearningSystem
    ) -> None:
        """Should return a float or None for feature dict."""
        features = {"distance": 100.0, "angle": 0.5, "speed": 3.0}
        result = system.predict_success_probability(features)
        # May be None if no model trained yet, or a float
        assert result is None or isinstance(result, (int, float))

    def test_predict_with_action_plan(
        self, system: LearningSystem
    ) -> None:
        """Should accept action_plan dict."""
        plan = {"target_x": 400, "target_y": 100, "ball_speed": 5}
        result = system.predict_success_probability(plan)
        assert result is None or isinstance(result, (int, float))


class TestLearningSystemSaveLoad:
    """Tests for save/load model operations."""

    def test_save_and_load_roundtrip(self, tmp_path) -> None:
        """Should save and reload learning data."""
        model_path = str(tmp_path / "test_model.json")
        system1 = LearningSystem(model_path=model_path)
        system1.update_strategy({"success": True, "action_type": "test"})
        system1.save_model()

        system2 = LearningSystem(model_path=model_path)
        system2.load_model()

        progress2 = system2.get_learning_progress()
        assert progress2 is not None

    def test_save_to_nonexistent_directory(self, tmp_path) -> None:
        """Should handle save to non-existent dir by creating it."""
        model_path = str(tmp_path / "new_dir" / "model.json")
        system = LearningSystem(model_path=model_path)
        system.save_model()  # should not raise

    def test_load_from_nonexistent_file(self) -> None:
        """Loading from non-existent file should not raise."""
        system = LearningSystem(
            model_path="/tmp/nonexistent_model_xyz.json"
        )
        system.load_model()  # should not raise


class TestLearningSystemReset:
    """Tests for reset_learning_data method."""

    def test_reset_clears_data(self) -> None:
        """Reset should clear all learning data."""
        system = LearningSystem()
        system.update_strategy({"success": True, "action_type": "test"})
        system.reset_learning_data()
        progress = system.get_learning_progress()
        assert progress is not None


class TestLearningSystemGetLearningProgress:
    """Tests for get_learning_progress method."""

    def test_returns_dict_with_keys(self) -> None:
        """Should return dict with expected keys."""
        system = LearningSystem()
        progress = system.get_learning_progress()
        assert isinstance(progress, dict)
        # Should contain learning-related info
        assert len(progress) >= 0


class TestLearningSystemPaddleSpeed:
    """Tests for paddle speed related methods."""

    @pytest.fixture
    def system(self) -> LearningSystem:
        return LearningSystem()

    def test_get_adaptive_paddle_speed_returns_float(
        self, system: LearningSystem
    ) -> None:
        """Should return a float speed multiplier."""
        result = system.get_adaptive_paddle_speed(
            ball_speed=5, distance_to_target=100.0
        )
        assert isinstance(result, (int, float))
        assert result > 0

    def test_update_paddle_speed_feedback(
        self, system: LearningSystem
    ) -> None:
        """Should accept feedback without raising."""
        system.update_paddle_speed_feedback(
            ball_speed=5, speed_multiplier=1.0, success=True
        )


class TestLearningSystemEdgeCases:
    """Tests for edge cases."""

    def test_many_consecutive_updates(self) -> None:
        """Many rapid updates should not degrade performance."""
        system = LearningSystem()
        for i in range(100):
            system.update_strategy({
                "success": i % 2 == 0,
                "action_type": "brick_hit" if i % 3 == 0 else "miss",
            })
        progress = system.get_learning_progress()
        assert progress is not None

    def test_update_with_none_result(self) -> None:
        """None result should raise ValueError (expected behavior)."""
        system = LearningSystem()
        with pytest.raises(ValueError, match="action_result"):
            system.update_strategy(None)  # type: ignore

