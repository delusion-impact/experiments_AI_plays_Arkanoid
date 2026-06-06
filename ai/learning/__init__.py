"""
Learning module for AI player.
Contains core learning logic and user interface.

Modules:
- learning_core: Core LearningSystem class with learning algorithms
- learning_interface: User prompts and recommendations
"""

from ai.learning.learning_core import LearningSystem, get_ai_directory
from ai.learning import learning_interface

__all__ = [
    "LearningSystem",
    "get_ai_directory",
    "learning_interface",
]

__version__ = "2.0.0"
__all_members__ = {
    "LearningSystem": LearningSystem,
    "learning_interface": learning_interface,
}
