
<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
const aanvraagnummer = route.query.nummer
</script>

<template>
  <main class="content">
    <div class="aanvraag-formulier">
      <section class="form-section">
        <h1>Testaanvraag ontvangen!</h1>

        <p>
          Je aanvraag is succesvol opgeslagen
          en wordt tijdens deze testfase nog niet
          door IT verwerkt.
        </p>

        <div v-if="aanvraagnummer" class="apparaat-item">
          <h3>Aanvraagnummer</h3>
          <p>{{ aanvraagnummer }}</p>
        </div>

        <p>
          Bewaar je aanvraagnummer om je aanvraag
          later terug te kunnen vinden.
        </p>

        <div class="form-actions">
          <RouterLink to="/" class="submit-button">
            Terug naar home
          </RouterLink>
        </div>
      </section>
    </div>
  </main>
</template>
