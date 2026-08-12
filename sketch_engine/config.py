from dataclasses import dataclass

@dataclass
class SketchConfig:
    grid_size: int = 8
    draw_speed: int = 5
    pen_color: tuple = (0, 0, 0)    # BGR
    pen_thickness: int = 2
    hand_image_path: str = None
    show_hand: bool = False
    output_format: str = 'avi'      # 'avi' o 'mp4'
    hand_movement: bool = True      # rotación/suavizado de la mano
    show_preview: bool = True       # Preview opcional