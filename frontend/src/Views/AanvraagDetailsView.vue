<script setup>

import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const aanvraag = ref(null)

/*
 * Berekent de totale investeringswaarde van alle IT-voorstellen.
 *
 * Per voorstel:
 * - Zoek het bijbehorende apparaat in de oorspronkelijke aanvraag.
 * - Vermenigvuldig de prijs per stuk met het aangevraagde aantal.
 * - Tel alle bedragen bij elkaar op.
 *
 * We rekenen in centen om afrondingsproblemen te voorkomen.
 * 'computed' zorgt ervoor dat Vue het totaal automatisch
 * opnieuw berekent wanneer een voorstel wordt opgeslagen.
 */
const totaalInvesteringCent = computed(() => {
  const apparaten = aanvraag.value?.apparaten ?? []

  return itVoorstellen.value.reduce((totaal, voorstel) => {
    const aantal = apparaten[voorstel.apparaat_index]?.aantal ?? 0

    return totaal + voorstel.prijs_cent * aantal
  }, 0)
})

/*
 * Controleert of IT voor alle aangevraagde apparaten
 * een voorstel heeft opgeslagen.
 *
 * Als er nog voorstellen ontbreken, tonen we straks
 * 'Tussentotaal' in plaats van 'Totale investering'.
 */
const alleApparatenBeoordeeld = computed(() => {
  const apparaten = aanvraag.value?.apparaten ?? []

  return apparaten.length > 0 && apparaten.every((apparaat, index) =>
    itVoorstellen.value.some(
      voorstel => voorstel.apparaat_index === index
    )
  )
})

const itVoorstellen = ref([])
// Bewaart de invoervelden voor ieder aangevraagd apparaat.
// De formulieren worden gevuld zodra de aanvraag is opgehaald.
const itFormulieren = ref([])
// Houdt bij welk apparaat momenteel wordt opgeslagen.
// Hiermee voorkomen we meerdere gelijktijdige opslagpogingen.
const opslaanIndex = ref(null)
// Bewaart per apparaat de succesmelding of foutmelding.
const opslagMeldingen = ref({})
const laden = ref(true)
const foutmelding = ref('')

async function laadAanvraag() {
  // Geef aan dat we de aanvraaggegevens aan het laden zijn.
  // Verwijder eventuele foutmeldingen van een eerdere poging.
  laden.value = true
  foutmelding.value = ''
  itVoorstellen.value = []
  try {
    // STAP 1: Oorspronkelijke aanvraag ophalen.
    // Het aanvraagnummer komt uit de URL van de pagina.
    const reactie = await fetch(
      `/api/test-aanvragen/${route.params.id}`
    )
    // Zet het antwoord van Flask om naar JavaScript-gegevens.
    const gegevens = await reactie.json()
    // Controleer of de aanvraag succesvol is opgehaald.
    if (!reactie.ok) {
      throw new Error(
        gegevens.reden || 'De aanvraag kon niet worden opgehaald.'
      )
    }
    // Sla de aanvraag op zodat Vue deze kan weergeven.
    aanvraag.value = gegevens
    // STAP 2: De bijbehorende IT-voorstellen ophalen.
    // Deze staan apart in de database en bevatten onder
    // andere het gekozen model, de productlink en de prijs.
    const voorstellenReactie = await fetch(
      `/api/test-aanvragen/${route.params.id}/it-voorstellen`
    )
    // Zet ook dit antwoord om naar JavaScript-gegevens.
    const voorstellenGegevens = await voorstellenReactie.json()
    // Controleer of de voorstellen succesvol zijn opgehaald.
    if (!voorstellenReactie.ok) {
      throw new Error(
        voorstellenGegevens.reden ||
        'De IT-voorstellen konden niet worden opgehaald.'
      )
    }
    // Bewaar de IT-voorstellen in een aparte variabele.
    // Als IT nog niets heeft ingevuld, is dit een lege lijst.
    itVoorstellen.value = voorstellenGegevens.voorstellen
    // Maak voor ieder aangevraagd apparaat een invulformulier.
    // Heeft IT eerder al een voorstel opgeslagen?
    // Dan vullen we het formulier met die bestaande gegevens.
    // Zo kan IT een voorstel later eenvoudig wijzigen.
    itFormulieren.value = aanvraag.value.apparaten.map((apparaat, index) => {
      const bestaandVoorstel = itVoorstellen.value.find(
        voorstel => voorstel.apparaat_index === index
      )
      return {
        gekozen_model: bestaandVoorstel?.gekozen_model || '',
        productlink: bestaandVoorstel?.productlink || '',
        // De database gebruikt centen, maar IT voert euro's in.
        // Bijvoorbeeld: 125000 cent wordt "1250.00".
        prijs_euro: bestaandVoorstel
          ? (bestaandVoorstel.prijs_cent / 100).toFixed(2)
          : '',
        toelichting: bestaandVoorstel?.toelichting || ''
      }
    })
  } catch (error) {
    // Toon een foutmelding als een van de API-aanroepen mislukt.
    foutmelding.value = error.message
  } finally {
    // Stop de laadmelding, ongeacht of het gelukt is.
    laden.value = false
  }
}

async function opslaanItVoorstel(index) {
  // Haal het formulier op van het apparaat dat IT wil beoordelen.
  const formulier = itFormulieren.value[index]
  // Accepteer zowel een komma als een punt als decimaalteken.
  // Bijvoorbeeld: "1250,50" en "1250.50" zijn beide geldig.
  const prijsTekst = String(formulier.prijs_euro)
    .trim()
    .replace(',', '.')
  // Controleer of de prijs een geldig positief bedrag is
  // met maximaal twee decimalen.
  if (!/^\d+(\.\d{1,2})?$/.test(prijsTekst)) {
    opslagMeldingen.value[index] = 'Vul een geldige prijs in.'
    return
  }
  // Controleer of model en productlink zijn ingevuld.
  if (!formulier.gekozen_model.trim() || !formulier.productlink.trim()) {
    opslagMeldingen.value[index] = 'Vul een model en productlink in.'
    return
  }
  // Zet euro's om naar centen voor opslag in SQLite.
  const prijsCent = Math.round(Number(prijsTekst) * 100)
  opslaanIndex.value = index
  opslagMeldingen.value[index] = ''
  try {
    // Verstuur het voorstel naar onze bestaande Flask-API.
    // De apparaatindex bepaalt bij welk aangevraagd apparaat
    // dit voorstel hoort.
    const reactie = await fetch(
      `/api/test-aanvragen/${route.params.id}/it-voorstel`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          apparaat_index: index,
          gekozen_model: formulier.gekozen_model.trim(),
          productlink: formulier.productlink.trim(),
          prijs_cent: prijsCent,
          toelichting: formulier.toelichting
        })
      }
    )
    const resultaat = await reactie.json()
    // Laat een foutmelding zien als Flask het voorstel afwijst.
    if (!reactie.ok) {
      throw new Error(resultaat.reden || 'Opslaan is mislukt.')
    }
    
    // Haal na het opslaan alle IT-voorstellen opnieuw op.
    // Zo gebruiken we de gegevens die daadwerkelijk in de
    // database staan, in plaats van alleen lokale formulierwaarden.
    const voorstellenReactie = await fetch(
      `/api/test-aanvragen/${route.params.id}/it-voorstellen`,
      { cache: 'no-store' }
    )

    // Controleer of het vernieuwen van de voorstellen is gelukt.
    if (!voorstellenReactie.ok) {
      throw new Error(
        'Het voorstel is opgeslagen, maar het overzicht kon niet worden vernieuwd.'
      )
    }

    // Zet het antwoord van Flask om naar JavaScript-gegevens.
    const voorstellenGegevens = await voorstellenReactie.json()

    // Controleer of de API daadwerkelijk een lijst terugstuurt.
    if (!Array.isArray(voorstellenGegevens.voorstellen)) {
      throw new Error('Ongeldige gegevens ontvangen van de server.')
    }

    // Vervang de volledige lijst door de actuele databasegegevens.
    // Hierdoor berekent Vue het investeringsbedrag opnieuw.
    itVoorstellen.value = voorstellenGegevens.voorstellen

    opslagMeldingen.value[index] = 'Voorstel opgeslagen.'
  } catch (error) {
    // Toon de foutmelding bij het juiste apparaat.
    opslagMeldingen.value[index] = error.message
  } finally {
    // Schakel de opslagknop weer in.
    opslaanIndex.value = null
  }
}

function formatDatum(datum) {
  return new Date(datum).toLocaleString('nl-NL', {
    dateStyle: 'long',
    timeStyle: 'short'
  })
}

function formatBestemming(type) {
  const namen = {
    mijzelf: 'Mijzelf',
    medewerker: 'Andere medewerker',
    afdeling: 'Afdeling'
  }
  return namen[type] || type || 'Onbekend'
}

onMounted(laadAanvraag)
</script>

<template>
  <main class="content">
    <RouterLink to="/it-dashboard" class="details-back">
      ← Terug naar aanvragen
    </RouterLink>
    <p v-if="laden">Aanvraag laden...</p>
    <section v-else-if="foutmelding" class="details-card">
      <h2>Aanvraag niet beschikbaar</h2>
      <p role="alert">{{ foutmelding }}</p>
      <button type="button" class="details-retry" @click="laadAanvraag">
        Opnieuw proberen
      </button>
    </section>
    <template v-else-if="aanvraag">
      <div class="details-heading">
        <div>
          <h1>Aanvraag {{ aanvraag.aanvraagnummer }}</h1>
          <p>Ingediend op {{ formatDatum(aanvraag.datum) }}</p>
        </div>
        <span class="details-status">
          {{ aanvraag.status }}
        </span>
      </div>
      <!-- Gegevens van de aanvraag -->
      <section class="details-card">
        <h2>Aanvraaggegevens</h2>
        <div class="details-grid">
          <div>
            <span class="details-label">Bestemd voor</span>
            <strong>{{ formatBestemming(aanvraag.bestemdVoor) }}</strong>
          </div>
          <div v-if="aanvraag.ontvanger">
            <span class="details-label">Medewerker</span>
            <strong>{{ aanvraag.ontvanger }}</strong>
          </div>
          <div v-if="aanvraag.afdeling">
            <span class="details-label">Afdeling</span>
            <strong>{{ aanvraag.afdeling }}</strong>
          </div>
          <div>
            <span class="details-label">Aanvraagnummer</span>
            <strong>{{ aanvraag.aanvraagnummer }}</strong>
          </div>
        </div>
      </section>
      <!-- Aangevraagde apparatuur -->
      <section class="details-card">
        <h2>Aangevraagde apparatuur</h2>
        <div
          v-for="(apparaat, index) in aanvraag.apparaten"
          :key="index"
          class="details-product"
        >
          <div>
            <strong>{{ apparaat.type }}</strong>
            <p>Model: {{ apparaat.model || 'Geen voorkeur' }}</p>
          </div>
          <span class="details-quantity">
            {{ apparaat.aantal }}×
          </span>
        </div>
      </section>

      <!-- Beoordeling door IT -->
      <section class="details-card">
        <h2>Beoordeling door IT</h2>
        <!--
          Wanneer IT nog geen voorstel heeft opgeslagen,
          tonen we een melding in plaats van een leeg overzicht.
        -->
        <p
          v-if="itVoorstellen.length === 0"
          class="details-description"
        >
          Er is nog geen IT-voorstel opgeslagen.
        </p>
        <!--
          Een aanvraag kan meerdere apparaten bevatten.
          Voor ieder apparaat waarvoor IT een voorstel heeft
          opgeslagen, tonen we de bijbehorende gegevens.
        -->
        <div v-else>
          <div
            v-for="voorstel in itVoorstellen"
            :key="voorstel.apparaat_index"
            class="details-product"
          >
            <div>
              <!--
                Toon het oorspronkelijke apparaattype,
                zodat duidelijk is bij welk apparaat
                het voorstel hoort.
              -->
              <strong>
                {{ aanvraag.apparaten[voorstel.apparaat_index]?.type || 'Apparaat' }}
              </strong>
              <!-- Het model dat IT heeft geselecteerd. -->
              <p>Gekozen model: {{ voorstel.gekozen_model }}</p>
              <!--
                Toon de productlink als een duidelijke actie in plaats van
                een lange URL. De productpagina opent in een nieuw tabblad,
                zodat de aanvraag open blijft staan.
                Alleen http- en https-links worden klikbaar gemaakt.
              -->
              <p v-if="voorstel.productlink">
                Product:
                <a
                  v-if="voorstel.productlink.startsWith('https://') ||
                        voorstel.productlink.startsWith('http://')"
                  :href="voorstel.productlink"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Link
                </a>
                <span v-else>Ongeldige productlink</span>
              </p>
              <!--
                De opgeslagen prijs is de inkoopprijs van één apparaat.
                De database bewaart dit bedrag in centen.
                We tonen daarnaast de totale investering:
                prijs per stuk × aangevraagd aantal.
              -->
              <p>
                Prijs per stuk:
                {{ (voorstel.prijs_cent / 100).toLocaleString('nl-NL', {
                  style: 'currency',
                  currency: 'EUR'
                }) }}
              </p>
              <p>
                Aantal:
                {{ aanvraag.apparaten[voorstel.apparaat_index].aantal }}
              </p>
              <p>
                <strong>
                  Totaalprijs:
                  {{
                    (
                      voorstel.prijs_cent *
                      aanvraag.apparaten[voorstel.apparaat_index].aantal / 100
                    ).toLocaleString('nl-NL', {
                      style: 'currency',
                      currency: 'EUR'
                    })
                  }}
                </strong>
              </p>
              <!-- Alleen weergeven als IT een toelichting heeft ingevuld. -->
              <p v-if="voorstel.toelichting">
                Toelichting IT: {{ voorstel.toelichting }}
              </p>
            </div>
          </div>
        </div>
      </section>

      
      <!--
        TOTALE INVESTERINGSWAARDE

        Tel de inkoopprijzen van alle opgeslagen IT-voorstellen op.
        Hierbij wordt rekening gehouden met het aangevraagde aantal.

        Als nog niet ieder apparaat een voorstel heeft,
        tonen we 'Tussentotaal' om verwarring te voorkomen.

        Het bedrag wordt automatisch bijgewerkt wanneer IT
        een voorstel toevoegt of wijzigt.
      -->
      <section
        v-if="itVoorstellen.length > 0"
        class="details-card"
      >
        <h2>
          {{ alleApparatenBeoordeeld
            ? 'Totale investering'
            : 'Tussentotaal'
          }}
        </h2>

        <!--
          De berekening gebeurt in centen.
          Voor de weergave zetten we het bedrag om naar euro's.
        -->
        <h3>
          {{ (totaalInvesteringCent / 100).toLocaleString('nl-NL', {
            style: 'currency',
            currency: 'EUR'
          }) }}
        </h3>

        <!-- Waarschuwing wanneer nog niet alle voorstellen bestaan. -->
        <p
          v-if="!alleApparatenBeoordeeld"
          class="details-description"
        >
          Nog niet voor alle aangevraagde apparaten is een
          IT-voorstel opgeslagen.
        </p>
      </section>


      <!-- Formulieren voor het toevoegen of wijzigen van IT-voorstellen -->
      <section class="details-card">
        <h2>Beoordeling door IT</h2>
        <!-- Maak voor ieder aangevraagd apparaat een eigen formulier. -->
        <div
          v-for="(apparaat, index) in aanvraag.apparaten"
          :key="index"
          class="details-it-form"
        >
          <h3>{{ apparaat.type }} ({{ apparaat.aantal }}×)</h3>
          <!-- Voorkom dat het formulier de pagina herlaadt. -->
          <form
            v-if="itFormulieren[index]"
            @submit.prevent="opslaanItVoorstel(index)"
          >
            <div class="details-grid">
              <label>
                <span class="details-label">Gekozen model</span>
                <input
                  v-model="itFormulieren[index].gekozen_model"
                  type="text"
                  required
                  placeholder="Bijvoorbeeld: Lenovo ThinkPad"
                />
              </label>
              <label>
                <span class="details-label">Productlink</span>
                <input
                  v-model="itFormulieren[index].productlink"
                  type="url"
                  required
                  placeholder="https://www.azerty.nl/product"
                />
              </label>
              <label>
                <span class="details-label">Inkoopprijs per stuk (€)</span>
                <input
                  v-model="itFormulieren[index].prijs_euro"
                  type="text"
                  inputmode="decimal"
                  required
                  placeholder="0,00"
                />
              </label>
              <label>
                <span class="details-label">Toelichting IT</span>
                <textarea
                  v-model="itFormulieren[index].toelichting"
                  rows="3"
                  placeholder="Waarom is dit apparaat gekozen?"
                ></textarea>
              </label>
            </div>
            <!-- Alleen de knop van het betreffende apparaat uitschakelen. -->
            <button
              type="submit"
              class="details-retry"
              :disabled="opslaanIndex !== null"
            >
              {{ opslaanIndex === index ? 'Opslaan...' : 'Voorstel opslaan' }}
            </button>
            <!-- Toon het resultaat van de opslagpoging. -->
            <p v-if="opslagMeldingen[index]" role="status">
              {{ opslagMeldingen[index] }}
            </p>
          </form>
        </div>
      </section>
    </template>
  </main>
</template>
