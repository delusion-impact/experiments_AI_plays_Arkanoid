# Быстрый старт: Многопоточный режим

## Многопоточность включена по умолчанию!

**Многопоточный режим включен по умолчанию** для лучшей производительности.
Просто запустите игру обычным способом:
```bash
python game/PyGameBall.py
```

Настройка в `game/game_utils.py:create_ai_player()`:
```python
USE_ASYNC_TRAJECTORY = os.getenv("AI_USE_ASYNC_TRAJECTORY", "true").lower() == "true"
ASYNC_MAX_WORKERS = int(os.getenv("AI_ASYNC_MAX_WORKERS", "2"))
```

---

## Дополнительные скрипты (опционально)

### Windows
```bash
utils\run_with_multithreading.bat
```

### Linux/Mac
```bash
chmod +x utils/run_with_multithreading.sh
./utils/run_with_multithreading.sh
```

---

## Ручная настройка

### Вариант 1: Через переменные окружения

**Windows (PowerShell):**
```powershell
$env:AI_USE_ASYNC_TRAJECTORY="true"
$env:AI_ASYNC_MAX_WORKERS="2"
python game/PyGameBall.py
```

**Windows (CMD):**
```cmd
set AI_USE_ASYNC_TRAJECTORY=true
set AI_ASYNC_MAX_WORKERS=2
python game/PyGameBall.py
```

**Linux/Mac:**
```bash
AI_USE_ASYNC_TRAJECTORY=true AI_ASYNC_MAX_WORKERS=2 python game/PyGameBall.py
```

### Вариант 2: Использовать `create_ai_player()` из `game/game_utils.py`

```python
from game.game_utils import create_ai_player

ai_player = create_ai_player(SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True)
# Многопоточность настраивается автоматически
```

### Отключение многопоточности

```bash
# Windows
set AI_USE_ASYNC_TRAJECTORY=false
python game/PyGameBall.py

# Linux/Mac
AI_USE_ASYNC_TRAJECTORY=false python game/PyGameBall.py
```

Или создайте AIPlayer напрямую:
```python
ai_player = AIPlayer(
    SCREEN_WIDTH, SCREEN_HEIGHT, debug_mode=True,
    use_async_trajectory=False
)
```

---

## Рекомендации по количеству потоков

- **1 поток**: Минимальная нагрузка
- **2 потока** (по умолчанию): Оптимальный баланс
- **3-4 потока**: Для мощных систем
- **>4 потока**: Обычно избыточно

---

## Проверка работы

После запуска проверьте:
1. Игра работает плавно без задержек
2. В диспетчере задач видно использование нескольких ядер CPU
3. Нет ошибок в логах

---

## Отключение многопоточности

Чтобы отключить многопоточность (если возникают проблемы):
- Установите `AI_USE_ASYNC_TRAJECTORY=false`
- Или передайте `use_async_trajectory=False` при создании AIPlayer

---

## Подробная документация

См. `MULTITHREADING_GUIDE.md` для полной документации.
