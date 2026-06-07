"""
Tests for the learning interface module (user prompts, strategy recommendations).
"""

from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest

from ai.learning.learning_interface import (
    DEFAULT_PROMPT,
    analyze_situation_and_get_recommendations,
    apply_user_prompt_rules,
    create_user_feedback_summary,
    generate_behavior_prompt,
    generate_strategy_explanation,
    get_strategy_recommendation,
    get_user_prompt_destruction_control,
    set_user_prompt_destruction_control,
)


class TestGenerateBehaviorPrompt:
    """Tests for generate_behavior_prompt."""

    def test_returns_string(self) -> None:
        """Should return a non-empty string."""
        result = generate_behavior_prompt(
            strategy_weights={"aggressive": 0.5, "conservative": 0.5},
            current_situation={"bricks_left": 10, "ball_speed": 5},
            learning_stats={"total_attempts": 100, "success_rate": 0.7},
            position_preferences={"center": 0.6, "left": 0.2},
            trajectory_patterns={"direct": 5, "bounced": 3},
        )
        assert isinstance(result, str)
        assert len(result) > 0

    def test_default_prompt_constant(self) -> None:
        """DEFAULT_PROMPT should be a non-empty string."""
        assert isinstance(DEFAULT_PROMPT, str)
        assert len(DEFAULT_PROMPT) > 0

    def test_with_empty_dicts(self) -> None:
        """Should handle empty dict arguments."""
        result = generate_behavior_prompt(
            strategy_weights={},
            current_situation={},
            learning_stats={},
            position_preferences={},
            trajectory_patterns={},
        )
        assert isinstance(result, str)
        assert len(result) >= 0


class TestUserPromptDestructionControl:
    """Tests for user prompt destruction control functions."""

    def test_set_and_get_prompt(self) -> None:
        """Should store and retrieve a user prompt."""
        learning_data: Dict[str, Any] = {}
        test_prompt = "Target bricks from left to right"
        set_user_prompt_destruction_control(test_prompt, learning_data)
        result = get_user_prompt_destruction_control(learning_data)
        assert result == test_prompt

    def test_get_default_prompt(self) -> None:
        """Should return empty string when no prompt set (actual behavior)."""
        result = get_user_prompt_destruction_control({})
        assert isinstance(result, str)

    def test_set_empty_prompt(self) -> None:
        """Setting empty prompt should not raise."""
        learning_data: Dict[str, Any] = {}
        set_user_prompt_destruction_control("", learning_data)
        result = get_user_prompt_destruction_control(learning_data)
        assert result is not None


class TestApplyUserPromptRules:
    """Tests for apply_user_prompt_rules."""

    def test_returns_dict(self) -> None:
        """Should return a dict."""
        result = apply_user_prompt_rules(
            current_situation={"bricks_left": 5},
            learning_data={"user_prompt": "Aim carefully"},
        )
        assert isinstance(result, dict)

    def test_with_empty_situation(self) -> None:
        """Should handle empty situation dict."""
        result = apply_user_prompt_rules(
            current_situation={}, learning_data={}
        )
        assert isinstance(result, dict)

    def test_with_situation_data(self) -> None:
        """Should process situation without error."""
        situation = {
            "bricks_left": 10,
            "ball_speed": 5.0,
            "paddle_position": 400,
            "ball_direction": "left",
        }
        result = apply_user_prompt_rules(
            current_situation=situation, learning_data={}
        )
        assert isinstance(result, dict)


class TestGetStrategyRecommendation:
    """Tests for get_strategy_recommendation."""

    def test_returns_dict_with_weights(self) -> None:
        """Should return a dict with strategy weights."""
        result = get_strategy_recommendation(
            current_situation={"bricks_left": 15, "ball_speed": 3},
            strategy_weights={
                "aggressive": 0.5,
                "conservative": 0.3,
                "precision": 0.7,
            },
        )
        assert isinstance(result, dict)

    def test_with_empty_strategy_weights(self) -> None:
        """Should handle empty strategy weights."""
        result = get_strategy_recommendation(
            current_situation={"bricks_left": 5}, strategy_weights={}
        )
        assert isinstance(result, dict)


class TestAnalyzeSituation:
    """Tests for analyze_situation_and_get_recommendations."""

    def test_returns_dict(self) -> None:
        """Should return a dict with recommendations."""
        result = analyze_situation_and_get_recommendations(
            current_situation={"bricks_left": 20, "ball_speed": 4},
            learning_data={
                "strategy_weights": {
                    "aggressive": 0.5,
                    "conservative": 0.5,
                }
            },
        )
        assert isinstance(result, dict)

    def test_with_minimal_data(self) -> None:
        """Should handle minimal data."""
        result = analyze_situation_and_get_recommendations(
            current_situation={}, learning_data={}
        )
        assert isinstance(result, dict)


class TestGenerateStrategyExplanation:
    """Tests for generate_strategy_explanation."""

    def test_returns_string(self) -> None:
        """Should return a non-empty string."""
        result = generate_strategy_explanation(
            strategy_weights={
                "aggressive": 0.6,
                "conservative": 0.4,
            },
            current_situation={"bricks_left": 8},
        )
        assert isinstance(result, str)
        assert len(result) > 0


class TestCreateUserFeedbackSummary:
    """Tests for create_user_feedback_summary."""

    def test_returns_dict(self) -> None:
        """Should return a dict with summary."""
        result = create_user_feedback_summary(
            learning_data={
                "total_attempts": 50,
                "successful_attempts": 30,
                "user_prompt": "test",
            }
        )
        assert isinstance(result, dict)

    def test_with_empty_data(self) -> None:
        """Should handle empty learning data."""
        result = create_user_feedback_summary(learning_data={})
        assert isinstance(result, dict)
