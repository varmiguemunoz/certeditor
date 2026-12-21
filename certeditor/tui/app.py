from textual.app import App
from textual.theme import Theme

from certeditor.certificates import Certificates
from certeditor.repository import SQLiteRepository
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
    }

    BINDINGS = [
        ("ctrl+q", "quit", "Salir"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.repository = SQLiteRepository()
        self.certificates = Certificates()
        self.user_id: int | None = None

    def on_mount(self) -> None:
        self.register_theme(CERTEDITOR_THEME)
        self.theme = "certeditor"

        user = self.repository.get_user()
        if user is None:
            self.push_screen("name")
            return

        self.user_id = user.id
        folder = self.repository.get_files_path()
        self.push_screen("folder" if folder is None else "pdfs")

    def action_open_settings(self) -> None:
        self.push_screen(SettingsScreen())
