import argparse
from sketch_engine import SketchConfig, Settings
from application.use_cases import ProcessSingleImageUseCase

def main():
    settings = Settings()
    default_config = settings.load()

    parser = argparse.ArgumentParser(
        description="Convierte una imagen en una animación de dibujo a mano."
    )
    parser.add_argument("image", help="Ruta de la imagen de entrada")
    parser.add_argument("-o", "--output", default="output.avi",
                        help="Ruta del video de salida (por defecto: output.avi)")
    parser.add_argument("--speed", type=int, default=default_config.draw_speed,
                        help=f"Puntos dibujados por frame (por defecto: {default_config.draw_speed})")
    parser.add_argument("--grid-size", type=int, default=default_config.grid_size,
                        help=f"Tamaño de la cuadrícula (por defecto: {default_config.grid_size})")
    parser.add_argument("--color", nargs=3, type=int, metavar=('B','G','R'),
                        default=list(default_config.pen_color),
                        help="Color del lápiz en BGR (ej: 0 0 0 para negro)")
    parser.add_argument("--thickness", type=int, default=default_config.pen_thickness,
                        help=f"Grosor del lápiz (por defecto: {default_config.pen_thickness})")
    parser.add_argument("--hand", action="store_true",
                        help="Mostrar mano dibujando (aún no implementado)")
    parser.add_argument("--save-settings", action="store_true",
                        help="Guardar los parámetros actuales como predeterminados")

    args = parser.parse_args()

    config = SketchConfig(
        grid_size=args.grid_size,
        draw_speed=args.speed,
        pen_color=tuple(args.color),
        pen_thickness=args.thickness,
        show_hand=args.hand
    )

    if args.save_settings:
        settings.save(config)
        print(f"Configuración guardada en {settings.config_path}")

    # Usar el caso de uso
    use_case = ProcessSingleImageUseCase(config)
    success = use_case.execute(args.image, args.output)
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())