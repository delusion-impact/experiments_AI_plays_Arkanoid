"""
Mixin for prompt generation and user prompt control.
"""

from typing import Any, Dict


class LearningSystemPromptsMixin:
    """Mixin with prompt generation and user prompt control methods."""

    def generate_behavior_prompt(
        self, current_situation: Dict[str, Any]
    ) -> str:
        """Генерирует промпт для описания правил поведения и стратегий ИИ"""
        weights = self.learning_data["strategy_weights"]
        prompt = f"""
        Опиши правила поведения и стратегии ИИ в игре на основе следующих параметров:
        - Веса стратегий: aggressive={weights['aggressive']}, conservative={weights['conservative']}, precision={weights['precision']}, speed={weights['speed']}
        - Текущая ситуация: количество кирпичей={current_situation.get('bricks_remaining', 25)}, скорость мяча={current_situation.get('ball_speed', 5)}, давление времени={current_situation.get('time_pressure', False)}
        - История успешных/неуспешных действий: {self.learning_data['learning_stats']}
        - Предпочтительные позиции: {self.learning_data['position_preferences']}
        - Паттерны траекторий: {self.learning_data['trajectory_patterns']}

        Сформулируй рекомендации по поведению для текущей ситуации и объясни логику выбора стратегии.
        """
        return prompt

    def set_user_prompt_destruction_control(self, prompt: str) -> None:
        """Устанавливает пользовательский промпт "разрушение и контроль" """
        if not prompt or not prompt.strip():
            prompt = """
        ВАЖНО:
        Приоритет: точность попадания в оставшиеся блоки. Если осталось менее 10 блоков, использовать точное прицеливание. 
                   Скорость платформы должна быть достаточной для достижения цели, но не избыточной.

        Поведение: всегда позиционировать платформу так что бы отбитие мяча было точно в оставшийся блок. 
                   траектория мяча известна. секция платформы с определенным углом отбития известна. 
                   координаты оставшихся блоков известны. нужно только правильно позиционировать платформу.

        ИСКЛЮЧИТЬ: многократное отбитие мяча в потолок, если на пути мяча нет блоков.
        КРИТИЧНО: не допускать более 2 последовательных отбитий в пустоту. после 2 отбитий в пустоту 
                  принудительно использовать координаты оставшихся блоков для точного прицеливания.
                  использовать лог передвижения платформы для анализа и улучшения позиционирования.
        """

        self.learning_data["user_prompt_destruction_control"] = prompt
        self.save_model()

    def get_user_prompt_destruction_control(self) -> str:
        """Возвращает текущий пользовательский промпт "разрушение и контроль"."""
        prompt = self.learning_data.get("user_prompt_destruction_control", "")
        return str(prompt) if prompt else ""

    def apply_user_prompt_rules(
        self, current_situation: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Применяет правила из пользовательского промпта к текущей ситуации."""
        prompt = self.get_user_prompt_destruction_control()
        if not prompt:
            return {}

        applied_rules: Dict[str, Any] = {}
        prompt_lower = prompt.lower()

        if (
            "осталось" in prompt_lower
            or "осталось менее" in prompt_lower
            or "мало блоков" in prompt_lower
        ):
            bricks_remaining = current_situation.get("bricks_remaining", 25)
            if bricks_remaining <= 10:
                applied_rules["precision_priority"] = True
                applied_rules["aggressive_penalty"] = float(0.7)

        if (
            "скорость платформы" in prompt_lower
            or "не избыточной" in prompt_lower
        ):
            applied_rules["speed_limit"] = float(2.5)

        if (
            "точное прицеливание" in prompt_lower
            or "точность попадания" in prompt_lower
        ):
            applied_rules["precision_boost"] = float(1.3)

        if (
            "разрушение" in prompt_lower
            or "все блоки" in prompt_lower
            or "50 блоков" in prompt_lower
        ):
            applied_rules["destruction_priority"] = True
            applied_rules["completion_goal"] = int(50)

        if "координаты" in prompt_lower or "координат" in prompt_lower:
            applied_rules["use_brick_coordinates"] = True
            applied_rules["force_precise_targeting"] = True

        if (
            "отбитие" in prompt_lower and "пустот" in prompt_lower
        ) or "более 2" in prompt_lower:
            applied_rules["max_empty_bounces"] = int(2)
            applied_rules["prevent_empty_bounces"] = True

        if "лог" in prompt_lower and "передвижен" in prompt_lower:
            applied_rules["use_movement_log"] = True

        return applied_rules
