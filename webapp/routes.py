from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

from flask import Blueprint, jsonify, render_template, request, current_app
from werkzeug.utils import secure_filename

from vash.identifier import identify
from vash.cracker import crack
from vash.encoder import encode, decode
from vash.database import (
    save_identify_result,
    save_crack_result,
    load_identify_results,
    load_crack_results,
)

bp = Blueprint("main", __name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORDLISTS_DIR = PROJECT_ROOT / "wordlists"
UPLOADS_DIR = PROJECT_ROOT / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

HASH_TYPES = ["MD5", "SHA-1", "SHA-256", "NTLM", "bcrypt"]


def _builtin_wordlists() -> list[str]:
    if not WORDLISTS_DIR.exists():
        return []
    return sorted(p.name for p in WORDLISTS_DIR.glob("*.txt"))


# ---------------------------------------------------------------- pages ----

@bp.route("/")
def home():
    return render_template("home.html")


@bp.route("/identify")
def identify_page():
    return render_template("identify.html")


@bp.route("/crack")
def crack_page():
    return render_template("crack.html", wordlists=_builtin_wordlists(), hash_types=HASH_TYPES)


@bp.route("/encode-decode")
def encode_decode_page():
    return render_template("encode_decode.html")


@bp.route("/history")
def history_page():
    return render_template("history.html")


@bp.route("/about")
def about_page():
    return render_template("about.html")


# ------------------------------------------------------------- JSON API ----

@bp.route("/api/identify", methods=["POST"])
def api_identify():
    data = request.get_json(silent=True) or {}
    value = (data.get("value") or "").strip()
    if not value:
        return jsonify({"error": "Please enter a hash value."}), 400

    result = identify(value)
    best = result.best
    guesses = [
        {"name": g.name, "confidence": g.confidence, "note": g.note}
        for g in sorted(result.guesses, key=lambda x: -x.confidence)
    ]

    row_id = save_identify_result(
        hash_value=result.raw_input,
        best_guess=best.name if best else None,
        confidence=best.confidence if best else None,
        all_guesses=guesses,
    )

    return jsonify({
        "raw_input": result.raw_input,
        "best": {"name": best.name, "confidence": best.confidence, "note": best.note} if best else None,
        "guesses": guesses,
        "saved_id": row_id,
    })


@bp.route("/api/crack", methods=["POST"])
def api_crack():
    value = (request.form.get("value") or "").strip()
    hash_type = request.form.get("type") or ""
    salt = request.form.get("salt") or None
    wordlist_choice = request.form.get("wordlist_choice") or "builtin"

    if not value:
        return jsonify({"error": "Please enter a hash value."}), 400
    if hash_type not in HASH_TYPES:
        return jsonify({"error": "Please choose a valid hash type."}), 400

    # Resolve wordlist: either a built-in file or an uploaded one.
    wordlist_path: Path
    temp_upload: Path | None = None
    if wordlist_choice == "upload":
        file = request.files.get("wordlist_file")
        if not file or file.filename == "":
            return jsonify({"error": "Please upload a wordlist file."}), 400
        filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        temp_upload = UPLOADS_DIR / filename
        file.save(temp_upload)
        wordlist_path = temp_upload
    else:
        name = request.form.get("builtin_wordlist") or "wordlist_small.txt"
        safe_name = secure_filename(name)
        wordlist_path = WORDLISTS_DIR / safe_name
        if not wordlist_path.exists():
            return jsonify({"error": f"Built-in wordlist '{safe_name}' not found."}), 400

    start = time.time()
    try:
        found = crack(value, hash_type, str(wordlist_path), salt=salt)
    except (ValueError, RuntimeError) as e:
        return jsonify({"error": str(e)}), 400
    finally:
        if temp_upload is not None:
            try:
                os.remove(temp_upload)
            except OSError:
                pass
    elapsed = round(time.time() - start, 3)

    row_id = save_crack_result(
        hash_value=value,
        hash_type=hash_type,
        wordlist=str(wordlist_path),
        password=found,
        salt=salt,
    )

    return jsonify({
        "found": found is not None,
        "password": found,
        "elapsed_seconds": elapsed,
        "saved_id": row_id,
    })


@bp.route("/api/encode", methods=["POST"])
def api_encode():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    scheme = data.get("scheme") or "base64"
    try:
        return jsonify({"result": encode(text, scheme)})
    except (TypeError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@bp.route("/api/decode", methods=["POST"])
def api_decode():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    scheme = data.get("scheme") or "base64"
    try:
        return jsonify({"result": decode(text, scheme)})
    except (TypeError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@bp.route("/api/history/identify")
def api_history_identify():
    limit = request.args.get("limit", default=20, type=int)
    rows = load_identify_results(limit=limit)
    out = []
    for r in rows:
        try:
            guesses = json.loads(r["all_guesses"] or "[]")
        except (json.JSONDecodeError, TypeError):
            guesses = []
        out.append({
            "id": r["id"],
            "hash_value": r["hash_value"],
            "best_guess": r["best_guess"],
            "confidence": r["confidence"],
            "guesses": guesses,
            "created_at": r["created_at"],
        })
    return jsonify(out)


@bp.route("/api/history/crack")
def api_history_crack():
    limit = request.args.get("limit", default=20, type=int)
    rows = load_crack_results(limit=limit)
    out = [{
        "id": r["id"],
        "hash_value": r["hash_value"],
        "hash_type": r["hash_type"],
        "wordlist": r["wordlist"],
        "salt": r["salt"],
        "password": r["password"],
        "success": bool(r["success"]),
        "created_at": r["created_at"],
    } for r in rows]
    return jsonify(out)
