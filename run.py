#!/usr/bin/env python3
"""Entry point for the Vash web app.

Usage:
    python run.py
Then open http://127.0.0.1:5000 in your browser.

Debug mode (the Werkzeug debugger, which can execute code) is on by default,
same as before - set VASH_DEBUG=0 to turn it off before exposing this beyond
your own machine.
"""
import os

from webapp import create_app

app = create_app()

if __name__ == "__main__":
    debug = os.environ.get("VASH_DEBUG", "1") != "0"
    app.run(host="0.0.0.0", port=5000, debug=debug)
