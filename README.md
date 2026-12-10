# Vash — Graduation Project (DEPI Team)

A modern Flask web interface for the Vash password/hash toolkit. It reuses
the exact same core logic as the CLI version (`vash/identifier.py`,
`cracker.py`, `encoder.py`, `database.py`) — nothing about the hashing,
cracking or storage logic was changed — and adds a web layer on top:
routing, pages, JSON APIs, and a dark, animated UI with a loading
indicator for long-running operations.

## Features

- 🔍 **Identify** — paste a hash, get its most likely type with a
  confidence score.
- 🛠️ **Crack** — dictionary attack against a hash (built-in wordlist or
  upload your own), with optional salt support, parallelized across CPU
  cores for large wordlists.
- 🔁 **Encode / Decode** — Base64, full Unicode (Arabic included).
- 📜 **History** — every identify/crack run is saved to SQLite and browsable.
- Dark, animated UI: fade/slide-in sections, an animated loading spinner
  while a request is running, confidence bars, copy-to-clipboard, mobile nav.

## Quick start

```bash
pip install -r requirements.txt
python run.py
```

Then open **http://127.0.0.1:5000** in your browser.

The same logic is also available as a CLI, with no web server needed:

```bash
python main.py hash identify 5f4dcc3b5aa765d61d8327deb882cf99
python main.py hash crack <hash> -t MD5 -w wordlists/wordlist_small.txt
python main.py history crack
```

## How it flows

Both the CLI and the web app call the exact same core functions and read/write
the exact same `results/vash.db` — run something from one and it shows up in
the other's history.

```mermaid
flowchart TD
    CLI["CLI\npython main.py"] --> Core
    Web["Web UI\n/identify, /crack, ..."] --> Core
    Core["Core\nidentifier.py · cracker.py · encoder.py"] --> DB[("SQLite\nresults/vash.db")]
    DB --> History["History page / vash history"]
```

## Rebranding (change the name/colors yourself)

Everything about the project's name and look lives in **`config.py`** at the
project root — edit it and refresh the page, nothing else needs to change:

```python
BRAND_NAME = "Vash"
BRAND_TAGLINE = "Password & Hash Toolkit"
TEAM_NAME = "DEPI Team"
PROJECT_NAME = "Vash - Graduation Project"
FOOTER_TEXT = "Built by DEPI Team"
PRIMARY_COLOR = "#7c5cff"   # accent color used everywhere (gradients, buttons, bars)
```

## Project structure

```
vash/                        (repo root)
├── main.py                  ← CLI entry point: `python main.py ...`
├── run.py                   ← web entry point: `python run.py`
├── config.py                ← brand name / colors — edit this to rebrand
├── webapp/
│   ├── __init__.py          ← Flask app factory
│   └── routes.py            ← pages + JSON API routes
├── templates/                ← Jinja2 pages (base.html = shared layout + styling)
├── static/
│   ├── css/style.css        ← older stylesheet, currently unused (UI styling now lives inline in base.html)
│   └── js/main.js            ← loader overlay, scroll-reveal animation, mobile nav
├── vash/                     ← core logic (identifier, cracker, encoder, database, cli)
├── wordlists/wordlist_small.txt
├── uploads/                  ← temp storage for user-uploaded wordlists (auto-cleaned)
└── results/vash.db           ← SQLite database (auto-created)
```

## Routes

| Page | Path | What it does |
|---|---|---|
| Home | `/` | Overview + links to each tool |
| Identify | `/identify` | Form + `/api/identify` (POST JSON) |
| Crack | `/crack` | Form + `/api/crack` (POST multipart/form-data) |
| Encode/Decode | `/encode-decode` | Form + `/api/encode`, `/api/decode` (POST JSON) |
| History | `/history` | `/api/history/identify`, `/api/history/crack` (GET) |
| About | `/about` | Project explanation |

## Notes

- The CLI (`main.py`) works exactly like `python -m vash.cli` — this web app
  is an additional interface, not a replacement.
- Uploaded wordlists are saved to `uploads/` with a random prefix and
  deleted right after the crack finishes.
- `python run.py` runs with the Werkzeug debugger on by default (same as
  before). Set `VASH_DEBUG=0` before exposing it beyond your own machine.
- ⚠️ Educational tool — only use it on hashes/systems you own or are
  authorized to test.
