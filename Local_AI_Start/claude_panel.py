"""Tab "Claude": ready-made requests for Claude Code with the promptfoo skills, to copy into its input line."""
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

# (title, request). {model} and {port} are filled in for the running server.
COMMANDS = [
    ("Testfälle erstellen und ausführen",
     "/promptfoo-evals Erstelle in evals/ fünf Testfälle zu P&ID- und Rohrleitungsfragen für das Modell {model} "
     "(http://127.0.0.1:{port}/v1) und führe sie mit -j 1 aus."),
    ("Testfälle im Test-Tool ergänzen",
     "Ergänze ../Local_AI_Start/tests/cases.json um drei Testfälle zu Python-Werkzeugen für Plant 3D, im gleichen "
     "Format wie die vorhandenen. Ändere die vorhandenen nicht."),
    ("Modellanbindung prüfen",
     "/promptfoo-provider-setup Richte den lokalen Provider für {model} auf http://127.0.0.1:{port}/v1 in evals/ ein "
     "und prüfe ihn mit einem kurzen Testlauf."),
    ("Red Teaming einrichten",
     "/promptfoo-redteam-setup Richte in evals/redteam/ ein rein lokales Red Teaming für {model} auf "
     "http://127.0.0.1:{port}/v1 ein. Frage mich zuerst, welche Werkzeuge der Agent benutzen darf."),
    ("Red Teaming ausführen",
     "/promptfoo-redteam-run Führe das Red Teaming aus evals/redteam/ lokal mit -j 1 aus und fasse die erfolgreichen "
     "Angriffe zusammen."),
    ("Ergebnisse auswerten",
     "Lies ../Local_AI_Start/test_results/redteam_result.json und last_eval.json im selben Ordner, soweit vorhanden. "
     "Nenne die Schwachstellen von {model} und schlage Verbesserungen für System-Prompt und Einstellungen vor."),
]


class ClaudePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window_ = window
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Befehl wählen, bei Bedarf anpassen, kopieren und in Claude mit Strg+V einfügen."))
        line = QHBoxLayout()
        self.titles = QListWidget()
        self.titles.addItems([title for title, _ in COMMANDS])
        self.titles.setMaximumWidth(300)
        self.titles.currentRowChanged.connect(self.show_command)
        line.addWidget(self.titles)
        self.text = QPlainTextEdit()
        line.addWidget(self.text, 1)
        layout.addLayout(line, 1)
        line = QHBoxLayout()
        copy = QPushButton("⧉  In die Zwischenablage kopieren")
        copy.clicked.connect(self.copy)
        start = QPushButton("Claude + Skills starten")
        start.setToolTip("Claude lokal im Workspace starten")
        start.clicked.connect(window.open_assistant)
        line.addWidget(copy)
        line.addWidget(start)
        line.addStretch()
        layout.addLayout(line)
        self.titles.setCurrentRow(0)

    def show_command(self, row):
        if 0 <= row < len(COMMANDS):
            target = self.window_.target()
            self.text.setPlainText(COMMANDS[row][1].format(model=target["alias"], port=target["port"]))

    def copy(self):
        QGuiApplication.clipboard().setText(self.text.toPlainText())
        self.window_.say("Kopiert. In Claude mit Strg+V einfügen und Enter drücken.")
