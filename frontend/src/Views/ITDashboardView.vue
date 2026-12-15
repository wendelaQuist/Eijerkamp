
<script setup>
import { ref, computed, onMounted } from 'vue'

const aanvragen = ref([])
const zoekterm = ref('')
const laden = ref(true)
const foutmelding = ref('')

const gefilterdeAanvragen = computed(() => {
  const zoek = zoekterm.value.toLowerCase().trim()

  return aanvragen.value.filter(aanvraag => {
    const apparaten = aanvraag.apparaten
      .map(apparaat => `${apparaat.type} ${apparaat.model || ''}`)
      .join(' ')

    return [
      aanvraag.aanvraagnummer,
      aanvraag.bestemdVoor,
      apparaten,
      aanvraag.status
    ].join(' ').toLowerCase().includes(zoek)
  })
})

function formatDatum(datum) {
  return new Date(datum).toLocaleString('nl-NL', {
    dateStyle: 'medium',
    timeStyle: 'short'
  })
}

async function laadAanvragen() {
  laden.value = true
  foutmelding.value = ''

  try {
    const reactie = await fetch('/api/test-aanvragen')

    if (!reactie.ok) {
      throw new Error('Aanvragen ophalen is mislukt.')
    }

    aanvragen.value = await reactie.json()
  } catch (error) {
    foutmelding.value = error.message
  } finally {
    laden.value = false
  }
}

onMounted(laadAanvragen)
</script>

<template>
  <main class="content">
    <div class="dashboard-header">
      <div>
        <h1>IT Dashboard</h1>
        <p>Beheer en bekijk ingediende aanvragen.</p>
      </div>
      <span class="test-label">Testomgeving</span>
    </div>

    <section class="dashboard-stat">
      <span>Opgeslagen testaanvragen</span>
      <strong>{{ aanvragen.length }}</strong>
    </section>

    <section class="dashboard-panel">
      <div class="dashboard-toolbar">
        <h2>Aanvragenoverzicht</h2>

        <input
          v-model="zoekterm"
          type="search"
          placeholder="Zoek op nummer of apparaat..."
          aria-label="Zoek aanvragen"
        />
      </div>

      <p v-if="laden">Aanvragen laden...</p>

      <div v-else-if="foutmelding" role="alert">
        <p>{{ foutmelding }}</p>
        <button type="button" @click="laadAanvragen">
          Opnieuw proberen
        </button>
      </div>

      <p v-else-if="gefilterdeAanvragen.length === 0">
        Geen aanvragen gevonden.
      </p>

      <div v-else class="dashboard-table-wrapper">
        <table class="dashboard-table">
          <thead>
            <tr>
              <th>Aanvraagnummer</th>
              <th>Datum</th>
              <th>Aanvrager</th>
              <th>Bestemd voor</th>
              <th>Status</th>
              <th>Details</th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="aanvraag in gefilterdeAanvragen"
              :key="aanvraag.aanvraagnummer"
            >
              <td>
                <strong>{{ aanvraag.aanvraagnummer }}</strong>
              </td>

              <td>{{ formatDatum(aanvraag.datum) }}</td>

              <td>
                {{ aanvraag.aanvrager?.naam || 'Nog niet gekoppeld' }}
              </td>

              <td>{{ aanvraag.bestemdVoor }}</td>

              <td>
                <span class="status-label">
                  {{ aanvraag.status }}
                </span>
              </td>

              <td>
                <RouterLink
                  :to="{
                    name: 'aanvraag-details',
                    params: {
                      id: Number(aanvraag.aanvraagnummer.split('-')[1])
                    }
                  }"
                  class="dashboard-detail-link"
                >
                  Bekijken
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </main>
</template>

<style scoped>
.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
}

.test-label {
  background: #f0f0f0;
  color: #555;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 0.8rem;
}

.dashboard-stat,
.dashboard-panel {
  background: var(--color-white);
  border: 1px solid #e8e8e8;
  border-radius: 12px;
  padding: 24px;
  margin-top: 24px;
}

.dashboard-stat {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 240px;
}

.dashboard-stat strong {
  font-size: 2rem;
  color: var(--color-primary);
}

.dashboard-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
}

.dashboard-toolbar h2 {
  margin: 0;
  font-size: 1.15rem;
}

.dashboard-toolbar input {
  padding: 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font: inherit;
}

.dashboard-table-wrapper {
  overflow-x: auto;
}

.dashboard-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.dashboard-table th,
.dashboard-table td {
  padding: 16px 12px;
  border-bottom: 1px solid #eee;
  vertical-align: top;
}

.dashboard-table th {
  color: #666;
  font-size: 0.85rem;
}

.status-label {
  display: inline-block;
  background: #f0f0f0;
  border-radius: 6px;
  padding: 6px 10px;
  font-size: 0.8rem;
  white-space: nowrap;
}

.dashboard-details {
  min-width: 180px;
  line-height: 1.5;
}

.dashboard-details ul {
  padding-left: 20px;
}

.dashboard-details p {
  overflow-wrap: anywhere;
}

summary {
  color: var(--color-primary);
  cursor: pointer;
}

@media (max-width: 640px) {
  .dashboard-header,
  .dashboard-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .dashboard-toolbar input {
    width: 100%;
    box-sizing: border-box;
  }
}
.dashboard-detail-link {
  color: var(--color-primary);
  font-weight: 600;
  text-decoration: none;
}

.dashboard-detail-link:hover {
  text-decoration: underline;
}
</style>
