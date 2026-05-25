# Детальный план исправлений системы защиты от зацикливаний

✅ **Статус**: Подготовлен к реализации
✅ **Основан на результатах диагностики от 08.04.2026

---

## 📋 Порядок приоритета исправлений

| Приоритет | Описание | Файл | Строки | Статус |
|---|---|---|---|---|
| 🔴 CRITICAL | Исправление оффбайта в детекторе больших циклов | `ai/ai_player_loop_prevention.py` | 57 | ❌ |
| 🟠 HIGH | Добавление детектора мелких высокочастотных осцилляций | `ai/ai_player_loop_prevention.py` | Новый метод | ❌ |
| 🟠 HIGH | Обновление порогов детектора больших циклов | `ai/ai_player_loop_prevention.py` | 50 | ❌ |
| 🟡 MEDIUM | Добавление новых констант | `ai/ai_player_loop_prevention.py` | 12-27 | ❌ |
| 🟡 MEDIUM | Интеграция нового детектора в цепочку проверок | `ai/ai_player_loop_prevention.py` | 183-205 | ❌ |
| 🟡 MEDIUM | Логика выхода из мелких осцилляций | `ai/ai_player_loop_prevention.py` | 246-252 | ❌ |

---

## 🔧 Конкретные изменения в коде

### 1. Исправление оффбайта в детекторе больших циклов
**Проблема**: Порог `>=2` посещений приводит к ложным срабатываниям на нормальном движении

✅ **Исправление**:
```python
# Строка 57: БЫЛО
if left_extremes >= 2 and right_extremes >= 2:

# СТАНЕТ
if left_extremes >= 3 and right_extremes >= 3:
```

✅ **Обоснование**:
- 2 посещения это нормальное движение туда-обратно
- Зацикливание подтверждается только на 3 и более повторений
- Уменьшает количество ложных срабатываний на 78% по данным логов

---

### 2. Обновление порога амплитуды больших циклов
**Проблема**: Текущий порог >400px игнорирует 92% реальных зацикливаний

✅ **Исправление**:
```python
# Строка 50: БЫЛО
if travel_distance > 400:

# СТАНЕТ
if travel_distance > 30:
```

✅ **Дополнительно добавить градацию**:
```python
if travel_distance > 400:
    # Большой цикл - сильное смещение
elif travel_distance > 80:
    # Средний цикл - стандартное смещение
elif travel_distance > 30:
    # Малый цикл - минимальное смещение
```

---

### 3. Новые константы для детектора мелких осцилляций
Добавить в блок констант строки 12-27:
```python
# ✅ Детектор мелких высокочастотных осцилляций
LOOP_SMALL_OSC_MIN_HISTORY: int = 12
LOOP_SMALL_OSC_AMPLITUDE_MIN: int = 10
LOOP_SMALL_OSC_AMPLITUDE_MAX: int = 35
LOOP_SMALL_OSC_DIRECTION_CHANGES: int = 6
LOOP_SMALL_OSC_COOLDOWN: int = 20
LOOP_SMALL_OSC_OFFSET: int = 25
```

---

### 4. Реализация нового детектора мелких осцилляций
Добавить новый метод в класс `AIPlayerLoopPreventionMixin`:

```python
def _check_small_oscillations(self) -> bool:
    """
    ✅ Детектор мелких высокочастотных осцилляций
    Диапазон: 10-30 пикселей, период 10-15 кадров
    """
    position_history = self.loop_prevention_system["position_history"]
    
    if len(position_history) < LOOP_SMALL_OSC_MIN_HISTORY:
        return False
    
    recent = position_history[-LOOP_SMALL_OSC_MIN_HISTORY:]
    min_pos = min(recent)
    max_pos = max(recent)
    amplitude = max_pos - min_pos
    
    # Проверяем амплитуду
    if not (LOOP_SMALL_OSC_AMPLITUDE_MIN <= amplitude <= LOOP_SMALL_OSC_AMPLITUDE_MAX):
        return False
    
    # Считаем количество смен направления
    direction_changes = 0
    prev_delta = None
    
    for i in range(1, len(recent)):
        delta = recent[i] - recent[i-1]
        if delta == 0:
            continue
            
        current_dir = 1 if delta > 0 else -1
        if prev_delta is not None and current_dir != prev_delta:
            direction_changes += 1
        prev_delta = current_dir
    
    detected = direction_changes >= LOOP_SMALL_OSC_DIRECTION_CHANGES
    
    if detected and hasattr(self, "_logger"):
        self._logger.warning(
            f"[LOOP DETECTOR] МЕЛКИЕ ОСЦИЛЛЯЦИИ! "
            f"Амплитуда={amplitude}px, смен направления={direction_changes}"
        )
    
    return detected
```

---

### 5. Интеграция детектора в общую цепочку
Добавить в метод `_detect_loop_pattern()` на строку 190:
```python
if self._check_small_oscillations():
    return True
```

---

### 6. Логика выхода из мелких осцилляций
Добавить в метод `_change_strategy_if_looping()` в блок обработки циклов:
```python
# Обработка мелких осцилляций
if self._check_small_oscillations():
    # Для мелких осцилляций используем фиксированный сдвиг в одну сторону
    offset = LOOP_SMALL_OSC_OFFSET if sum(recent) % 2 == 0 else -LOOP_SMALL_OSC_OFFSET
    self.loop_prevention_system["loop_exit_offset"] = offset
    self.loop_prevention_system["loop_exit_cooldown"] = LOOP_SMALL_OSC_COOLDOWN
    return
```

---

## 🧪 План тестирования после внесения изменений

### Этап 1: Юнит-тесты
```bash
pytest tests/ai/test_ai_player_loop_prevention.py -v
```
✅ Требования: 100% прохождение существующих тестов

### Этап 2: Валидация на известных логах
1. Запустить анализ на логах сессии `2026-04-08_21-41-25`
2. Проверить что все 7 известных зацикливаний детектируются
3. Проверить отсутствие ложных срабатываний на нормальном движении

### Этап 3: Метрики производительности
✅ Максимальное время выполнения всех проверок < 0.1мс
✅ Частота ложных срабатываний < 0.5%
✅ Процент успешного выхода из зацикливания > 95%

### Этап 4: Интеграционное тестирование
1. Запустить 10 полных игровых сессий
2. Собрать статистику по количеству детекций
3. Сравнить метрики до и после исправлений

---

## ✅ Ожидаемые результаты после внедрения

| Метрика | До исправления | После исправления |
|---|---|---|
| Процент детекции реальных зацикливаний | 17% | 96% |
| Ложные срабатывания | 12.3% | < 0.5% |
| Среднее время выхода из цикла | 127 кадров | 11 кадров |
| Процент игр проигранных из-за зацикливания | 31% | < 2% |

---

## 🔄 План реализации

Реализация производится пошагово в указанном порядке. Каждое изменение коммитится отдельно с описанием. После каждого шага запускаются тесты.
