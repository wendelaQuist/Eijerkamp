
from flask import Flask, render_template_string, request, redirect, url_for
import sqlite3
from pathlib import Path

app = Flask(__name__)

DATABASE = Path(__file__).resolve().parents[2] / "IT_Inventory.db"

if not DATABASE.is_file():
    raise FileNotFoundError(f"Database niet gevonden: {DATABASE}")


@app.route("/", methods=["GET", "POST"])
def home():
    with sqlite3.connect(DATABASE) as db:

        if request.method == "POST":
            merk = request.form.get("merk", "").strip()
            soort = request.form.get("soort", "").strip()

            try:
                locatie_id = int(request.form["locatie_id"])
                aantal = int(request.form["aantal"])
            except (ValueError, KeyError):
                return "Ongeldige locatie of aantal.", 400

            if not merk or not soort:
                return "Merk en type zijn verplicht.", 400

            if aantal < 0:
                return "Aantal mag niet negatief zijn.", 400

            # Check whether the location exists
            locatie = db.execute("""
                SELECT 1 FROM Locaties
                WHERE LocatieID = ?
            """, (locatie_id,)).fetchone()

            if not locatie:
                return "Locatie bestaat niet.", 400

            # Find an existing device by brand and type
            apparaten = db.execute("""
                SELECT ApparaatID
                FROM Apparaten
                WHERE LOWER(TRIM(Merk)) = LOWER(?)
                  AND LOWER(TRIM(Soort)) = LOWER(?)
            """, (merk, soort)).fetchall()

            if len(apparaten) > 1:
                return (
                    "Er bestaan meerdere apparaten met dit merk en type. "
                    "Controleer eerst de bestaande apparaten.",
                    409
                )

            if apparaten:
                apparaat_id = apparaten[0][0]
            else:
                # Create a new device
                cursor = db.execute("""
                    INSERT INTO Apparaten
                        (Merk, Soort, Categorie,
                         Subcategorie, MinimaleVoorraad)
                    VALUES (?, ?, ?, ?, ?)
                """, (merk, soort, "Overig", "", 0))

                apparaat_id = cursor.lastrowid

            # Check whether stock already exists at this location
            bestaande_voorraad = db.execute("""
                SELECT 1 FROM Voorraad
                WHERE ApparaatID = ? AND LocatieID = ?
            """, (apparaat_id, locatie_id)).fetchone()

            if bestaande_voorraad:
                db.execute("""
                    UPDATE Voorraad
                    SET Aantal = ?
                    WHERE ApparaatID = ? AND LocatieID = ?
                """, (aantal, apparaat_id, locatie_id))
            else:
                db.execute("""
                    INSERT INTO Voorraad
                        (ApparaatID, LocatieID, Aantal)
                    VALUES (?, ?, ?)
                """, (apparaat_id, locatie_id, aantal))

            db.commit()
            return redirect(url_for("home"))

        # Retrieve inventory
        voorraad = db.execute("""
            SELECT
                Apparaten.Merk,
                Apparaten.Soort,
                Locaties.Naam,
                Voorraad.Aantal
            FROM Apparaten
            LEFT JOIN Voorraad
                ON Apparaten.ApparaatID = Voorraad.ApparaatID
            LEFT JOIN Locaties
                ON Voorraad.LocatieID = Locaties.LocatieID
            ORDER BY Apparaten.Merk, Apparaten.Soort
        """).fetchall()

        # Retrieve unique brands for suggestions
        merken = db.execute("""
            SELECT DISTINCT Merk
            FROM Apparaten
            WHERE Merk IS NOT NULL AND TRIM(Merk) != ''
            ORDER BY Merk
        """).fetchall()

        # Retrieve available locations
        locaties = db.execute("""
            SELECT LocatieID, Naam
            FROM Locaties
            ORDER BY Naam
        """).fetchall()

    return render_template_string("""
        <h1>Eijerkamp IT Inventaris</h1>

        <h2>Voorraadoverzicht</h2>

        <input
            type="search"
            id="search"
            placeholder="Zoek apparaat, merk of locatie..."
        >

        <table border="1" cellpadding="10">
            <tr>
                <th>Merk</th>
                <th>Type</th>
                <th>Locatie</th>
                <th>Aantal</th>
            </tr>

            {% for merk, soort, locatie, aantal in voorraad %}
            <tr class="inventory-row">
                <td>{{ merk }}</td>
                <td>{{ soort }}</td>
                <td>{{ locatie if locatie is not none else '—' }}</td>
                <td>{{ aantal if aantal is not none else '—' }}</td>
            </tr>
            {% endfor %}
        </table>

        <h2>Voorraad toevoegen of aanpassen</h2>

        <form method="POST">

            <p>
                <label for="merk">Merk</label>
                <input
                    type="text"
                    id="merk"
                    name="merk"
                    list="merken"
                    placeholder="Zoek of typ een merk..."
                    required
                >

                <datalist id="merken">
                    {% for merk in merken %}
                    <option value="{{ merk[0] }}">
                    {% endfor %}
                </datalist>
            </p>

            <p>
                <label for="soort">Type / Model</label>
                <input
                    type="text"
                    id="soort"
                    name="soort"
                    placeholder="Bijv. MK295"
                    required
                >
            </p>

            <p>
                <label for="locatie">Locatie</label>
                <select id="locatie" name="locatie_id" required>
                    {% for id, naam in locaties %}
                    <option value="{{ id }}">{{ naam }}</option>
                    {% endfor %}
                </select>
            </p>

            <p>
                <label for="aantal">Aantal (nieuw totaal)</label>
                <input
                    type="number"
                    id="aantal"
                    name="aantal"
                    min="0"
                    required
                >
            </p>

            <button type="submit">Opslaan</button>

        </form>

        <script>
            document.getElementById("search").addEventListener(
                "input", function() {
                    const zoekterm = this.value.toLowerCase();

                    document.querySelectorAll(".inventory-row")
                        .forEach(row => {
                            row.style.display =
                                row.textContent.toLowerCase()
                                    .includes(zoekterm) ? "" : "none";
                        });
                }
            );
        </script>
    """, voorraad=voorraad, merken=merken, locaties=locaties)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1")
