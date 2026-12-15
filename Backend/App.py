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
        # Tabel voor aanvragen
        conn.execute("""
            CREATE TABLE IF NOT EXISTS aanvragen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aangemaakt_op TEXT NOT NULL,
                gegevens TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'In behandeling bij IT'
            )
        """)

        # DATABASEMIGRATIE
        # Oudere versies van de testdatabase gebruiken de kolom
        # 'leverancier'. Hierin staan inmiddels productlinks.
        #
        # We hernoemen deze kolom naar 'productlink', zodat de
        # opgeslagen gegevens behouden blijven.
        #
        # De controle voorkomt dat we bij iedere herstart
        # opnieuw proberen dezelfde kolom te hernoemen.
        kolommen_voorstellen = {
            rij[1] for rij in conn.execute(
                "PRAGMA table_info(it_voorstellen)"
            )
        }

        if (
            "leverancier" in kolommen_voorstellen
            and "productlink" not in kolommen_voorstellen
        ):
            conn.execute("""
                ALTER TABLE it_voorstellen
                RENAME COLUMN leverancier TO productlink
            """)

        # Bestaande database bijwerken indien nodig
        kolommen = {
            rij[1] for rij in conn.execute(
                "PRAGMA table_info(aanvragen)"
            )
        }

        if "status" not in kolommen:
            conn.execute("""
                ALTER TABLE aanvragen
                ADD COLUMN status TEXT NOT NULL
                DEFAULT 'In behandeling bij IT'
            """)

        # Tabel voor voorstellen van IT
        conn.execute("""
            CREATE TABLE IF NOT EXISTS it_voorstellen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aanvraag_id INTEGER NOT NULL,
                apparaat_index INTEGER NOT NULL,
                gekozen_model TEXT NOT NULL,
                productlink TEXT NOT NULL,
                prijs_cent INTEGER NOT NULL,
                toelichting TEXT,
                UNIQUE (aanvraag_id, apparaat_index)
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

@app.get("/api/test-aanvragen")
def overzicht_testaanvragen():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rijen = conn.execute("""
            SELECT id, aangemaakt_op, gegevens, status
            FROM aanvragen
            ORDER BY id DESC
        """).fetchall()

    aanvragen = []

    for rij in rijen:
        gegevens = json.loads(rij["gegevens"])

        aanvragen.append({
            "aanvraagnummer": f"TEST-{rij['id']:05d}",
            "datum": rij["aangemaakt_op"],
            "bestemdVoor": gegevens.get("bestemdVoor"),
            "apparaten": gegevens.get("apparaten", []),
            "toelichting": gegevens.get("toelichting", ""),
            "status": rij["status"]
        })

    return jsonify(aanvragen)


@app.get("/api/test-aanvragen/<int:aanvraag_id>")
def details_testaanvraag(aanvraag_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        aanvraag = conn.execute("""
            SELECT id, aangemaakt_op, gegevens, status
            FROM aanvragen
            WHERE id = ?
        """, (aanvraag_id,)).fetchone()

    if aanvraag is None:
        return jsonify({
            "reden": "Deze aanvraag bestaat niet."
        }), 404

    gegevens = json.loads(aanvraag["gegevens"])

    return jsonify({
        "aanvraagnummer": f"TEST-{aanvraag['id']:05d}",
        "datum": aanvraag["aangemaakt_op"],
        "bestemdVoor": gegevens.get("bestemdVoor", ""),
        "ontvanger": gegevens.get("ontvanger", ""),
        "afdeling": gegevens.get("afdeling", ""),
        "apparaten": gegevens.get("apparaten", []),
        "toelichting": gegevens.get("toelichting", ""),
        "status": aanvraag["status"]
    })

@app.post("/api/test-aanvragen/<int:aanvraag_id>/it-voorstel")
def opslaan_it_voorstel(aanvraag_id):
    """
    Slaat het apparatuurvoorstel van IT op bij een bestaande aanvraag.

    Een medewerker geeft aan welke apparatuur nodig is.
    IT kiest vervolgens een geschikt model en productlink
    en legt de bijbehorende inkoopprijs vast.

    Het oorspronkelijke verzoek van de medewerker blijft behouden.

    LET OP:
    Deze API is voorlopig uitsluitend bedoeld voor lokale tests.
    Authenticatie en IT-autorisatie moeten nog worden toegevoegd.
    """

    # Lees de JSON-gegevens die de frontend naar Flask verstuurt.
    # Als er geen geldig JSON-object is ontvangen, stoppen we.
    gegevens = request.get_json(silent=True)

    if not isinstance(gegevens, dict):
        return jsonify({
            "reden": "Ongeldige gegevens."
        }), 400

    # Haal de afzonderlijke velden uit het ontvangen JSON-object.
    #
    # apparaat_index:
    #   Positie van het apparaat in de oorspronkelijke aanvraag.
    #   Het eerste apparaat heeft index 0, het tweede index 1.
    #
    # gekozen_model:
    #   Het apparaat dat IT daadwerkelijk wil aanschaffen.
    #
    # productlink:
    #   De productlink waarbij IT het apparaat wil bestellen.
    #
    # prijs_cent:
    #   De inkoopprijs in centen, bijvoorbeeld 125000 = € 1.250.
    #   We gebruiken gehele getallen om afrondingsproblemen
    #   met geldbedragen te voorkomen.
    #
    # toelichting:
    #   Eventuele uitleg waarom IT dit model heeft gekozen.
    apparaat_index = gegevens.get("apparaat_index")
    model = gegevens.get("gekozen_model")
    productlink = gegevens.get("productlink")
    prijs_cent = gegevens.get("prijs_cent")
    toelichting = gegevens.get("toelichting", "")

    # Controleer of alle verplichte gegevens correct zijn ingevuld.
    #
    # We controleren expliciet op int, omdat Python een boolean
    # ook als een soort integer beschouwt.
    #
    # Een lege modelnaam of productlink is niet toegestaan.
    # Negatieve prijzen en ongeldige apparaatposities ook niet.
    if (
        type(apparaat_index) is not int
        or apparaat_index < 0
        or not isinstance(model, str)
        or not model.strip()
        or not isinstance(productlink, str)
        or not productlink.strip()
        or type(prijs_cent) is not int
        or prijs_cent < 0
        or not isinstance(toelichting, str)
    ):
        return jsonify({
            "reden": "Controleer de ingevulde velden."
        }), 400

    # Open een verbinding met de lokale SQLite-testdatabase.
    #
    # De with-constructie zorgt ervoor dat wijzigingen bij
    # een succesvolle uitvoering worden vastgelegd.
    # Bij een databasefout wordt de transactie teruggedraaid.
    with sqlite3.connect(DB_PATH) as conn:

        # Controleer eerst of de aanvraag daadwerkelijk bestaat.
        # We halen de originele aanvraaggegevens op om te bepalen
        # hoeveel apparaten de medewerker heeft aangevraagd.
        aanvraag = conn.execute(
            "SELECT gegevens FROM aanvragen WHERE id = ?",
            (aanvraag_id,)
        ).fetchone()

        if aanvraag is None:
            return jsonify({
                "reden": "Aanvraag niet gevonden."
            }), 404

        # De oorspronkelijke aanvraag is opgeslagen als JSON-tekst.
        # Zet deze terug om naar Python-gegevens.
        apparaten = json.loads(aanvraag[0]).get("apparaten", [])

        # Controleer of IT een bestaand apparaat binnen de aanvraag
        # probeert te beoordelen.
        #
        # Voorbeeld:
        # Een aanvraag bevat twee apparaten met index 0 en 1.
        # Een voorstel voor index 2 mag niet worden opgeslagen.
        if apparaat_index >= len(apparaten):
            return jsonify({
                "reden": "Apparaat niet gevonden."
            }), 404

        # Sla het voorstel van IT op in de aparte tabel.
        #
        # Bestaat er nog geen voorstel voor dit apparaat?
        # Dan wordt een nieuwe rij toegevoegd.
        #
        # Bestaat er al wel een voorstel?
        # Dan worden de gegevens van dat voorstel bijgewerkt.
        #
        # De UNIQUE-regel in de database zorgt ervoor dat
        # er maximaal één actueel voorstel per apparaat bestaat.
        conn.execute("""
            INSERT INTO it_voorstellen (
                aanvraag_id,
                apparaat_index,
                gekozen_model,
                productlink,
                prijs_cent,
                toelichting
            )
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(aanvraag_id, apparaat_index)
            DO UPDATE SET
                gekozen_model = excluded.gekozen_model,
                productlink = excluded.productlink,
                prijs_cent = excluded.prijs_cent,
                toelichting = excluded.toelichting
        """, (
            aanvraag_id,
            apparaat_index,
            model.strip(),
            productlink.strip(),
            prijs_cent,
            toelichting
        ))

    # Geef de frontend een JSON-bevestiging.
    # HTTP-status 200 betekent dat de bewerking is geslaagd.
    return jsonify({
        "status": "IT-voorstel opgeslagen"
    }), 200


@app.get("/api/test-aanvragen/<int:aanvraag_id>/it-voorstellen")
def ophalen_it_voorstellen(aanvraag_id):
    """
    Haalt de opgeslagen IT-voorstellen op voor één aanvraag.

    Een aanvraag kan meerdere apparaten bevatten.
    Voor ieder apparaat kan IT een afzonderlijk voorstel
    vastleggen met een gekozen model, productlink en prijs.

    De voorstellen worden apart opgehaald, zodat we ze
    niet automatisch meesturen met gewone aanvraaggegevens.

    LET OP:
    Deze route is alleen voor de lokale testomgeving.
    IT-autorisatie ontbreekt nog en moet worden toegevoegd
    voordat echte inkoopprijzen verwerkt mogen worden.
    """

    # Open de lokale SQLite-testdatabase.
    # sqlite3.Row maakt het mogelijk om kolomnamen te gebruiken
    # in plaats van numerieke posities zoals rij[0] of rij[1].
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        # Controleer eerst of het opgegeven aanvraagnummer bestaat.
        # Zonder bestaande aanvraag heeft het geen zin om
        # bijbehorende IT-voorstellen op te halen.
        aanvraag = conn.execute(
            "SELECT id FROM aanvragen WHERE id = ?",
            (aanvraag_id,)
        ).fetchone()

        if aanvraag is None:
            return jsonify({
                "reden": "Aanvraag niet gevonden."
            }), 404

        # Haal alle IT-voorstellen voor deze aanvraag op.
        #
        # We sorteren op apparaat_index, zodat de voorstellen
        # in dezelfde volgorde staan als de oorspronkelijke
        # apparaten in de aanvraag.
        rijen = conn.execute("""
            SELECT
                apparaat_index,
                gekozen_model,
                productlink,
                prijs_cent,
                toelichting
            FROM it_voorstellen
            WHERE aanvraag_id = ?
            ORDER BY apparaat_index
        """, (aanvraag_id,)).fetchall()

    # Zet de SQLite-resultaten om naar een lijst met dictionaries.
    # Flask kan deze vervolgens als JSON naar Vue terugsturen.
    voorstellen = []

    for rij in rijen:
        voorstellen.append({
            "apparaat_index": rij["apparaat_index"],
            "gekozen_model": rij["gekozen_model"],
            "productlink": rij["productlink"],
            "prijs_cent": rij["prijs_cent"],
            "toelichting": rij["toelichting"]
        })

    # Geef het aanvraagnummer en de gevonden voorstellen terug.
    #
    # Als IT nog geen voorstellen heeft opgeslagen,
    # ontvangt de frontend een lege lijst: [].
    # Dit is geen fout; het betekent dat IT nog moet beginnen.
    return jsonify({
        "aanvraagnummer": f"TEST-{aanvraag_id:05d}",
        "voorstellen": voorstellen
    }), 200


@app.patch("/api/test-aanvragen/<int:aanvraag_id>/status")
def wijzig_aanvraagstatus(aanvraag_id):
    """
    Wijzigt de status van een bestaande testaanvraag.

    IT mag een aanvraag handmatig op 'Wacht op informatie'
    zetten en daarna weer in behandeling nemen.

    Andere statussen worden later via hun eigen acties
    ingesteld, bijvoorbeeld na goedkeuring of bestelling.

    LET OP: Deze route is alleen bedoeld voor lokale tests.
    Authenticatie en IT-autorisatie ontbreken nog.
    """

    # Lees de nieuwe status uit het verzoek van de frontend.
    gegevens = request.get_json(silent=True)

    if not isinstance(gegevens, dict):
        return jsonify({
            "reden": "Ongeldige aanvraaggegevens."
        }), 400

    nieuwe_status = gegevens.get("status")

    # Alleen deze twee bestaande statussen mogen door IT
    # handmatig worden geselecteerd.
    handmatige_statussen = (
        "In behandeling bij IT",
        "Wacht op informatie"
    )

    # Controleer of de ontvangen status is toegestaan.
    if nieuwe_status not in handmatige_statussen:
        return jsonify({
            "reden": "Deze status kan niet handmatig worden ingesteld."
        }), 400

    # Open de testdatabase en zoek de betreffende aanvraag.
    with sqlite3.connect(DB_PATH) as conn:
        aanvraag = conn.execute(
            "SELECT status FROM aanvragen WHERE id = ?",
            (aanvraag_id,)
        ).fetchone()

        # Voorkom wijzigingen aan niet-bestaande aanvragen.
        if aanvraag is None:
            return jsonify({
                "reden": "Aanvraag niet gevonden."
            }), 404

        # Voorkom dat een aanvraag die al verder in het proces
        # zit teruggezet wordt naar de eerste IT-beoordeling.
        huidige_status = aanvraag[0]

        if huidige_status not in handmatige_statussen:
            return jsonify({
                "reden": "Deze aanvraag kan niet meer handmatig worden teruggezet."
            }), 409

        # Sla de nieuwe status definitief op.
        conn.execute("""
            UPDATE aanvragen
            SET status = ?
            WHERE id = ?
        """, (nieuwe_status, aanvraag_id))

    # Geef de opgeslagen status terug aan de frontend.
    return jsonify({
        "aanvraagnummer": f"TEST-{aanvraag_id:05d}",
        "status": nieuwe_status,
        "melding": "Status succesvol bijgewerkt."
    }), 200

init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)