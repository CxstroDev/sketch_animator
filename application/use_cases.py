from pathlib import Path
from sketch_engine import SketchEngine, SketchConfig
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class ProcessSingleImageUseCase:
    """Caso de uso: convertir una imagen en animación de dibujo."""

    def __init__(self, config: SketchConfig):
        self.config = config

    def execute(self, input_path: str, output_path: str) -> bool:
        if not Path(input_path).exists():
            print(f"Error: el archivo de entrada no existe: {input_path}")
            return False
        if not output_path:
            print("Error: no se ha especificado ruta de salida.")
            return False
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        try:
            print(f"Procesando {input_path}...")
            engine = SketchEngine(input_path, self.config)
            engine.generate_animation_with_callback(output_path)  # sin callback
            print(f"Video creado exitosamente: {output_path}")
            return True
        except ValueError as e:
            print(f"No se pudo procesar {input_path}: {e}")
            return False
        except Exception as e:
            print(f"Error durante la conversión: {e}")
            return False
        
class ProcessBatchUseCase:
    """Caso de uso: convertir todas las imágenes de una carpeta."""

    SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp'}

    def __init__(self, config: SketchConfig):
        self.config = config
        self._cancel = False

    def execute(self, folder_path: str, progress_callback=None) -> dict:
        """
        Procesa todas las imágenes de la carpeta.
        progress_callback: función que recibe (actual, total, archivo_actual)
        Retorna dict con 'success', 'failed', 'skipped'
        """
        folder = Path(folder_path)
        if not folder.is_dir():
            return {'success': 0, 'failed': 0, 'skipped': 0, 'error': 'Carpeta no válida'}

        # Recopilar imágenes
        image_files = [
            f for f in folder.iterdir()
            if f.suffix.lower() in self.SUPPORTED_EXTENSIONS and f.is_file()
        ]
        if not image_files:
            return {'success': 0, 'failed': 0, 'skipped': 0, 'error': 'No se encontraron imágenes'}

        total = len(image_files)
        success = 0
        failed = 0
        skipped = 0
        self._cancel = False

        for idx, img_path in enumerate(image_files, 1):
            if self._cancel:
                skipped = total - idx + 1
                break

            output_ext = '.mp4' if self.config.output_format == 'mp4' else '.avi'
            output_path = img_path.with_suffix(output_ext).as_posix()
            try:
                engine = SketchEngine(str(img_path), self.config)
                engine.generate_animation(output_path)
                success += 1
            except Exception as e:
                failed += 1

            if progress_callback:
                progress_callback(idx, total, img_path.name)

        return {'success': success, 'failed': failed, 'skipped': skipped}

    def cancel(self):
        self._cancel = True