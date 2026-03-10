"""
Module: learning_interface
"""

import os
import json
import random
from typing import Dict, List, Optional, Any, Tuple

from pathlib import Path

    def generate_behavior_prompt(self, current_situation: Dict[str, Any]) -> str:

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

        """

        Устанавливает пользовательский промпт "разрушение и контроль" для настройки правил работы алгоритма.



        """

        # Если промпт не указан, используем промпт по умолчанию с рекомендациями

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

        """

        Возвращает текущий пользовательский промпт "разрушение и контроль".



        Returns:

            Текстовый промпт с правилами для алгоритма.

        """

        prompt = self.learning_data.get("user_prompt_destruction_control", "")

        return str(prompt) if prompt else ""




    def apply_user_prompt_rules(

        self, current_situation: Dict[str, Any]

    ) -> Dict[str, Any]:

        """

        Применяет правила из пользовательского промпта "разрушение и контроль" к текущей ситуации.



        Args:

            current_situation: Текущая ситуация в игре



        Returns:

            Словарь с примененными правилами (например, {"precision_priority": True, "speed_limit": 2.0})

        """

        prompt = self.get_user_prompt_destruction_control()

        if not prompt:

            return {}



        applied_rules: Dict[str, Any] = {}



        # Анализируем промпт и извлекаем правила

        prompt_lower = prompt.lower()



        # Правило 1: Приоритет точности при малом количестве блоков

        if (

            "осталось" in prompt_lower

            or "осталось менее" in prompt_lower

            or "мало блоков" in prompt_lower

        ):

            bricks_remaining = current_situation.get("bricks_remaining", 25)

            if bricks_remaining <= 10:

                applied_rules["precision_priority"] = True

                applied_rules["aggressive_penalty"] = float(

                    0.7

                )  # Снижаем агрессивность



        # Правило 2: Ограничение скорости платформы

        if "скорость платформы" in prompt_lower or "не избыточной" in prompt_lower:

            applied_rules["speed_limit"] = float(2.5)  # Ограничиваем скорость платформы



        # Правило 3: Точное прицеливание

        if (

            "точное прицеливание" in prompt_lower

            or "точность попадания" in prompt_lower

        ):

            applied_rules["precision_boost"] = float(

                1.3

            )  # Увеличиваем приоритет точности



        # Правило 4: Приоритет разрушения всех блоков

        if (

            "разрушение" in prompt_lower

            or "все блоки" in prompt_lower

            or "50 блоков" in prompt_lower

        ):

            applied_rules["destruction_priority"] = True

            applied_rules["completion_goal"] = int(50)  # Цель - все 50 блоков



        # Правило 5: Использование координат блоков для точного прицеливания

        if "координаты" in prompt_lower or "координат" in prompt_lower:

            applied_rules["use_brick_coordinates"] = True

            applied_rules["force_precise_targeting"] = True



        # Правило 6: Исключение многократных отбитий в пустоту

        if (

            "отбитие" in prompt_lower and "пустот" in prompt_lower

        ) or "более 2" in prompt_lower:

            applied_rules["max_empty_bounces"] = int(2)

            applied_rules["prevent_empty_bounces"] = True



        # Правило 7: Использование лога передвижения

        if "лог" in prompt_lower and "передвижен" in prompt_lower:

            applied_rules["use_movement_log"] = True



        return applied_rules




    def get_strategy_recommendation(

        self, current_situation: Dict[str, Any]

    ) -> Dict[str, float]:

        """

        Возвращает рекомендации по стратегии для текущей ситуации



        Args:

            current_situation: Текущая ситуация в игре



        Returns:

            Рекомендуемые веса стратегий

        """

        base_weights = self.learning_data["strategy_weights"].copy()



        bricks_count = current_situation.get("bricks_remaining", 25)

        ball_speed = current_situation.get("ball_speed", 5)

        time_pressure = current_situation.get("time_pressure", False)



        if bricks_count <= 5:

            base_weights["precision"] *= 1.3

            base_weights["aggressive"] *= 0.8

        elif bricks_count >= 20:

            base_weights["aggressive"] *= 1.2

            base_weights["precision"] *= 0.9



        if ball_speed >= 80:

            base_weights["speed"] *= 1.3

            base_weights["conservative"] *= 0.8



        total_weight = sum(base_weights.values())

        if total_weight > 0:

            normalized_weights: Dict[str, float] = {

                k: float(v / total_weight) for k, v in base_weights.items()

            }

            return normalized_weights



        return {k: float(v) for k, v in base_weights.items()}



