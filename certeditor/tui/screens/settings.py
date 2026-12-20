from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Static


class SettingsScreen(Screen):
    SUB_TITLE = "Ajustes"

    BINDINGS = [
        ("escape", "app.pop_screen", "Volver"),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        with Center():
            with Vertical(id="settings-panel", classes="panel") as panel:
                panel.border_title = "Ajustes"
                yield Static("Nombre", classes="field-label")
                yield Input(placeholder="Nombre completo", id="settings-name")
                yield Static("Carpeta de certificados", classes="field-label")
                with Horizontal(id="settings-folder-row"):
                    yield Input(placeholder="Ruta de la carpeta", id="settings-folder")
                    yield Button("Elegir", id="choose-folder")
                with Horizontal(id="settings-actions"):
                    yield Button("Cancelar", id="cancel-settings")
                    yield Button("Guardar", id="save-settings", variant="primary")
        yield Footer()

    def on_screen_resume(self) -> None:
        # TODO: precargar #settings-name con get_user
        # TODO: precargar #settings-folder con get_files_path
        pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        # TODO: "choose-folder" abre la pantalla de carpeta
        # TODO: "save-settings" guarda con save_user y save_files_path y vuelve
        # TODO: "cancel-settings" vuelve sin guardar con self.app.pop_screen()
        pass
