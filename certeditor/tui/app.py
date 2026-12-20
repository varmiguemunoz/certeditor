from textual.app import App
from textual.theme import Theme

from certeditor.tui.screens.folder import FolderScreen
from certeditor.tui.screens.name import NameScreen
from certeditor.tui.screens.pdfs import PdfsScreen
from certeditor.tui.screens.settings import SettingsScreen

CERTEDITOR_THEME = Theme(
    name="certeditor",
    primary="#B7A6F5",
    secondary="#E8915A",
    accent="#E8915A",
    foreground="#C9C7D4",
    background="#1C1B26",
    surface="#1C1B26",
    panel="#2A2838",
    success="#8FC98F",
    warning="#E8C15A",
    error="#E86A6A",
    dark=True,
)


class CertEditorApp(App):
    CSS_PATH = "styles.tcss"
    TITLE = "certeditor"
    ENABLE_COMMAND_PALETTE = False

    SCREENS = {
        "name": NameScreen,
        "folder": FolderScreen,
        "pdfs": PdfsScreen,
        "settings": SettingsScreen,
    }

    BINDINGS = [
        ("ctrl+q", "quit", "Salir"),
    ]

    def on_mount(self) -> None:
        self.register_theme(CERTEDITOR_THEME)
        self.theme = "certeditor"
        # TODO: decidir la primera pantalla con get_user y get_files_path
        # sin usuario -> "name", sin carpeta -> "folder", con ambos -> "pdfs"
        self.push_screen("name")

    def action_open_settings(self) -> None:
        self.push_screen("settings")

