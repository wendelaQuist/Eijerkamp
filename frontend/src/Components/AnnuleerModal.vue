
<script setup>
defineProps({
  zichtbaar: {
    type: Boolean,
    default: false
  }
})

defineEmits(['sluiten', 'bevestigen'])
</script>

<template>
  <div
    v-if="zichtbaar"
    class="modal-overlay"
    @click.self="$emit('sluiten')"
  >
    <div
      class="modal-content"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-titel"
    >
      <div class="modal-icon">!</div>

      <h2 id="modal-titel">Aanvraag annuleren?</h2>

      <p>
        Weet je zeker dat je deze aanvraag wilt annuleren?
        Je ingevulde gegevens gaan verloren.
      </p>

      <div class="modal-actions">
        <button
          type="button"
          class="modal-button-secondary"
          @click="$emit('sluiten')"
        >
          Verder met aanvraag
        </button>

        <button
          type="button"
          class="modal-button-danger"
          @click="$emit('bevestigen')"
        >
          Ja, annuleren
        </button>
      </div>
    </div>
  </div>
</template>
