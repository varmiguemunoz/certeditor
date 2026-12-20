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
        # TODO: validar que el nombre no esté vacío
        # TODO: guardar con save_user(event.value)
        # TODO: abrir la pantalla de carpeta con self.app.switch_screen("folder")
        pass
