from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.slider import MDSlider
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.app import MDApp
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText

from sketch_engine import Settings

class SettingsScreen(MDScreen):
    def on_enter(self):
        app = MDApp.get_running_app()
        config = app.config
        b, g, r = config.pen_color
        self.ids.red_slider.value = r
        self.ids.green_slider.value = g
        self.ids.blue_slider.value = b
        self.update_color_preview(r, g, b)
        self.ids.thickness_slider.value = config.pen_thickness
        self.ids.thickness_label.text = str(config.pen_thickness)
        self.ids.hand_switch.active = config.show_hand
        self.ids.format_switch.active = (config.output_format == 'mp4')
        self.ids.hand_movement_switch.active = config.hand_movement
        self.ids.preview_switch.active = config.show_preview

    def update_color_preview(self, r, g, b):
        hex_color = f"#{r:02X}{g:02X}{b:02X}"
        self.ids.color_preview.md_bg_color = hex_color

    def on_color_slider_change(self, *args):
        r = int(self.ids.red_slider.value)
        g = int(self.ids.green_slider.value)
        b = int(self.ids.blue_slider.value)
        self.update_color_preview(r, g, b)
        app = MDApp.get_running_app()
        app.config.pen_color = (b, g, r)  # guardar en BGR
        self.save_current_config()

    def on_thickness_change(self, value):
        self.ids.thickness_label.text = str(int(value))
        app = MDApp.get_running_app()
        app.config.pen_thickness = int(value)
        self.save_current_config()

    def on_hand_switch(self, active):
        app = MDApp.get_running_app()
        app.config.show_hand = active
        self.save_current_config()

    def save_current_config(self):
        app = MDApp.get_running_app()
        settings = Settings()
        settings.save(app.config)
    
    def on_format_switch(self, active):
        app = MDApp.get_running_app()
        app.config.output_format = 'mp4' if active else 'avi'
        self.save_current_config()

    def on_hand_movement_switch(self, active):
        app = MDApp.get_running_app()
        app.config.hand_movement = active
        self.save_current_config()

    def on_preview_switch(self, active):
        app = MDApp.get_running_app()
        app.config.show_preview = active
        self.save_current_config()

    def go_back(self):
        self.manager.current = "home"