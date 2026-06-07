"""
Модуль пользовательского интерфейса и рекомендаций.
Содержит функции для генерации промптов и рекомендаций.
"""

from typing import Any, Dict

DEFAULT_PROMPT = """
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


def generate_behavior_prompt(
    strategy_weights: Dict[str, float],
    current_situation: Dict[str, Any],
    learning_stats: Dict[str, Any],
    position_preferences: Dict[str, Any],
    trajectory_patterns: Dict[str, Any],
) -> str:
    """
    Генерирует промпт для описания правил поведения и стратегий ИИ.

    Args:
        strategy_weights: Веса стратегий
        current_situation: Текущая игровая ситуация
        learning_stats: Статистика обучения
        position_preferences: Предпочтения позиций
        trajectory_patterns: Паттерны траекторий

    Returns:
        Текстовый промпт с описанием стратегии
    """
    weights = strategy_weights
    prompt = f"""
Опиши правила поведения и стратегии ИИ в игре на основе следующих параметров:
- Веса стратегий: aggressive={weights.get('aggressive', 0.5)}, conservative={weights.get('conservative', 0.5)}, precision={weights.get('precision', 0.5)}, speed={weights.get('speed', 0.5)}
- Текущая ситуация: количество кирпичей={current_situation.get('bricks_remaining', 25)}, скорость мяча={current_situation.get('ball_speed', 5)}, давление времени={current_situation.get('time_pressure', False)}
- История успешных/неуспешных действий: {learning_stats}
- Предпочтительные позиции: {position_preferences}
- Паттерны траекторий: {trajectory_patterns}

Сформулируй рекомендации по поведению для текущей ситуации и объясни логику выбора стратегии.
"""
    return prompt


def set_user_prompt_destruction_control(
    prompt: str, learning_data: Dict[str, Any]
) -> None:
    """
    Устанавливает пользовательский промпт "разрушение и контроль".

    Args:
        prompt: Текст промпта
        learning_data: Словарь данных обучения для сохранения промпта
    """
    if not prompt or not prompt.strip():
        prompt = DEFAULT_PROMPT

    learning_data["user_prompt_destruction_control"] = prompt


def get_user_prompt_destruction_control(learning_data: Dict[str, Any]) -> str:
    """
    Возвращает текущий пользовательский промпт "разрушение и контроль".

    Args:
        learning_data: Словарь данных обучения

    Returns:
        Текстовый промпт
    """
    prompt = learning_data.get("user_prompt_destruction_control", "")
    return str(prompt) if prompt else ""


def apply_user_prompt_rules(
    current_situation: Dict[str, Any], learning_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Применяет правила из пользовательского промпта к текущей ситуации.

    Args:
        current_situation: Текущая игровая ситуация
        learning_data: Словарь данных обучения

    Returns:
        Словарь с примененными правилами
    """
    prompt = get_user_prompt_destruction_control(learning_data)
    if not prompt:
        return {}

    applied_rules: Dict[str, Any] = {}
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
            applied_rules["aggressive_penalty"] = 0.7

    # Правило 2: Ограничение скорости платформы
    if "скорость платформы" in prompt_lower or "не избыточной" in prompt_lower:
        applied_rules["speed_limit"] = 2.5

    # Правило 3: Точное прицеливание
    if (
        "точное прицеливание" in prompt_lower
        or "точность попадания" in prompt_lower
    ):
        applied_rules["precision_boost"] = 1.3

    # Правило 4: Приоритет разрушения всех блоков
    if (
        "разрушение" in prompt_lower
        or "все блоки" in prompt_lower
        or "50 блоков" in prompt_lower
    ):
        applied_rules["destruction_priority"] = True
        applied_rules["completion_goal"] = 50

    # Правило 5: Использование координат блоков
    if "координаты" in prompt_lower or "координат" in prompt_lower:
        applied_rules["use_brick_coordinates"] = True
        applied_rules["force_precise_targeting"] = True

    # Правило 6: Исключение многократных отбитий в пустоту
    if (
        "отбитие" in prompt_lower and "пустот" in prompt_lower
    ) or "более 2" in prompt_lower:
        applied_rules["max_empty_bounces"] = 2
        applied_rules["prevent_empty_bounces"] = True

    # Правило 7: Использование лога передвижения
    if "лог" in prompt_lower and "передвижен" in prompt_lower:
        applied_rules["use_movement_log"] = True

    return applied_rules


def get_strategy_recommendation(
    current_situation: Dict[str, Any], strategy_weights: Dict[str, float]
) -> Dict[str, float]:
    """
    Возвращает рекомендации по стратегии для текущей ситуации.

    Args:
        current_situation: Текущая игровая ситуация
        strategy_weights: Базовые веса стратегий

    Returns:
        Рекомендуемые веса стратегий
    """
    base_weights = strategy_weights.copy()

    bricks_count = current_situation.get("bricks_remaining", 25)
    ball_speed = current_situation.get("ball_speed", 5)
    time_pressure = current_situation.get("time_pressure", False)

    if bricks_count <= 5:
        base_weights["precision"] = base_weights.get("precision", 0.5) * 1.3
        base_weights["aggressive"] = base_weights.get("aggressive", 0.5) * 0.8
    elif bricks_count >= 20:
        base_weights["aggressive"] = base_weights.get("aggressive", 0.5) * 1.2
        base_weights["precision"] = base_weights.get("precision", 0.5) * 0.9

    if ball_speed >= 80:
        base_weights["speed"] = base_weights.get("speed", 0.5) * 1.3
        base_weights["conservative"] = (
            base_weights.get("conservative", 0.5) * 0.8
        )

    total_weight = sum(base_weights.values())
    if total_weight > 0:
        normalized_weights: Dict[str, float] = {
            k: float(v / total_weight) for k, v in base_weights.items()
        }
        return normalized_weights

    return {k: float(v) for k, v in base_weights.items()}


def analyze_situation_and_get_recommendations(
    current_situation: Dict[str, Any], learning_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Комплексный анализ ситуации и получение рекомендаций.

    Args:
        current_situation: Текущая игровая ситуация
        learning_data: Словарь данных обучения

    Returns:
        Словарь с рекомендациями и анализом
    """
    strategy_weights = learning_data.get(
        "strategy_weights",
        {
            "aggressive": 0.5,
            "conservative": 0.5,
            "precision": 0.5,
            "speed": 0.5,
        },
    )

    # Применяем правила из пользовательского промпта
    prompt_rules = apply_user_prompt_rules(current_situation, learning_data)

    # Получаем рекомендации по стратегии
    strategy_recommendation = get_strategy_recommendation(
        current_situation, strategy_weights
    )

    # Анализируем текущую ситуацию
    bricks_remaining = current_situation.get("bricks_remaining", 25)
    ball_speed = current_situation.get("ball_speed", 5)

    # Определяем приоритеты на основе ситуации
    priorities = {}

    if bricks_remaining <= 5:
        priorities["mode"] = "precision"
        priorities["focus"] = "maximize accuracy"
    elif bricks_remaining >= 20 and ball_speed < 50:
        priorities["mode"] = "aggressive"
        priorities["focus"] = "destroy blocks"
    else:
        priorities["mode"] = "balanced"
        priorities["focus"] = "maintain control"

    return {
        "strategy_weights": strategy_recommendation,
        "prompt_rules": prompt_rules,
        "priorities": priorities,
        "situation_analysis": {
            "bricks_remaining": bricks_remaining,
            "ball_speed": ball_speed,
            "time_pressure": current_situation.get("time_pressure", False),
        },
    }


def generate_strategy_explanation(
    strategy_weights: Dict[str, float], current_situation: Dict[str, Any]
) -> str:
    """
    Генерирует текстовое объяснение выбранной стратегии.

    Args:
        strategy_weights: Веса стратегий
        current_situation: Текущая ситуация

    Returns:
        Текстовое объяснение
    """
    bricks = current_situation.get("bricks_remaining", 25)
    speed = current_situation.get("ball_speed", 5)

    # Определяем доминирующую стратегию
    dominant = max(strategy_weights.items(), key=lambda x: x[1])

    explanations = []

    if dominant[0] == "aggressive":
        explanations.append(
            "AI выбрал агрессивную стратегию для быстрого уничтожения блоков."
        )
    elif dominant[0] == "conservative":
        explanations.append(
            "AI выбрал консервативную стратегию для сохранения позиции."
        )
    elif dominant[0] == "precision":
        explanations.append(
            "AI выбрал точную стратегию для аккуратного отбития мяча."
        )
    elif dominant[0] == "speed":
        explanations.append(
            "AI выбрал скоростную стратегию для быстрого реагирования."
        )

    if bricks <= 5:
        explanations.append(
            f"Осталось мало блоков ({bricks}), приоритет - точность."
        )
    elif bricks >= 20:
        explanations.append(
            f"Много блоков ({bricks}), приоритет - скорость разрушения."
        )

    if speed >= 80:
        explanations.append(
            f"Высокая скорость мяча ({speed}), требуется быстрая реакция."
        )

    return " ".join(explanations)


def create_user_feedback_summary(
    learning_data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Создает сводку обратной связи для пользователя.

    Args:
        learning_data: Словарь данных обучения

    Returns:
        Словарь со сводкой
    """
    stats = learning_data.get("learning_stats", {})
    strategy_weights = learning_data.get("strategy_weights", {})
    position_prefs = learning_data.get("position_preferences", {})
    trajectory_patterns = learning_data.get("trajectory_patterns", {})

    total_iterations = stats.get("total_learning_iterations", 0)
    successful = stats.get("successful_adaptations", 0)
    failed = stats.get("failed_adaptations", 0)

    success_rate = (
        successful / total_iterations if total_iterations > 0 else 0.0
    )

    return {
        "total_iterations": total_iterations,
        "successful_actions": successful,
        "failed_actions": failed,
        "success_rate": success_rate,
        "average_improvement": stats.get("average_improvement", 0.0),
        "dominant_strategy": (
            max(strategy_weights.items(), key=lambda x: x[1])[0]
            if strategy_weights
            else None
        ),
        "learned_positions": len(position_prefs),
        "trajectory_patterns_learned": len(trajectory_patterns),
    }
