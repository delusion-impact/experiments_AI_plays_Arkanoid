"""
Learning module for AI player.
Contains core learning logic, trajectory analysis, and user interface.

Modules:
- learning_core: Core LearningSystem class with learning algorithms
- learning_analysis: Trajectory analysis and clustering functions
- learning_interface: User prompts and recommendations
"""

from ai.learning.learning_core import LearningSystem, get_ai_directory
from ai.learning import learning_analysis
from ai.learning import learning_interface

# Re-export commonly used functions for convenience
__all__ = [
    # Core learning system
    'LearningSystem',
    'get_ai_directory',
    
    # Analysis functions
    'learning_analysis',
    
    # Interface functions
    'learning_interface',
]

# Version info
__version__ = '2.0.0'
__all_members__ = {
    'LearningSystem': LearningSystem,
    'learning_analysis': learning_analysis,
    'learning_interface': learning_interface,
}
