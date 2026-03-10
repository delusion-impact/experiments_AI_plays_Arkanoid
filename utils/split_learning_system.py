"""
Скрипт для разбиения ai/learning_system.py на модули.
"""
import re
import os

def read_file_lines(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        return f.readlines()

def get_class_and_functions(lines):
    """Находит класс и его методы."""
    classes = []
    current_class = None
    
    for i, line in enumerate(lines):
        if line.strip().startswith('class '):
            match = re.match(r'class (\w+)', line.strip())
            if match:
                current_class = {
                    'name': match.group(1),
                    'start': i,
                    'methods': []
                }
                classes.append(current_class)
        elif current_class and line.strip().startswith('def '):
            match = re.match(r'def (\w+)', line.strip())
            if match and not line.strip().startswith('def _'):
                current_class['methods'].append({
                    'name': match.group(1),
                    'start': i
                })
    
    # Определяем конец каждого метода
    for cls in classes:
        for j, method in enumerate(cls['methods']):
            if j + 1 < len(cls['methods']):
                method['end'] = cls['methods'][j + 1]['start']
            else:
                method['end'] = len(lines)
    
    return classes

def split_learning_system():
    source_file = 'ai/learning_system.py'
    output_dir = 'ai/learning'
    os.makedirs(output_dir, exist_ok=True)
    
    lines = read_file_lines(source_file)
    classes = get_class_and_functions(lines)
    
    if not classes:
        print("No class found!")
        return
    
    cls = classes[0]
    methods = cls['methods']
    
    # Группировка методов
    core_methods = []
    analysis_methods = []
    interface_methods = []
    
    core_names = ['__init__', 'update_strategy', '_reinforce_successful_strategy', 
                  '_penalize_failed_strategy', '_determine_strategy_type']
    analysis_names = ['_update_position_preferences', '_analyze_trajectory_pattern',
                     '_calculate_trajectory_accuracy', '_create_trajectory_pattern_key',
                     '_update_success_factors', '_update_learning_stats',
                     '_train_success_prediction_model', 'cluster_trajectories',
                     '_calculate_cluster_diversity']
    interface_names = ['generate_behavior_prompt', 'set_user_prompt_destruction_control',
                      'get_user_prompt_destruction_control', 'apply_user_prompt_rules',
                      'get_strategy_recommendation']
    
    for m in methods:
        if m['name'] in core_names:
            core_methods.append(m)
        elif m['name'] in analysis_names:
            analysis_methods.append(m)
        elif m['name'] in interface_names:
            interface_methods.append(m)
        else:
            # Остальные методы - в core
            core_methods.append(m)
    
    # Создаём файлы
    for module_name, module_methods in [
        ('learning_core', core_methods),
        ('learning_analysis', analysis_methods),
        ('learning_interface', interface_methods)
    ]:
        if not module_methods:
            continue
        
        content = []
        content.append('"""')
        content.append(f'Module: {module_name}')
        content.append('"""')
        content.append('')
        
        # Imports
        content.append('import os')
        content.append('import json')
        content.append('import random')
        content.append('from typing import Dict, List, Optional, Any, Tuple')
        content.append('')
        
        # Add imports for LearningSystem
        content.append('from pathlib import Path')
        content.append('')
        
        # Methods
        for method in module_methods:
            method_code = lines[method['start']:method['end']]
            content.extend(method_code)
            content.append('')
        
        output_path = os.path.join(output_dir, f'{module_name}.py')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(content))
        
        print(f'Created: {output_path} ({len(module_methods)} methods)')

if __name__ == '__main__':
    split_learning_system()
