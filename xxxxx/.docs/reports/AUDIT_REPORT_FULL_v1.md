# АУДИТ ПРОЕКТА Arkanoid AI — КОНСОЛИДИРОВАННЫЙ ОТЧЁТ v4
**Дата:** 2026-05-26  
**Всего проанализировано:** ~90 Python-файлов, ~15000 строк кода, 3 JSON-сессии (19K+36K+5K записей), 12 лог-файлов, settings.json

---

## ТАБЛИЦА СТАТУСА ЗАДАЧ

| # | Краткое название | Приоритет | Статус | Исправлено в |
|---|-----------------|-----------|--------|-------------|
| КР1 | Buffer zone — остановка при ненулевом движении | CRITICAL | ✅ Исправлено | `paddle_movement_adaptive.py:931-1000` |
| КР2 | Dead code: `return` перед дубликатом (адаптив) | CRITICAL | ✅ Исправлено | `paddle_movement_adaptive.py:381-384` |
| КР3 | Dead code: `return` перед дубликатом (валидация) | CRITICAL | ✅ Исправлено | `paddle_movement_validation.py:108-113` |
| КР4 | `_update_loop_tracking` триплицирован | CRITICAL | ✅ Исправлено | `ai_player_movement.py:223-250`, `paddle_movement_validation.py:115-142` |
| КР5 | `learning_system = None` — 25 dead code блоков | CRITICAL | ✅ Исправлено | `ai_player.py:148-150` + `_NullLearningSystem` stub |
| КР6 | `ball_speed` без присваивания | CRITICAL | ✅ Исправлено | `paddle_movement.py:420` |
| КР7 | `final_zone_live_recalc` на каждом кадре для всех расстояний | **CRITICAL** | ✅ Исправлено | `paddle_movement_adaptive.py:618-710` |
| КР8 | Мёртвые константы buffer zone удалены | CRITICAL | ✅ Исправлено | `paddle_movement_adaptive.py:15-22` |
| КР9 | Emergency exit — ложное срабатывание таймера (3с→8с) | **CRITICAL** | ✅ Исправлено | `ai_player_loop_prevention.py:45-46` |
| КР10 | Emergency exit не проверяет cooldown перед срабатыванием | **CRITICAL** | ✅ Исправлено | `ai_player_loop_prevention.py:562-565` |
| КР11 | Emergency exit — ложное срабатывание без подтверждения паттерн-детектора | **CRITICAL** | ✅ Исправлено v5.3 | `ai_player_loop_prevention.py:567-602, 605-685` |
| КР12 | [BALL POSITION FIX] CRITICAL лог — шум в консоли | CRITICAL | ✅ Исправлено | `game_loop_physics_paddle.py:386-389` |
| КР13 | `_handle_fixed_target` не возвращает None при сбросе цели — осцилляция 210↔272px | **CRITICAL** | ✅ Исправлено v5.4 | `paddle_movement_adaptive.py:589-600, 731-742` |
| КР14 | `EMPTY BOUNCE RESET` сбрасывает `target_position_set` как side-effect из `_handle_fixed_target` | **CRITICAL** | ✅ Исправлено v5.5 | `target_calculation.py:77-86` |
| ВЫ1 | `reset_target_position` молча игнорируется | HIGH | ✅ Исправлено v6.0 | `target_tracker.py:170-176`, `paddle_movement_adaptive.py:14` |
| ВЫ2 | `_detect_loop_pattern` вызывается дважды | HIGH | ✅ Исправлено v5.3 | `ai_player_loop_prevention.py:605-685` |
| ВЫ3 | T-1 задержка AI (update ДО physics) | HIGH | ✅ Исправлено v6.0 | `PyGameBall.py:547-566` |
| ВЫ4 | Пропуск расчётов 50-67% кадров | HIGH | ✅ Исправлено v6.0 | `ai_player_state.py:188-202` |
| СР1 | `last_reset_reason` не сбрасывается | MEDIUM | ✅ Исправлено v6.0 | `target_tracker.py:183` |
| СР2 | `max_empty_bounces=1` агрессивно | MEDIUM | ✅ Исправлено v5.5 | `ai_player.py:306` |
| СР3 | Все 8 детекторов зацикливания включены | MEDIUM | ✅ Исправлено v6.0 | `settings.json:10-14` |
| СР4 | `ball_speed` fallback=25 vs real=28 | MEDIUM | ✅ Исправлено v6.0 | `ai_player.py:285-290` |
| НЗ1 | Дублирующийся wall check | LOW | ✅ Исправлено v6.0 | `paddle_movement_adaptive.py:754-807` |
| НЗ2 | `_detect_corridors` при <3 блоков | LOW | ✅ Исправлено v6.0 | `targeting_calculation.py:230` |
| НЗ3 | try/except импорты в PyGameBall | LOW | ✅ Исправлено v6.0 | `PyGameBall.py:78-104` |
| НЗ4 | `loop_detection_counter` не инкрементится | LOW | ✅ Исправлено v6.0 | `ai_player_loop_prevention.py:618-625` |

---

## 🔴 CRITICAL (Блокирующие дефекты)

### КР1. Buffer-zone — остановка при ненулевом движении ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_adaptive.py:963-1028`  
**Статус:** ✅ Буферная зона полностью удалена. Платформа ВСЕГДА движется к цели при `distance > tolerance`.  

**Было:** трёхветочная логика `if d > tolerance+buffer → move / elif d <= tolerance → stop / else → stop`.  
**Стало:** двухветочная `if d <= tolerance → check & stop / else → ALWAYS move`.  

---

### КР2. Dead code в `_set_new_target` ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_adaptive.py:381-384` — удалён дублирующий код после `return`.

---

### КР3. Dead code в `_calculate_smooth_movement` ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_validation.py:108-113` — удалён дубликат блока return.

---

### КР4. `_update_loop_tracking` триплицирован ✅ ИСПРАВЛЕНО
**Файлы:**  
- Удалён: `ai/ai_player_movement.py:223-250`  
- Удалён: `ai/strategy/paddle_movement_validation.py:115-142`  
- Оставлен: `ai/ai_player_loop_prevention.py:793-837` — каноническая версия с именованными константами (`LOOP_POSITION_HISTORY_SIZE`, `LOOP_TRAJECTORY_HISTORY_SIZE`)

**Проблема:** Три реализации с разной логикой усечения:  
- `AIPlayerMovementMixin`: movement=20, position=30, **trajectory=10→[-5:]** (теряет 5 элементов!)  
- `PaddleMovementValidationMixin`: movement=**10→[-20:]** (усекает до 10, хранит 20 — баг!)  
- `AIPlayerLoopPreventionMixin`: movement=20, position=30, trajectory=20 — **единственно корректная**

MRO-конфликт: при вызове из `PaddleMovementStrategy` побеждала `PaddleMovementValidationMixin` (с баговой 10→20). При вызове из `AIPlayer` побеждала `AIPlayerMovementMixin`.

---

### КР5. `learning_system = None` — 25 dead code блоков ✅ ИСПРАВЛЕНО
**Файл:** `ai/ai_player.py:148-150`  
**Суть:** `self.learning_system = None` заменён на `self.learning_system = _NullLearningSystem()`.  
**Заглушка (`_NullLearningSystem`)** реализует 4 метода:
- `apply_user_prompt_rules()` → `{}`
- `get_strategy_recommendation()` → `{}`  
- `predict_success_probability()` → `1.0` (всегда разрешать)
- `get_optimal_position_preference()` → `0.5` (нейтрально)

Все 25+ блоков `if self.learning_system is not None:` теперь проходят (заглушка не None) и возвращают корректные значения по умолчанию. Больше никакого мёртвого кода.

---

### КР6. `ball_speed` без присваивания ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement.py:420`. Удалён.

---

### КР7. `final_zone_live_recalc` на каждом кадре для всех расстояний ✅ ИСПРАВЛЕНО
**Файл:** `ai/strategy/paddle_movement_adaptive.py:618-710`  
**Лог-доказательство:** Сессия `20260526_162433_873.json` — все 103 движения типа `moving_to_fixed_target`, зацикливание между 500↔522 (осцилляция 8-10px).

**Механизм отказа (вторичный, после исправления КР1):**
1. Live target пересчитывается на КАЖДОМ кадре для ВСЕХ расстояний
2. Симуляция полёта мяча (float-математика с `time_to_paddle`) даёт разные результаты каждый кадр из-за округлений
3. Порог обновления 3px слишком мал — target меняется почти каждый кадр
4. Платформа гоняется за постоянно меняющейся целью → осцилляция 500↔522

**Исправление:**
- Live target обновляется ТОЛЬКО когда `in_final_intercept_zone=True` (< 140px от платформы) ИЛИ изменение > 15px
- Порог обновления повышен с 3px до 15px для общего случая
- Мёртвые константы buffer zone удалены (КР8)

---

### КР8. Мёртвые константы buffer zone ✅ ИСПРАВЛЕНО
Удалены: `TIME_STOP_THRESHOLD`, `TIME_BUFFER_IGNORE`, `BUFFER_MULTIPLIER_CRITICAL`, `BUFFER_MULTIPLIER_SPEED_28`, `BUFFER_MULTIPLIER_SPEED_25`, `BUFFER_MULTIPLIER_SPEED_20`, `BUFFER_MULTIPLIER_DEFAULT`.

---

### КР9. Emergency loop exit — ложное срабатывание таймера безопасности (3с→8с) ✅ ИСПРАВЛЕНО (v5.0 + v5.3)
**Файл:** `ai/ai_player_loop_prevention.py:451-452`  
**Лог-доказательство:** Сессия `16:39-37`, line 4637-4640.

**Механизм отказа (v5.0):**
1. `adaptive_timeout = max(3.0, min(15.0, 60/ball_vel_y))` при `ball_vel_y=29` → 2.07 → clamped to 3.0с
2. Таймер срабатывает через 3 секунды без сбитых блоков
3. Однако ball_speed=29 → полёт от платформы до потолка ≈ 0.3с → 10 циклов за 3с
4. Если за 10 циклов мяч ни разу не задел блок (например, летит по коридору) — это НЕ зацикливание, а ошибка прицеливания
5. Emergency exit отправляет платформу в угол (x=80), хотя она уже у левого края (x=91) — движения на 11px, промаха не происходит

**Исправление (v5.0):**
- `LOOP_NO_BRICK_HIT_MIN_TIMEOUT_SEC` увеличен с **3.0 до 8.0** (≈24 цикла на ball_speed=29)
- `LOOP_NO_BRICK_HIT_MAX_TIMEOUT_SEC` увеличен с **15.0 до 20.0**
- Emergency exit срабатывает ТОЛЬКО при `loop_exit_cooldown <= 0` (не чаще 1 раза в 5 секунд)

**Доп. исправление (v5.3):** См. КР11 — таймер больше не срабатывает без подтверждения от паттерн-детекторов.

---

### КР10. Emergency exit не проверяет cooldown перед срабатыванием ✅ ИСПРАВЛЕНО
**Файл:** `ai/ai_player_loop_prevention.py:562-565`

**Механизм отказа:** Emergency exit срабатывал каждые 3 секунды повторно, так как `strategy_change_cooldown` сбрасывался в 120, но проверка `cooldown_active` стояла ПОСЛЕ блока emergency exit (line 604). Emergency exit возвращался по `return` на line 602, не доходя до проверки.

**Исправление:** Добавлена проверка `loop_exit_cooldown > 0` ДО входа в emergency exit. Cooldown увеличен с 120 (2с) до 300 (5с).

---

### КР11. Emergency exit — ложное срабатывание без подтверждения паттерн-детектора ✅ ИСПРАВЛЕНО (v5.3)
**Файл:** `ai/ai_player_loop_prevention.py:567-602, 605-685`  
**Лог-доказательство:** Логи от 17:10 — сообщения `[LOOP DETECTOR] ✅ АКТИВИРОВАН АДАПТИВНЫЙ ТАЙМЕР БЕЗОПАСНОСТИ!` и `[EMERGENCY LOOP EXIT] ПРИНУДИТЕЛЬНЫЙ ПРОМАХ: 680px` появляются, но промаха не происходит.

**Механизм отказа:**
1. `_detect_loop_pattern()` вызывал `_check_no_brick_hit_timeout()` как ПЕРВУЮ проверку (line 575)
2. Если таймер срабатывал — метод возвращал `True` НЕМЕДЛЕННО, не проверяя ни один реальный паттерн (осцилляции, траектории и т.д.)
3. `_change_strategy_if_looping()` использовал этот `True` для входа в блок emergency exit
4. Второй вызов `_check_no_brick_hit_timeout()` в строке 647 также срабатывал → emergency exit активировался
5. **Результат:** Emergency exit срабатывал от таймера ВООБЩЕ БЕЗ ПРОВЕРКИ ПАТТЕРНОВ — достаточно было 8 секунд без сбитых блоков

**Почему таймер срабатывал ложно:**
- При T-1 задержке (ВЫ3) `remaining_bricks` в `current_game_state` может не обновляться синхронно со сбитием блоков
- При скорости мяча 28px/кадр и малом Y-векторе (7.5px/кадр) мяч летит почти горизонтально — таймаут adaptive_timeout=60/7.5=8с
- Блоки могут сбиваться, но таймер не сбрасывается, если `last_brick_count` не изменился между кадрами

**Исправление v5.3:**
1. `_check_no_brick_hit_timeout()` **УДАЛЁН** из `_detect_loop_pattern()` — теперь этот метод проверяет ТОЛЬКО реальные паттерны
2. `_check_no_brick_hit_timeout()` вызывается один раз в `_change_strategy_if_looping()` и используется ТОЛЬКО как **подтверждение** для emergency exit
3. Emergency exit теперь требует **ДВА условия**: `_detect_loop_pattern() == True` (реальный паттерн) И `_check_no_brick_hit_timeout() == True` (подтверждение таймера)
4. Если таймер сработал без паттерна — логируется WARNING, таймер сбрасывается, emergency exit НЕ активируется
5. Уровень логирования таймера понижен с CRITICAL до DEBUG (шум в консоли)

**Эффект:** Emergency exit больше не срабатывает от одного только таймера. Требуется реальный паттерн зацикливания (осцилляция, повторяющиеся движения, вертикальная траектория).

---

### КР12. [BALL POSITION FIX] CRITICAL лог в консоли ✅ ИСПРАВЛЕНО
**Файл:** `game/game_loop_physics_paddle.py:386-389`

**Проблема:** При каждом туннелировании мяча через платформу в лог писалась CRITICAL-строка `[BALL POSITION FIX] Мяч вытолкнут наверх платформы!`. Это НЕ критическая ситуация — коррекция позиции штатная операция.

**Исправление:** CRITICAL-логирование удалено. Коррекция позиции сохраняется.

---

### КР14. `EMPTY BOUNCE RESET` сбрасывает `target_position_set` как side-effect — осцилляция 277↔345px ✅ ИСПРАВЛЕНО (v5.5)
**Файл:** `ai/targeting/target_calculation.py:77-86`, `ai/strategy/paddle_movement_adaptive.py:667, 826`  
**Лог-доказательство:** `ai_player_6.log` — каждый кадр: `EMPTY BOUNCE RESET` → target сброшен → `_set_new_target` → новая цель → осцилляция.

**Механизм отказа:**

1. `_handle_fixed_target` вызывается с `target_set=True` и локально сохраняет `current_target=277`
2. ВНУТРИ `_handle_fixed_target` вызывается `get_optimal_paddle_position()` (строка 667 для brick offset, строка 826 для dynamic correction)
3. `get_optimal_paddle_position()` → `_calculate_target_position()` → `calculate_target_position()` в `target_calculation.py`
4. В `calculate_target_position()` проверка: `consecutive_empty_bounces (1) >= max_empty_bounces (1)` → **TRUE**
5. **Side-effect**: `self.separation_zone_tracker.target_position_set = False` — текущая цель РАЗРУШЕНА
6. `_handle_fixed_target` заканчивает работу с локальным `current_target=277` → возвращает movement (кадр отрабатывает нормально)
7. **Следующий кадр**: `target_set=False` → `_handle_fixed_target` возвращает None (мой fix v5.4!)
8. `_set_new_target` запускается → `calculate_target_position()` → снова `EMPTY BOUNCE RESET` → устанавливает НОВУЮ цель (345)
9. Внутри `_handle_fixed_target` → `get_optimal_paddle_position()` → снова сбрасывает `target_set`
10. **Бесконечный цикл**: 277 → 345 → 277 → 345 → ... (осцилляция 68px)

**Почему `consecutive_empty_bounces` всегда ≥ 1:**
- `max_empty_bounces = 1` (настройка СР2) — достаточно ОДНОГО пустого отбития
- После первого же пустого отбития `consecutive_empty_bounces = 1`
- Каждый следующий кадр: `1 >= 1` → TRUE → RESET
- Пока не сбит блок (`brick_collisions.py:85` сбрасывает счётчик в 0)

**Исправление v5.5:**

1. **Удалён сброс `target_position_set` из `calculate_target_position()`:**
   - Строки `target_position_set = False` и `target_position = None` удалены
   - `precision_priority = True` остаётся (переключает режим прицеливания)
   - Сброс цели теперь происходит ТОЛЬКО в `reset_target_position()` или `set_target_position()`
   - `_handle_fixed_target` больше не теряет цель как side-effect

2. **`max_empty_bounces` увеличен с 1 до 3:**
   - Одно пустое отбитие — это нормальная ситуация (мяч отскочил в коридор)
   - Режим точности включается только после 3 последовательных пустых отбитий

**Эффект:** `get_optimal_paddle_position()` можно безопасно вызывать из любого места, не опасаясь разрушения текущей цели. Платформа продолжает движение к текущей цели, пока `_set_new_target` явно не установит новую.

---

### КР13. `_handle_fixed_target` не возвращает None при сбросе цели — осцилляция 210↔272px ✅ ИСПРАВЛЕНО (v5.4)
**Файл:** `ai/strategy/paddle_movement_adaptive.py:589-600, 731-742`  
**Лог-доказательство:** `ai_player_4.log` — 1,374 сообщения `[FIXED TARGET]` за 43 секунды, 644 `[LIVE TARGET]`. Платформа постоянно переключается между 210px и 272px. Все движения типа `moving_to_fixed_target` с `confidence=1.0`. Emergency exit НЕ срабатывает, 11 детекторов молчат.

**Механизм отказа:**

1. **Ловушка №1 — `current_target is None` → continue вместо return:**
   - `target_tracker.reset_target_position()` вызывается при отскоке от стены/блока (wall proximity check, brick bounce, ceiling bounce)
   - После сброса `is_target_set()` = False → `_handle_fixed_target` ДОЛЖЕН вернуть None
   - Но на строках 589-594 стояло `# ❗ НЕ возвращаемся None!` — код продолжал выполнение
   - `_handle_fixed_target` всегда возвращал non-None → `paddle_movement.py:301-305` НИКОГДА не доходил до `_set_new_target`
   - Платформа навсегда застревала в `_handle_fixed_target`, не имея актуальной цели

2. **Ловушка №2 — "direct_prediction" перезаписывает цель на каждом кадре:**
   - На строках 730-742 стоял блок: если `abs(current_target - predicted_landing_x) > 50` → перезаписать цель
   - `predicted_landing_x` вычисляется через симуляцию траектории с `time_to_paddle = (paddle_y - ball_y) / ball_vel_y`
   - Каждый кадр `ball_y` меняется → `time_to_paddle` меняется → симуляция даёт ДРУГОЙ результат
   - Разница часто превышает 50px → цель перезаписывается каждый кадр
   - Платформа дёргается между 210px (старая цель) и 272px (новая симуляция) — визуально выглядит как зависание

3. **Результат:** Платформа постоянно в `_handle_fixed_target`, цель меняется каждый кадр, платформа осциллирует между 2-3 позициями, блоки не сбиваются. 11 loop-детекторов не могут исправить ситуацию, потому что это НЕ зацикливание — это стабильная ошибка архитектуры.

**Исправление v5.4:**

1. **`current_target is None` → return None (кроме финальной зоны):**
   ```python
   if current_target is None:
       if not in_final_intercept_zone or ball_vel_y <= 0:
           return None  # ← РАНЬШЕ ЗДЕСЬ БЫЛО "НЕ ВОЗВРАЩАЕМСЯ"
   ```
   - Исключение: мяч уже в финальной зоне перехвата (< 140px от платформы) — там нужен live target
   - Во всех остальных случаях `_handle_fixed_target` возвращает None → `_set_new_target` получает управление и устанавливает корректную цель

2. **Удалён блок "direct_prediction":**
   - Код, перезаписывающий цель при отклонении > 50px, полностью удалён
   - Цель теперь меняется ТОЛЬКО через `final_zone_live_recalc` (когда мяч близко к платформе)
   - Для обновления цели при смене траектории используется `_set_new_target` (после возврата None)

**Эффект:**
- Платформа выходит из `_handle_fixed_target` при сбросе цели
- `_set_new_target` устанавливает новую корректную цель при каждой смене траектории
- Цель НЕ меняется каждый кадр — платформа движется плавно к одной точке
- В финальной зоне (< 140px) live target продолжает работать для последнемоментной коррекции

---

## 🟠 HIGH (Существенные дефекты)

### ВЫ1. `reset_target_position()` в `target_tracker.py:170-176` может молча игнорировать сброс ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `ai/strategy/target_tracker.py:170-176`
```python
if hasattr(self.separation_zone_tracker, "target_reset_frame"):
    ms_since_last_reset = current_frame - self.separation_zone_tracker.target_reset_frame
    if ms_since_last_reset < self.separation_zone_tracker.MIN_RESET_INTERVAL:
        return  # ← МОЛЧАЛИВЫЙ ИГНОР БЕЗ ЛОГИРОВАНИЯ!
```

Когда код вызывает `reset_target_position()` после wall bounce, reset может быть проигнорирован если прошло <150ms. При этом:
- `_handle_fixed_target` возвращает None (после wall check)
- `_set_new_target` проверяет `is_target_set()` — True (reset не сработал!)
- `_set_new_target` не может установить новую цель
- Платформа застревает

**Исправление (v6.0):**
- `MIN_RESET_INTERVAL` снижен с 150 до 50ms (`paddle_movement_adaptive.py:14`)
- Добавлено DEBUG-логирование при игнорировании сброса: `[TARGET RESET IGNORED] Сброс отклонён: прошло {ms}ms < 50ms`

---

### ВЫ2. `_change_strategy_if_looping` вызывает `_check_no_brick_hit_timeout` дважды за вызов ✅ ИСПРАВЛЕНО (v5.3)

**Файл:** `ai/ai_player_loop_prevention.py:543-685`

**Механизм отказа (до v5.3):**
1. `_detect_loop_pattern()` (line 575) вызывал `_check_no_brick_hit_timeout()` как первую проверку — ПЕРВЫЙ вызов
2. `_change_strategy_if_looping()` (line 647) вызывал `_check_no_brick_hit_timeout()` повторно — ВТОРОЙ вызов
3. Флаг `_no_brick_timeout_detected` синхронизирован между двумя вызовами, что приводило к:
   - Двойному логированию `[LOOP DETECTOR]` в консоль (один раз из _detect_loop_pattern, один раз из _change_strategy_if_looping)
   - Двойному логированию `[EMERGENCY LOOP EXIT]` при срабатывании emergency exit
   - Сбросу `_no_brick_timeout_detected` в `False` после первого emergency exit, что позволяло второму вызову тоже сработать

**Исправление v5.3:**
- `_check_no_brick_hit_timeout()` полностью удалён из `_detect_loop_pattern()`
- Вызывается ОДИН раз в `_change_strategy_if_looping()`, сразу после `_detect_loop_pattern()`
- `_no_brick_timeout_detected` управляется только из одного места → дублирование логирования устранено

---

### ВЫ3. `update_ai_logic` вызывается ДО `process_ball_physics_and_collisions` ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `game/PyGameBall.py:547-566`

AI видел мяч **на позиции T-1**. На скорости 28px/кадр задержка в 1 кадр = 28px ошибки.

**Исправление (v6.0):**
- `update_ai_logic` перенесён ПОСЛЕ `process_ball_physics_and_collisions` (строка 547)
- `process_paddle_control` остался снаружи `if game_started:` (строка 580), всегда выполняется
- AI теперь получает актуальную позицию мяча текущего кадра

---

### ВЫ4. `_should_skip_calculation` пропускает расчёты в 50-67% кадров ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `ai/ai_player_state.py:188-202`

**Исправление (v6.0):**
- Добавлен early return в начале `_should_skip_calculation`:
  ```python
  ball_speed = abs(ball_vel_x) + abs(ball_vel_y)
  if ball_speed > 20:
      self._calculation_skip_counter = 0
      return False
  ```
- При ball_speed > 20 (training speed = 28) адаптивное пропускание полностью отключается — расчёт траектории на каждом кадре
- Счётчик сбрасывается в 0, чтобы при замедлении мяча возобновить пропускание с чистого состояния

---

## 🟡 MEDIUM (Значимые дефекты)

### СР1. `last_reset_reason` устанавливается только в `wall_proximity` — не сбрасывается ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `ai/strategy/target_tracker.py:183`

Устанавливается в `paddle_movement_adaptive.py` (строки 468, 491, 779, 804).

**Исправление (v6.0):**
- Добавлен `self.separation_zone_tracker.last_reset_reason = None` в `reset_target_position()`

---

### СР2. `max_empty_bounces = 1` — пустые отбития не допускаются

**Файл:** `ai/ai_player.py:287` — `"max_empty_bounces": 1`

**Путь решения:** Установить `max_empty_bounces = 3`.

---

### СР3. Все 8 детекторов зацикливания включены — создают шум, не решая проблему ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `game/settings.json`

**Исправление (v6.0):**
- Отключены 5 избыточных/шумных детекторов (перекрываются с основными):
  - `loop_detector_corner_oscillator` → `false`
  - `loop_detector_vertical_trajectories` → `false`
  - `loop_detector_ceiling_bounces` → `false`
  - `loop_detector_y_position_loop` → `false`
  - `loop_detector_vertical_bounce_loop` → `false`
- Оставлены активными: `big_swing`, `movement_pattern`, `small_oscillations`, `paddle_oscillation`, `no_brick_hit_timeout`

---

### СР4. Противоречие: `ball_speed=28` в settings.json, но `initial_ball_speed=25` в fallback ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `ai/ai_player.py:285-290`

**Исправление (v6.0):**
- `initial_ball_speed = 28` — fallback синхронизирован со значением `settings.json`
- Импорт `BALL_SPEED_DEFAULT` из `game_config` остаётся приоритетным (значение = 5 для начальной скорости)

---

## 🟢 LOW (Малозначимые дефекты)

### НЗ1. Дублирующийся wall check в `_handle_fixed_target` ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `ai/strategy/paddle_movement_adaptive.py:754-807`

**Исправление (v6.0):**
- Удалён дублирующийся блок проверки стен во втором wall check (THRESHOLD=3)
- Первый wall check (THRESHOLD=3.5, строка 447) строго шире и обрабатывает все случаи
- `update_saved_velocity` вынесен из `else` и вызывается для всех source

---

### НЗ2. `_detect_corridors` требует `len(bricks) < 3` для early return ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `ai/targeting/targeting_calculation.py:230`

**Исправление (v6.0):**
- Порог снижен с `len(bricks) < 3` до `len(bricks) < 2`
- Коридор может существовать и при 2 блоках, если они далеко друг от друга

---

### НЗ3. Импорты с try/except в `PyGameBall.py` — скрывают ошибки ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `game/PyGameBall.py:78-104`

**Исправление (v6.0):**
- Все try/except блоки импортов заменены на прямые `from game.xxx import ...`
- Ошибки импорта теперь не замалчиваются, а выбрасываются немедленно с понятным traceback

---

### НЗ4. `game_state.container.AIState.loop_detection_counter` никогда не инкрементится ✅ ИСПРАВЛЕНО (v6.0)

**Файл:** `ai/ai_player_loop_prevention.py:618-625`

**Исправление (v6.0):**
- Добавлен `game_state.physics.loop_detection_counter += 1` в `_change_strategy_if_looping()` при обнаружении паттерна зацикливания

---

## 📊 ИТОГОВАЯ ПРИОРИТИЗАЦИЯ

| # | Дефект | Файл:строка | Тип | Приоритет |
|---|--------|-------------|-----|-----------|
| 1 | Buffer zone > distance → остановка при ненулевом движении | `paddle_movement_adaptive.py:963-1028` | Логика | **CRITICAL** |
| 2 | Dead code: return перед дубликатом | `paddle_movement_adaptive.py:381-384` | Мёртвый код | CRITICAL |
| 3 | Dead code: return перед дубликатом | `paddle_movement_validation.py:100-113` | Мёртвый код | CRITICAL |
| 4 | `_update_loop_tracking` триплицирован | 3 файла | Дублирование | CRITICAL |
| 5 | `learning_system = None` → 25 dead code blocks | 5 файлов | Мёртвый код | CRITICAL |
| 6 | `ball_speed` без присваивания | `paddle_movement.py:420` | Мёртвый код | CRITICAL |
| 7 | `reset_target_position` молча игнорируется | `target_tracker.py:170-176` | Логика | **HIGH** |
| 8 | `_check_no_brick_hit_timeout` вызывается дважды | `ai_player_loop_prevention.py:543-685` | Логика | ✅ HIGH |
| 9 | T-1 задержка AI (update ДО physics) | `PyGameBall.py:496 vs 527` | Архитектура | HIGH |
| 10 | Пропуск расчётов 50-67% кадров | `ai_player_state.py:177-222` | Производительность | HIGH |
| 11 | Emergency exit — ложное срабатывание без подтверждения | `ai_player_loop_prevention.py:567-685` | Логика | **CRITICAL** |
| 12 | [BALL POSITION FIX] CRITICAL лог | `game_loop_physics_paddle.py:386-389` | Логирование | CRITICAL |
| 13 | `_handle_fixed_target` не возвращает None + direct_prediction осцилляция | `paddle_movement_adaptive.py:589-600, 731-742` | Логика | **CRITICAL** |
| 14 | EMPTY BOUNCE RESET сбрасывает target_set как side-effect → осцилляция 277↔345 | `target_calculation.py:77-86, paddle_movement_adaptive.py:667,826` | Логика | **CRITICAL** |
| 13 | `last_reset_reason` не сбрасывается | `paddle_movement_adaptive.py` | Логика | MEDIUM |
| 15 | `max_empty_bounces=1` агрессивно (исправлено 1→3) | `ai_player.py:306` | Настройка | MEDIUM ✅ |
| 15 | Все 8 детекторов зацикливания включены | `settings.json` | Настройка | MEDIUM |
| 16 | `ball_speed` fallback=25 vs real=28 | `ai_player.py:271` | Настройка | MEDIUM |
| 17 | Дублирующийся wall check | `paddle_movement_adaptive.py:459,781` | Дублирование | LOW |
| 18 | `_detect_corridors` при <3 блоков | `targeting_calculation.py:230` | Производительность | LOW |
| 19 | try/except импорты в PyGameBall | `PyGameBall.py:79-162` | Архитектура | LOW |

---

## 💡 ГИПОТЕЗЫ ПОВЕДЕНИЯ

| # | Гипотеза | Статус |
|---|----------|--------|
| H1 | Платформа зависает НЕ из-за loop detector, а из-за buffer zone при movement=0 когда нужно движение в другую сторону | ✅ ПОДТВЕРЖДЕНО логами |
| H2 | `reset_target_position` молча игнорируется через `MIN_RESET_INTERVAL`, оставляя `is_target_set=True` | ✅ ПОДТВЕРЖДЕНО кодом |
| H3 | Emergency exit срабатывает, платформа едет в угол, но НЕ возвращается (флаг очищается при movement=0) | ✅ ПОДТВЕРЖДЕНО кодом |
| H4 | Emergency exit срабатывает ложно из-за таймера `_check_no_brick_hit_timeout`, который вызывается ПЕРВЫМ в `_detect_loop_pattern` и возвращает True ДО проверки реальных паттернов | ✅ ПОДТВЕРЖДЕНО кодом — исправлено в v5.3 |
| H5 | Платформа "зависает" (осциллирует 277↔345) из-за side-effect `EMPTY BOUNCE RESET → target_set=False`, который срабатывает ВНУТРИ `_handle_fixed_target` через `get_optimal_paddle_position` | ✅ ПОДТВЕРЖДЕНО логами — исправлено в v5.5 |

---

## 🛠 ПЛАН ИСПРАВЛЕНИЙ

### ✅ Шаг 1 (CRITICAL): Убрать buffer_zone → ИСПОЛНЕНО
В `_handle_fixed_target`, lines 963-1028, изменить логику: если `distance_to_target > 3px` → **двигаться к цели** независимо от buffer_zone. Убрать условие "в буферной зоне, останавливаемся".

### ✅ Шаг 2 (CRITICAL): Emergency exit требует подтверждения от паттерн-детектора → ИСПОЛНЕНО (v5.3)
`_check_no_brick_hit_timeout` удалён из `_detect_loop_pattern`. Emergency exit требует ОДНОВРЕМЕННО: реальный паттерн зацикливания И таймаут без сбитых блоков.

### ✅ Шаг 3 (CRITICAL): Убрать CRITICAL лог [BALL POSITION FIX] → ИСПОЛНЕНО
Удалён `debug_logger.critical(...)` в `game_loop_physics_paddle.py:386-389`.

### ✅ Шаг 4 (CRITICAL): _handle_fixed_target возвращает None при сбросе цели + удалён direct_prediction → ИСПОЛНЕНО (v5.4)
Изменена логика `_handle_fixed_target` (paddle_movement_adaptive.py):
1. При `current_target is None` возвращает None, если мяч НЕ в финальной зоне перехвата
2. Удалён блок "direct_prediction", перезаписывающий цель на каждом кадре
3. Цель меняется ТОЛЬКО через `final_zone_live_recalc` (мяч < 140px от платформы)

### ✅ Шаг 5 (CRITICAL): EMPTY BOUNCE RESET не сбрасывает target_set как side-effect → ИСПОЛНЕНО (v5.5)
Изменена логика `target_calculation.py`:
1. Удалён `target_position_set = False / target_position = None` из блока EMPTY BOUNCE RESET
2. Сброс цели происходит ТОЛЬКО в `reset_target_position()` или `set_target_position()`
3. `get_optimal_paddle_position()` можно вызывать из любого места без side-effect

### ✅ Шаг 6 (MEDIUM): max_empty_bounces увеличен с 1 до 3 → ИСПОЛНЕНО (v5.5)
Изменён `ai_player.py:306` — `max_empty_bounces` увеличен с 1 до 3.

### ✅ Шаг 7 (HIGH): Убрать блокировку reset_target_position → ИСПОЛНЕНО (v6.0)
`MIN_RESET_INTERVAL` уменьшен с 150 до 50ms. Добавлено DEBUG-логирование при игнорировании сброса.

### ✅ Шаг 8 (HIGH): Исправить T-1 задержку → ИСПОЛНЕНО (v6.0)
`update_ai_logic` перенесён ПОСЛЕ `process_ball_physics_and_collisions` в `PyGameBall.py`.

### ✅ Шаг 9 (HIGH): Отключить адаптивное пропускание расчётов при ball_speed > 20 → ИСПОЛНЕНО (v6.0)
Добавлен early return `ball_speed > 20 → return False` в `_should_skip_calculation()`.

### ✅ Шаг 10 (MEDIUM): Сбрасывать last_reset_reason в reset_target_position → ИСПОЛНЕНО (v6.0)
Добавлен `last_reset_reason = None` в `reset_target_position()`.

### ✅ Шаг 11 (MEDIUM): Отключить избыточные детекторы зацикливания → ИСПОЛНЕНО (v6.0)
Отключены 5 шумных детекторов в `settings.json` (corner_oscillator, vertical_trajectories, ceiling_bounces, y_position_loop, vertical_bounce_loop).

### ✅ Шаг 12 (MEDIUM): Синхронизировать ball_speed fallback → ИСПОЛНЕНО (v6.0)
Fallback изменён с 25 на 28 в `ai_player.py:285`.

### ✅ Шаг 13 (LOW): loop_detection_counter инкремент → ИСПОЛНЕНО (v6.0)
Добавлен инкремент счётчика в `_change_strategy_if_looping()` при обнаружении паттерна зацикливания.

### ✅ Шаг 14 (LOW): Удалить дублирующийся wall check → ИСПОЛНЕНО (v6.0)
Удалён второй блок проверки стен в `_handle_fixed_target` (дублирует первый с более строгим порогом).

### ✅ Шаг 15 (LOW): Исправить early return в _detect_corridors → ИСПОЛНЕНО (v6.0)
Порог снижен с `len(bricks) < 3` до `len(bricks) < 2`.

### ✅ Шаг 16 (LOW): Убрать try/except из импортов PyGameBall → ИСПОЛНЕНО (v6.0)
Все try/except блоки импортов заменены на прямые `from game.xxx import ...`.
