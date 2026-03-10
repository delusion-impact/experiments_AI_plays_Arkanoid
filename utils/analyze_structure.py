"""
Скрипт для анализа структуры Python файлов проекта.
Определяет функции в каждом файле и рекомендует способы разбиения.
"""
import os
import re
from pathlib import Path

def analyze_file(filepath):
    """Анализирует файл и возвращает информацию о функциях."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        return None
    
    funcs = []
    classes = []
    
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith('def '):
            # Extract function name
            match = re.match(r'def (\w+)', stripped)
            if match:
                funcs.append((match.group(1), i+1))
        elif stripped.startswith('class '):
            # Extract class name
            match = re.match(r'class (\w+)', stripped)
            if match:
                classes.append((match.group(1), i+1))
    
    return {
        'lines': len(lines),
        'functions': funcs,
        'classes': classes
    }

def main():
    # Files to analyze (only > 200 lines based on previous analysis)
    base = Path('.')
    
    # Get all Python files excluding venv
    all_files = []
    for root, dirs, files in os.walk('.'):
        # Skip venv and other non-project directories
        dirs[:] = [d for d in dirs if d not in ['.venv', '__pycache__', '.git', 'docs', 'resources']]
        for f in files:
            if f.endswith('.py'):
                full_path = os.path.join(root, f)
                all_files.append(full_path)
    
    # Analyze each file
    results = []
    for filepath in all_files:
        info = analyze_file(filepath)
        if info and info['lines'] > 200:
            results.append((filepath, info))
    
    # Sort by lines descending
    results.sort(key=lambda x: x[1]['lines'], reverse=True)
    
    # Print analysis
    print("=" * 80)
    print("FILES WITH MORE THAN 200 LINES - ANALYSIS AND RECOMMENDATIONS")
    print("=" * 80)
    
    for filepath, info in results:
        print(f"\n[FILE] {filepath} ({info['lines']} lines)")
        print("-" * 60)
        
        # Classes
        if info['classes']:
            print("  Classes:")
            for cls, line in info['classes']:
                print(f"    class {cls} (line {line})")
        
        # Functions
        if info['functions']:
            print("  Functions:")
            for fn, line in info['functions'][:20]:
                print(f"    def {fn}() (line {line})")
            if len(info['functions']) > 20:
                print(f"    ... and {len(info['functions'])-20} more functions")
        
        # Recommendations
        if info['lines'] > 1000:
            print("  [WARNING] RECOMMENDATION: Split into 4+ parts")
        elif info['lines'] > 600:
            print("  [WARNING] RECOMMENDATION: Split into 3 parts")
        elif info['lines'] > 400:
            print("  [WARNING] RECOMMENDATION: Split into 2 parts")
        else:
            print("  [OK] Size is within normal range")

if __name__ == '__main__':
    main()
