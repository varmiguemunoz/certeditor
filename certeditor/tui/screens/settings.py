from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Static

from certeditor.tui.screens.folder import FolderScreen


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

    def on_mount(self) -> None:
        user = self.app.repository.get_user()
        folder = self.app.repository.get_files_path()
        self.query_one("#settings-name", Input).value = user.name if user else ""
        self.query_one("#settings-folder", Input).value = folder.path if folder else ""

    def on_button_pressed(self, event: Button.Pressed) -> None:
        match event.button.id:
            case "choose-folder":
                self.app.push_screen(FolderScreen(pick_only=True), self.set_folder)
            case "cancel-settings":
                self.app.pop_screen()
            case "save-settings":
                self.save()

    def set_folder(self, path) -> None:
        if path is not None:
            self.query_one("#settings-folder", Input).value = str(path)

    def save(self) -> None:
        name = self.query_one("#settings-name", Input).value.strip()
        folder = self.query_one("#settings-folder", Input).value.strip()
        path = Path(folder).expanduser()
        if not name or not folder or not path.is_dir():
            self.notify("Revisa el nombre y la carpeta.", severity="warning")
            return
        self.app.user_id = self.app.repository.save_user(name)
        self.app.repository.save_files_path(str(path), self.app.user_id)
        self.app.pop_screen()
        if isinstance(self.app.screen, FolderScreen):
            self.app.switch_screen("pdfs")
