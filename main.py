import os
import threading
from kivy.lang import Builder
from kivy.clock import Clock
from kivymd.app import MDApp
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.slider import MDSlider
from kivymd.uix.button import MDButton, MDButtonText, MDButtonIcon
from kivymd.uix.dialog import MDDialog, MDDialogHeadlineText, MDDialogSupportingText
from kivymd.uix.filemanager import MDFileManager
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText

from sketch_engine import SketchConfig, Settings
from application.use_cases import ProcessSingleImageUseCase
from uix.homescreen import HomeScreen
from uix.settingsscreen import SettingsScreen

KV = '''
<HomeScreen>:
    MDTopAppBar:
        title: "Sketch Animator"
        pos_hint: {"top": 1}
        elevation: 4
        right_action_items: [["settings", lambda x: root.go_to_settings()]]

    MDBoxLayout:
        orientation: "vertical"
        padding: dp(20)
        spacing: dp(20)
        pos_hint: {"center_x": .5, "center_y": .5}
        size_hint_x: 0.9
        adaptive_height: True

        MDLabel:
            text: "Selecciona una imagen y ajusta la velocidad de dibujo"
            halign: "center"
            theme_text_color: "Secondary"
            size_hint_y: None
            height: self.texture_size[1]

        MDButton:
            style: "outlined"
            pos_hint: {"center_x": .5}
            on_release: root.open_file_manager()

            MDButtonText:
                text: "Elegir imagen"

        MDLabel:
            id: file_label
            text: "Ningún archivo seleccionado"
            halign: "center"
            theme_text_color: "Hint"
            size_hint_y: None
            height: self.texture_size[1]

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            pos_hint: {"center_x": .5}

            MDLabel:
                text: "Velocidad:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSlider:
                id: speed_slider
                min: 1
                max: 20
                value: 5
                on_value: root.update_speed_label(self.value)
            MDLabel:
                id: speed_label
                text: "5"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]

        MDButton:
            style: "outlined"
            pos_hint: {"center_x": .5}
            on_release: root.open_batch_folder()

            MDButtonText:
                text: "Procesar carpeta"

        MDButton:
            style: "outlined"
            pos_hint: {"center_x": .5}
            on_release: root.go_to_settings()

            MDButtonText:
                text: "Ajustes"

        MDButton:
            style: "filled"
            pos_hint: {"center_x": .5}
            on_release: root.start_conversion()

            MDButtonIcon:
                icon: "play"
            MDButtonText:
                text: "Convertir a video"

<SettingsScreen>:
    MDTopAppBar:
        title: "Ajustes"
        pos_hint: {"top": 1}
        elevation: 4

    MDBoxLayout:
        orientation: "vertical"
        padding: dp(20)
        spacing: dp(20)
        pos_hint: {"center_x": .5, "center_y": .5}
        size_hint_x: 0.9
        adaptive_height: True

        MDButton:
            style: "text"
            pos_hint: {"center_x": .5}
            on_release: root.go_back()

            MDButtonText:
                text: "< Volver"

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            MDLabel:
                text: "Color del lápiz:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDBoxLayout:
                id: color_preview
                size_hint: None, None
                size: dp(40), dp(40)
                md_bg_color: 0, 0, 0, 1

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            MDLabel:
                text: "R:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSlider:
                id: red_slider
                min: 0
                max: 255
                value: 0
                on_value: root.on_color_slider_change()
            MDLabel:
                text: "G:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSlider:
                id: green_slider
                min: 0
                max: 255
                value: 0
                on_value: root.on_color_slider_change()
            MDLabel:
                text: "B:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSlider:
                id: blue_slider
                min: 0
                max: 255
                value: 0
                on_value: root.on_color_slider_change()

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            MDLabel:
                text: "Grosor del trazo:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSlider:
                id: thickness_slider
                min: 1
                max: 10
                value: 2
                on_value: root.on_thickness_change(self.value)
            MDLabel:
                id: thickness_label
                text: "2"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            MDLabel:
                text: "Mostrar mano dibujando:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSwitch:
                id: hand_switch
                on_active: root.on_hand_switch(self.active)

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            MDLabel:
                text: "Movimiento de la mano:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSwitch:
                id: hand_movement_switch
                on_active: root.on_hand_movement_switch(self.active)

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            MDLabel:
                text: "Vista previa en tiempo real:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSwitch:
                id: preview_switch
                on_active: root.on_preview_switch(self.active)

        MDBoxLayout:
            adaptive_height: True
            spacing: dp(10)
            MDLabel:
                text: "Formato de salida MP4:"
                adaptive_width: True
                size_hint_y: None
                height: self.texture_size[1]
            MDSwitch:
                id: format_switch
                on_active: root.on_format_switch(self.active)

        MDLabel:
            text: "Los cambios se guardan automáticamente."
            halign: "center"
            theme_text_color: "Hint"
            size_hint_y: None
            height: self.texture_size[1]
'''

class SketchAnimatorApp(MDApp):
    def build(self):
        # Tema oscuro (si prefieres claro, cambia a "Light")
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Indigo"

        self.settings = Settings()
        self.config = self.settings.load()

        Builder.load_string(KV)
        sm = MDScreenManager()
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(SettingsScreen(name="settings"))
        return sm

if __name__ == "__main__":
    SketchAnimatorApp().run()