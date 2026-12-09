
<script setup>

import { ref } from 'vue'
import { useRouter, onBeforeRouteLeave } from 'vue-router'
import AnnuleerModal from '../Components/AnnuleerModal.vue'

const bestemdVoor = ref('mijzelf')
const ontvanger = ref('')
const afdeling = ref('')
const toelichting = ref('')
const aanvraagResultaat = ref('')
const aanvraagFout = ref('')
const verzenden = ref(false)
const toonAnnuleerModal = ref(false)
const router = useRouter()

let bestemming = '/'
let verlatenBevestigd = false
onBeforeRouteLeave((to) => {
    if (verlatenBevestigd) {
        return true
    }

    bestemming = to.fullPath
    toonAnnuleerModal.value = true

    return false
})

function bevestigAnnuleren() {
    verlatenBevestigd = true
    toonAnnuleerModal.value = false
    router.push('/')
}

const afdelingen = [
  'Magazijn',
  'Algemeen',
  'Inkoop',
  'Onderhoud gebouwen',
  'Expeditie',
  'Marketing',
  'Cilo Algemeen',
  'TH Zutphen Verkoopleiding',
  'TH Zutphen Kassa/Shop',
  'TH Zutphen Xooon',
  'TH Zutphen Verkoop',
  'TH Zutphen Algemeen/Ondersteuning',
  'TH Zutphen Feelings',
  'Service',
  'Sales Support',
  'Modern',
  'Montel',
  'Henders en Hazel Veenendaal',
  'Slaapkamer',
  'Klassiek en Comfort Vnd',
  'Verkoop Algemeen',
  'Lifestyle',
  'Etaleurs',
  'KP',
  'Boetiek',
  'Gastvrouwen',
  'TH Vnd Magazijn',
  'TH Vnd Verkoopleiding',
  'TH Vnd Kassa/Shop',
  'TH Vnd Verkoop Xooon',
  'TH Vnd Verkoop Trendhopper',
  'Boekhouding',
  'Automatisering',
  'Inkoopadministratie',
  'Planning',
  'CRC',
  'Personeel & Organisatie',
  'Modern 2',
  'Henders&Hazel',
  'Modern 1',
  'Verkoop algemeen',
  'CILO',
  'Comfort',
  'Linnenkorf',
  'Leolux',
  'Topmerken',
  'Interieuradvies'
]

let volgendeId = 2

const apparaten = ref([
  { id: 1, type: '', model: '', aantal: 1 }
])

function voegApparaatToe() {
  apparaten.value.push({
    id: volgendeId++,
    type: '',
    model: '',
    aantal: 1
  })
}

function verwijderApparaat(id) {
  if (apparaten.value.length > 1) {
    apparaten.value = apparaten.value.filter(
      apparaat => apparaat.id !== id
    )
  }
}

async function verstuurTestaanvraag() {
  aanvraagResultaat.value = ''
  aanvraagFout.value = ''

  if (
    bestemdVoor.value === 'afdeling' &&
    !afdelingen.includes(afdeling.value)
  ) {
    aanvraagFout.value = 'Selecteer een bestaande afdeling.'
    return
  }

  verzenden.value = true

  try {
    const reactie = await fetch('/api/aanvragen', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        bestemdVoor: bestemdVoor.value,
        ontvanger: ontvanger.value,
        afdeling: afdeling.value,
        apparaten: apparaten.value,
        toelichting: toelichting.value
      })
    })

    const gegevens = await reactie.json()

    if (!reactie.ok) {
      throw new Error(
        gegevens.reden || 'De aanvraag kon niet worden opgeslagen.'
      )
    }

    
verlatenBevestigd = true

await router.push({
  name: 'aanvraag-bevestiging',
  query: {
    nummer: gegevens.aanvraagnummer
  }
})


  } catch (error) {
    aanvraagFout.value =
      error.message || 'Er is een verbindingsfout opgetreden.'
  } finally {
    verzenden.value = false
  }
}

</script>

<template>
  <main class="content">
    <h1>Nieuwe aanvraag</h1>
    <p>Vraag nieuwe IT-apparatuur aan voor jezelf of je afdeling.</p>

    <form class="aanvraag-formulier" @submit.prevent="verstuurTestaanvraag">

      <!-- 1. Aanvrager -->
      <section class="form-section">
        <h2>1. Voor wie is de aanvraag?</h2>

        <div class="form-group">
          <label>Aanvrager</label>
          <p class="form-hint">
            Wordt automatisch ingevuld zodra de accountkoppeling actief is.
          </p>
        </div>

        <div class="form-group">
          <label for="bestemd-voor">Bestemd voor *</label>

          <select id="bestemd-voor" v-model="bestemdVoor">
            <option value="mijzelf">Mijzelf</option>
            <option value="medewerker">Andere medewerker</option>
            <option value="afdeling">Een afdeling</option>
          </select>
        </div>

        <div v-if="bestemdVoor === 'medewerker'" class="form-group">
          <label for="ontvanger">Naam of personeelsnummer *</label>
          <input
            id="ontvanger"
            v-model="ontvanger"
            type="text"
            placeholder="Naam of personeelsnummer"
            required
          />
        </div>

        <div v-if="bestemdVoor === 'afdeling'" class="form-group">
          <label for="afdeling">Afdeling *</label>
          
        <input
        id="afdeling"
        v-model="afdeling"
        list="afdelingen-lijst"
        placeholder="Typ om een afdeling te zoeken..."
        autocomplete="off"
        required
        />

        <datalist id="afdelingen-lijst">
        <option
            v-for="naam in afdelingen"
            :key="naam"
            :value="naam"
        />
        </datalist>

        </div>
      </section>

      <!-- 2. Apparatuur -->
      <section class="form-section">
        <h2>2. Welke apparatuur heb je nodig?</h2>

        <div
          v-for="(apparaat, index) in apparaten"
          :key="apparaat.id"
          class="apparaat-item"
        >
          <div class="apparaat-header">
            <h3>Apparaat {{ index + 1 }}</h3>

            <button
              v-if="apparaten.length > 1"
              type="button"
              class="remove-button"
              @click="verwijderApparaat(apparaat.id)"
            >
              Verwijderen
            </button>
          </div>

          <div class="form-group">
            <label :for="`type-${apparaat.id}`">
              Apparaat *
            </label>
            <input
              :id="`type-${apparaat.id}`"
              v-model="apparaat.type"
              type="text"
              placeholder="Bijvoorbeeld: laptop, monitor of iPad"
              required
            />
          </div>

          <div class="form-row">
            <div class="form-group">
              <label :for="`model-${apparaat.id}`">Model</label>
              <input
                :id="`model-${apparaat.id}`"
                v-model="apparaat.model"
                type="text"
                placeholder="Geen voorkeur"
              />
            </div>

            <div class="form-group">
              <label :for="`aantal-${apparaat.id}`">Aantal *</label>
              <input
                :id="`aantal-${apparaat.id}`"
                v-model.number="apparaat.aantal"
                type="number"
                min="1"
                step="1"
                required
              />
            </div>
          </div>
        </div>

        <button
          type="button"
          class="add-button"
          @click="voegApparaatToe"
        >
          + Apparaat toevoegen
        </button>
      </section>

      <!-- 3. Toelichting -->
      <section class="form-section">
        <h2>3. Toelichting</h2>

        <div class="form-group">
          <label for="toelichting">
            Waarom is de apparatuur nodig? *
          </label>
          <textarea
            id="toelichting"
            v-model="toelichting"
            rows="4"
            placeholder="Beschrijf kort waarom je de apparatuur nodig hebt."
            required
          ></textarea>
        </div>
      </section>

      
<div class="form-actions">
  <button
    type="button"
    class="cancel-button"
    @click="toonAnnuleerModal = true"
  >
    Annuleren
  </button>

  
<button
  type="submit"
  class="submit-button"
  :disabled="verzenden"
>
  {{ verzenden ? 'Bezig met verzenden...' : 'Aanvraag indienen' }}
</button>
</div>

<p v-if="aanvraagResultaat" role="status">
  {{ aanvraagResultaat }}
</p>

<p v-if="aanvraagFout" role="alert" style="color: var(--color-primary)">
  {{ aanvraagFout }}
</p>   
    </form>
    <AnnuleerModal
      :zichtbaar="toonAnnuleerModal"
      @sluiten="toonAnnuleerModal = false"
      @bevestigen="bevestigAnnuleren"
    />
  </main>
</template>

