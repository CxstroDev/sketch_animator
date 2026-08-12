import json
from pathlib import Path
from .config import SketchConfig

class Settings:
    """Administra la persistencia de preferencias en un archivo JSON."""
    def __init__(self, config_file: str = "sketch_settings.json"):
        # Guardamos la config en el directorio home del usuario
        self.config_path = Path.home() / config_file
        self.config = self.load()

    def load(self) -> SketchConfig:
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                data = json.load(f)
            return SketchConfig(**data)
        return SketchConfig()

    def save(self, config: SketchConfig):
        with open(self.config_path, 'w') as f:
            json.dump(config.__dict__, f, indent=2)