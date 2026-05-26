# ROOT CAUSE ANALYSIS v3 — Зацикливание платформы Arkanoid AI
**Дата:** 2026-05-26
**Версия:** v3 (полный пересмотр после 2 неудачных исправлений)

---

## 1. Executive Summary (Резюме)

Проблема: алгоритм AI зацикливается в 100% игр, loop detectors срабатывают постоянно, платформа перестает сбивать блоки. После 2 итераций исправлений (включение emergency exit, RULE VIOLATION fixes) проблема не решена.

Коренная причина: **механизм RULE VIOLATION BLOCKED блокирует легитимные обновления целевой позиции платформы**, что приводит к неправильному позиционированию платформы и потере мяча.

---

## 2. Детальный анализ логов (сессия 13:57:06)

### 2.1 Цепочка отказа — покадрово

Берем момент из ai_player_1.log (строка 3480-3506):

```
Frame 1: Мяч на y=488, движется вниз
  - paddle_x=694 (у правого края)
  - ball_x у правой стены
  - FIXED TARGET WALL CHECK: time_to_wall=1.7 < 3.5 → сбрасываем цель
  - get_optimal_paddle_position → 788 → clamped to 724
  - RULE VIOLATION BLOCKED: разница=30px, мс=17 → ИГНОРИРУЕМ ❌
  - Target остается 694, хотя нужно 724

Frame 2: Мяч на y=518
  - FIXED TARGET WALL CHECK снова: time_to_wall=0.7
  - get_optimal_paddle_position → 694 (без изменений)
  - movement: -1 (стоим на месте)

Frame 3: Мяч пролетает мимо!
  - BALL LOST: ball_x=792, paddle=694, цель=694, ошибка=98px ❌
```

**Вывод:** Платформа стоит на 694px, мяч приземляется на 788-792px. Разница 98px — гарантированный пропуск мяча.

### 2.2 Почему RULE VIOLATION BLOCKED блокирует

Механизм в `target_tracker.py`:
1. `_handle_fixed_target()` вызывает `reset_target_position()` → устанавливает `target_reset_frame`
2. Затем `set_new_target()` вызывает `get_optimal_paddle_position()` → новый target = 724
3. `set_target_position()` проверяет `ms_since_last_reset < MIN_RESET_INTERVAL` → 17ms < 150ms → BLOCKED
4. Новая позиция (724) НЕ применяется, остается старая (694)

RULE VIOLATION BLOCKED был добавлен для подавления микро-флуктуаций `final_zone_live_recalc`, но он также блокирует ЛЕГИТИМНЫЕ обновления после `FIXED TARGET WALL CHECK`.

### 2.3 Вторичная проблема: Loop detector

Из-за того что RULE VIOLATION постоянно генерирует WARNING логи и сбросы/переустановки цели, `position_history` накапливает колебания. `_check_movement_loop()` видит "диапазон 458↔724, дистанция=266px" и объявляет "БОЛЬШОЙ ЦИКЛ РАСКАЧИВАНИЯ".

После этого `_change_strategy_if_looping()` срабатывает, offset применяется, но он слишком мал (2-40px) и не может компенсировать 98px ошибку позиционирования.

### 2.4 Третичная проблема: Adaptive timeout

`adaptive_timeout = 60.0 / ball_vel_y` для ball_speed=29 дает 2.07с, clamped до 3.0с.
Таймер срабатывает каждые 3.1с, что приводит к бесконечному циклу "3 секунды зацикливания → сброс таймера → 3 секунды зацикливания".

---

## 3. Коренные причины (Root Causes)

### Root Cause #1: RULE VIOLATION BLOCKED блокирует легитимные обновления
**Файл:** `ai/strategy/target_tracker.py`
**Описание:** `reset_target_position()` устанавливает `target_reset_frame`, а следующий за ним `set_target_position()` находит что прошло <150мс и блокирует обновление. Это делает `FIXED TARGET WALL CHECK` бесполезным.
**Гипотеза:** Механизм RULE VIOLATION был создан для подавления флуктуаций `final_zone_live_recalc`, но он сломал нормальную работу `_handle_fixed_target`.

### Root Cause #2: FIXED TARGET WALL CHECK сбрасывает цель, но обновление не применяется
**Файл:** `ai/strategy/paddle_movement_adaptive.py`
**Описание:** При обнаружении близости мяча к стене, `reset_target_position()` вызывается ДО вычисления новой позиции. После вычисления новой позиции, `set_target_position()` не может применить её из-за RULE VIOLATION BLOCKED.
**Гипотеза:** `reset_target_position()` не должен вызываться при wall check. Вместо этого нужно сразу вычислять новую позицию и устанавливать её.

### Root Cause #3: Loop detector не отличает реальный цикл от флуктуаций RULE VIOLATION
**Файл:** `ai/ai_player_loop_prevention.py`
**Описание:** `position_history` накапливает артефакты от RULE VIOLATION, которые выглядят как цикл.
**Гипотеза:** Нужно очищать position_history при сбросе таймера в `_check_no_brick_hit_timeout()`.

### Root Cause #4: LIVE TARGET UPDATE в _handle_fixed_target не синхронизирован с _set_new_target
**Файл:** `ai/strategy/paddle_movement_adaptive.py`
**Описание:** `FINAL FIX LIVE TARGET UPDATE` обновляет target каждый кадр, но `_handle_fixed_target` также вызывает `FIXED TARGET WALL CHECK`, который пытается перехватить управление. Два механизма конфликтуют.
**Гипотеза:** `FIXED TARGET WALL CHECK` и `FINAL FIX LIVE TARGET UPDATE` должны быть объединены.

---

## 4. План исправлений (Step-by-Step)

### Шаг 1: Исправить RULE VIOLATION BLOCKED
**Файл:** `ai/strategy/target_tracker.py`
**Действие:** В методе `set_target_position()`, когда `ms_since_last_reset < MIN_RESET_INTERVAL`, НЕ блокировать обновление если разница позиций > 20px (значительное изменение траектории).
**Логика:** Микро-флуктуации (5-15px) блокируем, значительные изменения (20+px) — пропускаем.

### Шаг 2: Убрать reset_target_position() из FIXED TARGET WALL CHECK
**Файл:** `ai/strategy/paddle_movement_adaptive.py`
**Действие:** В `_handle_fixed_target()`, в блоке `FIXED TARGET WALL CHECK`, вместо вызова `self.target_tracker.reset_target_position()`, напрямую вычислять новую позицию и устанавливать через `set_target_position()`.
**Логика:** reset создает временную метку, которая блокирует последующий set.

### Шаг 3: Clear position_history при сбросе таймера
**Файл:** `ai/ai_player_loop_prevention.py`
**Действие:** В `_check_no_brick_hit_timeout()`, при сбросе таймера (когда current_bricks_count < old_brick_count), добавить очистку `movement_history`, `position_history` и `trajectory_history`.
**Логика:** Если блок был сбит — это не цикл. Чистим историю чтобы старые артефакты не вызывали ложные срабатывания.

### Шаг 4: Увеличить MIN_RESET_INTERVAL для final_zone_live_recalc
**Файл:** `ai/strategy/target_tracker.py` ИЛИ `ai/strategy/paddle_movement_adaptive.py`
**Действие:** Увеличить порог обновления final_zone_live_recalc с 10px до 15px, чтобы уменьшить частоту обновлений.
**Логика:** Меньше обновлений → меньше шансов для RULE VIOLATION.

### Шаг 5: Сделать смещение в loop detector пропорциональным ошибке
**Файл:** `ai/ai_player_loop_prevention.py`
**Действие:** Вместо random offset (-25..25), вычислить смещение на основе разницы между ball_x и paddle_x.
**Логика:** Если мяч приземляется в 792, а платформа в 694, смещение должно быть +98 (направо).

### Шаг 6: Объединить live update и wall check
**Файл:** `ai/strategy/paddle_movement_adaptive.py`
**Действие:** LIVE TARGET UPDATE должен включать проверку стены внутри себя, а не как отдельный блок. Если стена близко — target = позиция после отскока.
**Логика:** Единый механизм обновления без дублирования и конфликтов.

---

## 5. Проверка гипотез

### Гипотеза: RULE VIOLATION BLOCKED — корень зла
- **Проверка:** Убрать блокировку для значительных изменений. Запустить игру.
- **Ожидание:** Платформа будет следовать за мячом до последнего кадра, BALL LOST PREDICTION исчезнет.
- **Метрика:** Количество BALL LOST PREDICTION (должно стать 0).

### Гипотеза: Loop detector не будет срабатывать после исправления #1
- **Проверка:** Запустить 3 игры после Шага 1.
- **Ожидание:** Loop detector ни разу не сработает в течение 3 игр.
- **Метрика:** Количество LOOP DETECTOR WARNING (должно быть 0).

### Гипотеза: Платформа будет сбивать блоки
- **Проверка:** Запустить 5 игр после всех исправлений.
- **Ожидание:** Хотя бы 3 из 5 игр будут выиграны.
- **Метрика:** Winrate > 60%.

---

## 6. Reset обучения ИИ

**Файл настроек обучения:** поищи файл `reset_learning.py` или `learning_progress` в коде.
**Действие:** Найти где хранятся метрики обучения (`performance_metrics` в `ai_player.py`) и сбросить их.

После исправлений RULE VIOLATION, обучение ИИ должно быть сброшено, так как старые данные обучения основаны на сломанном алгоритме позиционирования.

---

## 7. Заключение

Предыдущие исправления (emergency exit, RULE VIOLATION fix в target_tracker) лечили симптомы, а не причину. Реальная причина — RULE VIOLATION BLOCKED, который блокирует легитимные обновления позиции платформы.

План исправлений фокусируется на:
1. Разблокировке легитимных обновлений позиции (Шаг 1-2)
2. Предотвращении ложных срабатываний loop detector (Шаг 3)
3. Улучшении качества смещения при реальных циклах (Шаг 5)
4. Упрощении архитектуры обновления цели (Шаг 6)

После исправлений необходимо сбросить обучение ИИ.
