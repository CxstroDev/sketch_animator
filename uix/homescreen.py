import os
import threading
import time
import tkinter as tk
from tkinter import filedialog

from kivy.clock import Clock
from kivy.graphics.texture import Texture
from kivy.uix.image import Image
from kivy.uix.relativelayout import RelativeLayout
from kivymd.uix.screen import MDScreen
from kivymd.uix.dialog import MDDialog, MDDialogHeadlineText, MDDialogSupportingText
from kivymd.uix.progressindicator import MDLinearProgressIndicator
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText
from kivymd.uix.label import MDLabel
from kivymd.app import MDApp

import cv2
from application.use_cases import ProcessSingleImageUseCase, ProcessBatchUseCase
from sketch_engine import SketchEngine


def cv2_to_kivy_texture(cv_img):
    """Convierte imagen OpenCV BGR a textura Kivy (RGB)."""
    rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
    buf = cv2.flip(rgb, 0).tobytes()
    texture = Texture.create(size=(rgb.shape[1], rgb.shape[0]), colorfmt='rgb')
    texture.blit_buffer(buf, colorfmt='rgb', bufferfmt='ubyte')
    return texture


class HomeScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selected_file = None
        self.dialog = None
        self.preview_image = None
        self.preview_label = None
        self.batch_dialog = None
        self.batch_progress = None
        self.batch_support_text = None
        self.pause_preview = True

    def on_enter(self):
        if self.selected_file:
            self.ids.file_label.text = f"Archivo: {os.path.basename(self.selected_file)}"
        else:
            self.ids.file_label.text = "Ningún archivo seleccionado"

    def _open_native_file_dialog(self, mode="file", title="Seleccionar imagen", filetypes=None):
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        path = None
        if mode == "file":
            if filetypes is None:
                filetypes = [
                    ("Imágenes", "*.png *.jpg *.jpeg *.bmp *.tiff *.webp"),
                    ("Todos los archivos", "*.*")
                ]
            path = filedialog.askopenfilename(title=title, filetypes=filetypes)
        elif mode == "folder":
            path = filedialog.askdirectory(title=title)
        root.destroy()
        return path if path else None

    def open_file_manager(self):
        path = self._open_native_file_dialog(mode="file", title="Elegir imagen")
        if path:
            self.select_path(path)

    def select_path(self, path):
        self.selected_file = path
        self.ids.file_label.text = f"Archivo: {os.path.basename(path)}"

    def update_speed_label(self, value):
        self.ids.speed_label.text = str(int(value))

    def start_conversion(self):
        if not self.selected_file:
            self.show_snackbar("Por favor, selecciona una imagen primero.")
            return

        app = MDApp.get_running_app()
        config = app.config
        speed = int(self.ids.speed_slider.value)
        config.draw_speed = speed
        ext = '.mp4' if config.output_format == 'mp4' else '.avi'
        output_file = os.path.splitext(self.selected_file)[0] + f"_animacion{ext}"

        if config.show_preview:
            # Contenedor con imagen y texto de progreso
            layout = RelativeLayout(size_hint=(1, 1))
            self.preview_image = Image(
                size_hint=(0.9, 0.9),
                pos_hint={"center_x": 0.5, "center_y": 0.55},
                fit_mode="contain",      # Equivalente a keep_ratio + allow_stretch
            )
            self.preview_label = MDLabel(
                text="Preparando...",
                halign="center",
                size_hint=(1, None),
                height=30,
                pos_hint={"center_x": 0.5, "y": 0.05},
                theme_text_color="Secondary",
            )
            layout.add_widget(self.preview_image)
            layout.add_widget(self.preview_label)

            self.dialog = MDDialog(
                MDDialogHeadlineText(text="Procesando"),
                layout,
                auto_dismiss=False,
                size_hint_x=0.9,
                size_hint_y=0.8,
            )
            self.dialog.open()
            threading.Thread(target=self.convert_thread_with_preview, args=(output_file,), daemon=True).start()
        else:
            self.dialog = MDDialog(
                MDDialogHeadlineText(text="Procesando"),
                MDDialogSupportingText(text="Generando animación, por favor espera..."),
                auto_dismiss=False,
            )
            self.dialog.open()
            threading.Thread(target=self.convert_thread_simple, args=(output_file,), daemon=True).start()

    def convert_thread_simple(self, output_file):
        app = MDApp.get_running_app()
        try:
            engine = SketchEngine(self.selected_file, app.config)
            engine.generate_animation(output_file)
            Clock.schedule_once(lambda dt: self.on_conversion_finished(True, output_file))
        except Exception as e:
            error_msg = str(e)
            Clock.schedule_once(lambda dt, msg=error_msg: self.on_conversion_error(msg))

    def convert_thread_with_preview(self, output_file):
        app = MDApp.get_running_app()
        try:
            engine = SketchEngine(self.selected_file, app.config)

            # Contador de frames para el progreso
            frame_count = [0]

            def frame_callback(frame):
                frame_count[0] += 1
                texture = cv2_to_kivy_texture(frame)

                def update_ui(dt):
                    if self.preview_image:
                        self.preview_image.texture = texture
                        # Forzar refresco del canvas
                        self.preview_image.canvas.ask_update()
                    if self.preview_label:
                        self.preview_label.text = f"Frame {frame_count[0]}"
                Clock.schedule_once(update_ui)

            # Generar video con callback y pausa para preview visible (~30 fps)
            self.pause_preview = True
            engine.generate_animation_with_callback(output_file, frame_callback, delay=1/30 if self.pause_preview else 0)

            Clock.schedule_once(lambda dt: self.on_conversion_finished(True, output_file))
        except Exception as e:
            error_msg = str(e)
            Clock.schedule_once(lambda dt, msg=error_msg: self.on_conversion_error(msg))

    def on_conversion_finished(self, success, output_file):
        if self.dialog:
            self.dialog.dismiss()
            self.dialog = None
            self.preview_image = None
            self.preview_label = None
        if success:
            self.show_snackbar(f"Video creado: {output_file}")
        else:
            self.show_snackbar("Error en la conversión. Revisa la terminal para más detalles.")

    def on_conversion_error(self, error_msg):
        if self.dialog:
            self.dialog.dismiss()
            self.dialog = None
            self.preview_image = None
            self.preview_label = None
        self.show_snackbar(f"Error inesperado: {error_msg}")

    def show_snackbar(self, text):
        snackbar = MDSnackbar(
            MDSnackbarText(text=text),
            y=24,
            pos_hint={"center_x": 0.5},
            size_hint_x=0.9,
        )
        snackbar.open()

    def go_to_settings(self):
        self.manager.current = "settings"

    # ========== PROCESAMIENTO POR LOTES (sin cambios) ==========
    def open_batch_folder(self):
        path = self._open_native_file_dialog(mode="folder", title="Elegir carpeta con imágenes")
        if not path:
            return
        app = MDApp.get_running_app()
        config = app.config
        use_case = ProcessBatchUseCase(config)

        self.batch_progress = MDLinearProgressIndicator(value=0, size_hint_x=1, height=6)
        self.batch_support_text = MDDialogSupportingText(text="Preparando...")
        self.batch_dialog = MDDialog(
            MDDialogHeadlineText(text="Procesando carpeta"),
            self.batch_support_text,
            self.batch_progress,
            auto_dismiss=False,
        )
        cancel_btn = MDButton(
            MDButtonText(text="Cancelar"),
            on_release=lambda x: self.cancel_batch(use_case)
        )
        self.batch_dialog.add_widget(cancel_btn)
        self.batch_dialog.open()
        Clock.schedule_once(lambda dt: threading.Thread(
            target=self.batch_thread, args=(use_case, path), daemon=True
        ).start(), 0.2)

    def batch_thread(self, use_case, folder):
        def progress_callback(current, total, filename):
            def update(dt):
                if self.batch_progress:
                    self.batch_progress.value = int((current / total) * 100)
                if self.batch_support_text:
                    self.batch_support_text.text = f"Procesando {current} de {total}: {filename}"
            Clock.schedule_once(update)

        result = use_case.execute(folder, progress_callback)
        Clock.schedule_once(lambda dt: self.on_batch_finished(result))

    def on_batch_finished(self, result):
        if self.batch_dialog:
            self.batch_dialog.dismiss()
            self.batch_dialog = None
        self.batch_progress = None
        self.batch_support_text = None
        if 'error' in result:
            self.show_snackbar(f"Error: {result['error']}")
        else:
            msg = f"Éxito: {result['success']} | Fallidos: {result['failed']}"
            if result.get('skipped'):
                msg += f" | Omitidos: {result['skipped']}"
            self.show_snackbar(msg)

    def cancel_batch(self, use_case):
        use_case.cancel()
        if self.batch_dialog:
            self.batch_dialog.dismiss()
            self.batch_dialog = None
        self.batch_progress = None
        self.batch_support_text = None
        self.show_snackbar("Procesamiento cancelado.")