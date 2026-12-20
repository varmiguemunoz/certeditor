from certeditor.database import create_db
from certeditor.models import MODELS
from certeditor.tui.app import CertEditorApp


def main():
    create_db(MODELS)
    CertEditorApp().run()


if __name__ == "__main__":
    main()
