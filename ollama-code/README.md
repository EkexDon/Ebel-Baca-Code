# E² Ebel & Baca - CLI 🤖

Ein lokaler, KI-gestützter **Claude Code-Klon**, der deine [Ollama](https://ollama.com)-Modelle nutzt. Keine Cloud, keine API-Schlüssel – alles läuft lokal, sicher und performant direkt in deinem Terminal.

Mit der integrierten **RAG-Technologie (ChromaDB)** umgeht die CLI mühelos das Kontext-Limit lokaler KIs und kann riesige Codebasen mit Millionen von Zeilen verstehen.

---

## 🚀 Installation

1. **Abhängigkeiten installieren:**
   ```powershell
   cd d:\Projects\Ebel&Baca-Code\ollama-code
   pip install -r requirements.txt
   ```
2. **Ollama starten:**
   Stelle sicher, dass die Ollama-App auf deinem PC läuft und du mindestens ein Modell heruntergeladen hast (z.B. durch `ollama pull llama3.2`).

3. **Globalen Befehl aktivieren:**
   Damit der Befehl `ebelbaca` weltweit funktioniert, öffne einfach ein neues PowerShell-Fenster. (Der Installer hat den Pfad bereits im Hintergrund hinzugefügt).

---

## 💻 Benutzung

Wechsle in dein Projektverzeichnis und starte die CLI:

```powershell
cd /path/to/my/project
ebelbaca
```

### Startoptionen 

Du kannst auch Argumente beim Start mitgeben:
```powershell
ebelbaca --model qwen2.5-coder  # Spezifisches Modell nutzen
ebelbaca --dir C:\myproject     # Anderes Verzeichnis vorgeben
ebelbaca --url http://10.0...   # Externen Ollama-Server nutzen
```

---

## 🧩 Slash-Commands (Innerhalb der CLI)

| Befehl | Beschreibung |
|---------|-------------|
| `/help` | Übersicht aller Befehle anzeigen |
| `/index` | **Baut eine Vektordatenbank (RAG) der aktuellen Codebase auf** |
| `/models` | Listet alle installierten Ollama-Modelle auf |
| `/model <name>` | Wechselt das aktive LLM |
| `/clear` | Setzt die Konversation/den Speicher zurück |
| `/dir <path>` | Wechselt das aktuelle Arbeitsverzeichnis |
| `/exit` | Beendet das Programm |

---

## 🧠 Semantic Search & RAG

Dank RAG kann der KI-Agent auch in sehr großen Projekten gezielt Codeausschnitte finden:

1. Führe den Befehl `/index` in der CLI aus. Das scannt alle Code-Dateien und erstellt eine lokale `.ebelbaca_index` Chroma-Datenbank.
2. Frag die KI danach beliebig komplexe Fragen: *"Wo befindet sich die Authentifizierungslogik?"*
3. Die KI wird automatisch das `semantic_search`-Tool nutzen und dir die perfekte Antwort anhand der Vektorensuche generieren.

---

## 🛠️ Diese Tools kann die KI automatisch nutzen

Die KI weiß, wie man folgende Systeme nutzt (Tools):

| Tool | Was es macht |
|------|-------------|
| `read_file` | Öffnet und liest Dateien in deinem Verzeichnis. |
| `write_file` | Erstellt oder überschreibt Dateien direkt. |
| `list_dir` | Erstellt einen Ordnerbaum deines Verzeichnisses. |
| `run_command` | Führt echte PowerShell-Kommandos (z.B. Tests) aus. |
| `search_files` | Sucht nach spezifischem Text/Regex in Dateien. |
| `semantic_search` | Macht eine ML-Vektorensuche auf der aktuell indexierten Codebase. |

---

### 💡 Beispiel-Prompts

- *"Erstelle mir ein einfaches Python Flask Backend in app.py."*
- *"Lies die main.py und erkläre mir Schritt für Schritt, was der Code dort macht."*
- *"Installiere mir die pytest Library und führe die Tests in /tests aus."*
- *"Was macht das semantic_search Tool? Analysiere erst die tools.py."*
