from textual.app import ComposeResult
from textual.containers import Center, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, Static


class NameScreen(Screen):
    SUB_TITLE = "Bienvenido"

    def compose(self) -> ComposeResult:
        yield Header()
        with Center():
            with Vertical(id="name-panel", classes="panel") as panel:
                panel.border_title = "Tu nombre"
                yield Static(
                    "Escribe tu nombre tal como quieres que aparezca en tus certificados.",
                    classes="hint",
                )
                yield Input(placeholder="Nombre completo", id="name-input")
                yield Static("enter  continuar", classes="key-hint")
        yield Footer()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        name = event.value.strip()
        if not name:
            self.notify("Escribe tu nombre para continuar.", severity="warning")
            return

        self.app.user_id = self.app.repository.save_user(name)
        self.app.switch_screen("folder")
