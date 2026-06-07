import os
import platform
import shutil
import subprocess
import sys


def run(cmd: list[str], cwd: str | None = None) -> int:
    result = subprocess.run(cmd, cwd=cwd, shell=platform.system() == "Windows")
    return result.returncode


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(root)

    print("=" * 40)
    print("Сборка Arkanoid в EXE файл")
    print("=" * 40)
    print()

    # Шаг 0: проверка PyInstaller
    print("[ШАГ 0/4] Проверка PyInstaller...")
    r = run([sys.executable, "-m", "pip", "show", "pyinstaller"])
    if r != 0:
        print("[ШАГ 0/4] Установка PyInstaller...")
        r = run([sys.executable, "-m", "pip", "install", "pyinstaller"])
        if r != 0:
            print("[ОШИБКА] Не удалось установить PyInstaller")
            input("Нажмите Enter для выхода...")
            sys.exit(1)
        print("PyInstaller установлен.")
    else:
        print("PyInstaller уже установлен.")
    print()

    # Шаг 1: очистка
    print("[ШАГ 1/4] Очистка предыдущих сборок...")
    for d in ("build", "dist"):
        if os.path.isdir(d):
            shutil.rmtree(d)
    print("Готово!")
    print()

    spec_path = os.path.join(root, "Arkanoid.spec")

    # Шаг 2: создание spec-файла
    if not os.path.exists(spec_path):
        print("[ШАГ 2/4] Создание spec-файла Arkanoid.spec...")
        r = run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--name",
                "Arkanoid",
                "--onefile",
                "--windowed",
                "--icon",
                os.path.join(".resources", "icon.ico"),
                "--add-data",
                f".resources{os.pathsep}.resources",
                "--add-data",
                f"ai{os.pathsep}ai",
                "--add-data",
                f"game/settings.json{os.pathsep}.",
                "--hidden-import",
                "pygame",
                "--hidden-import",
                "numpy",
                "--hidden-import",
                "sklearn",
                "--hidden-import",
                "sklearn.cluster",
                "--hidden-import",
                "sklearn.ensemble",
                "--hidden-import",
                "sklearn.model_selection",
                "--hidden-import",
                "sklearn.metrics",
                "--hidden-import",
                "PIL",
                "--hidden-import",
                "pyglet",
                "--hidden-import",
                "ai.trajectory.trajectory_prediction",
                "--hidden-import",
                "ai.trajectory.ball_simulation",
                "--hidden-import",
                "ai.trajectory.trajectory_cache",
                "--hidden-import",
                "ai.trajectory.trajectory_evaluation",
                "--hidden-import",
                "ai.learning.learning_core",
                "--hidden-import",
                "ai.performance.logging_core",
                "--hidden-import",
                "ai.performance.logging_analytics",
                "--hidden-import",
                "ai.metrics.reaction_metrics",
                "--hidden-import",
                "ai.metrics.performance_metrics",
                "--hidden-import",
                "ai.positioning.position_optimizer",
                "--hidden-import",
                "ai.strategy.zone_handler",
                "--hidden-import",
                "ai.targeting.target_selector",
                "--hidden-import",
                "ai.targeting.position_calculator",
                os.path.join("game", "PyGameBall.py"),
            ]
        )
        if r != 0:
            print()
            print("[ОШИБКА] Не удалось создать spec-файл!")
            input("Нажмите Enter для выхода...")
            sys.exit(1)
        for d in ("build", "dist"):
            if os.path.isdir(d):
                shutil.rmtree(d)
        print(f"Spec-файл создан: Arkanoid.spec")
    else:
        print("[ШАГ 2/4] Spec-файл уже существует, пропускаем.")
    print()

    # Шаг 3: сборка
    print("[ШАГ 3/4] Сборка exe файла...")
    print("Это может занять несколько минут...")
    print()
    r = run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "Arkanoid.spec",
            "--clean",
            "--noconfirm",
        ]
    )
    if r != 0:
        print()
        print("[ОШИБКА] Сборка не удалась!")
        print("Проверьте сообщения об ошибках выше.")
        input("Нажмите Enter для выхода...")
        sys.exit(1)
    print()

    # Шаг 4: проверка результата
    exe_path = os.path.join(
        root,
        "dist",
        "Arkanoid.exe" if platform.system() == "Windows" else "Arkanoid",
    )
    print("[ШАГ 4/4] Проверка результата...")
    if os.path.exists(exe_path):
        size = os.path.getsize(exe_path)
        print()
        print("=" * 40)
        print("[УСПЕХ] Сборка завершена успешно!")
        print("=" * 40)
        print()
        print(f"EXE файл находится в: {exe_path}")
        print(f"Размер файла: {size / 1024 / 1024:.1f} MB")
        print()
        print("Вы можете запустить игру двойным кликом по файлу.")
        print()
    else:
        print()
        print("[ОШИБКА] EXE файл не найден в папке dist!")
        input("Нажмите Enter для выхода...")
        sys.exit(1)

    print("Нажмите Enter для выхода...")
    try:
        input()
    except EOFError:
        pass


if __name__ == "__main__":
    main()
