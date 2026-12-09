import json
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)

# Testdatabase lokaal opslaan, buiten GitHub en de netwerkschijf.
db_map = Path(os.environ["LOCALAPPDATA"]) / "EijerkampAanvraagportaal"
db_map.mkdir(parents=True, exist_ok=True)
DB_PATH = db_map / "test_aanvragen.db"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS aanvragen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aangemaakt_op TEXT NOT NULL,
                gegevens TEXT NOT NULL
            )
        """)


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "Eijerkamp aanvraagportaal"
    })


@app.post("/api/aanvragen")
def nieuwe_aanvraag():
    gegevens = request.get_json(silent=True)

    if not isinstance(gegevens, dict):
        return jsonify({
            "status": "mislukt",
            "reden": "Er zijn geen geldige aanvraaggegevens ontvangen."
        }), 400

    apparaten = gegevens.get("apparaten")
    toelichting = gegevens.get("toelichting", "")

    if not isinstance(apparaten, list) or not apparaten:
        return jsonify({
            "status": "mislukt",
            "reden": "Voeg minimaal één apparaat toe."
        }), 400

    for apparaat in apparaten:
        if (
            not isinstance(apparaat, dict)
            or not str(apparaat.get("type", "")).strip()
            or type(apparaat.get("aantal")) is not int
            or apparaat["aantal"] < 1
        ):
            return jsonify({
                "status": "mislukt",
                "reden": "Controleer het apparaat en het aantal."
            }), 400

    if not isinstance(toelichting, str) or not toelichting.strip():
        return jsonify({
            "status": "mislukt",
            "reden": "Een toelichting is verplicht."
        }), 400

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO aanvragen (aangemaakt_op, gegevens) VALUES (?, ?)",
            (
                datetime.now(timezone.utc).isoformat(),
                json.dumps(gegevens, ensure_ascii=False)
            )
        )
        aanvraag_id = cursor.lastrowid

    return jsonify({
        "status": "ontvangen",
        "aanvraagnummer": f"TEST-{aanvraag_id:05d}",
        "melding": "De testaanvraag is opgeslagen."
    }), 201


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)