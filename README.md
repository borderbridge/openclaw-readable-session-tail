# session-tail

Eine schlanke Python-Alternative zu `openclaw sessions tail` mit besserem Formatting und voller Tool-Sichtbarkeit.

## Features

- **Schöne Formatierung** — Timestamps, Farben, Einrückung
- **Kein JSON-Spam** — Der "Conversation info"-Block wird entfernt (nur der Header bleibt)
- **Volle Tool-Sichtbarkeit** — Tool Calls mit allen Argumenten (max 500 Zeichen) in fett/grün
- **Alle Event-Typen** — Zeigt jede Zeile im JSONL an

## Installation

```bash
git clone https://github.com/borderbridge/session-tail.git
cd session-tail
chmod +x session-tail.py
```

## Usage

```bash
# Aktuellste Session automatisch finden
./session-tail.py

# Spezifische Session
./session-tail.py /pfad/zu/session.jsonl
```

## Output-Format

```
[10:43:12] → exec
    {
      "command": "curl -s \"wttr.in/Rutesheim,Germany?format=j1\"",
      "timeout": 30
    }
[10:43:15] ← exec: {"current_condition": [...], ...}
[10:43:15] 💭 Das Skript ist syntaktisch OK
[10:43:15] ⚡ verstanden. syntaktisch OK.
[10:43:20] 👤 super, jetzt passt es!
```

## Farbcodes

- `⚡` — Assistant Output (Cyan)
- `👤` — User Input (Gelb)
- `💭` — Thinking/Reasoning (Blau)
- `→` — Tool Call (Fett/Grün mit vollen Args)
- `←` — Tool Result (Grau)

## Author

Made for personal use with OpenClaw sessions.

## License

MIT — Tu damit was du willst.
