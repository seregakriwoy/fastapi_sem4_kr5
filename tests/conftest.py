import sys
from pathlib import Path

# Добавляем корневую директорию проекта в путь поиска модулей
sys.path.insert(0, str(Path(__file__).parent.parent))