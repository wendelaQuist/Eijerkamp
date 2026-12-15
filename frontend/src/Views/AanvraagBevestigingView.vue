
<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const aanvraagnummer = computed(() =>
  typeof route.query.nummer === 'string'
    ? route.query.nummer
    : ''
)

const confettiKleuren = [
  '#D51317',
  '#C6B098',
  '#259568',
  '#E5B54E'
]
</script>

<template>
  <main class="content">
    <section class="success-card">

      <!-- Confetti -->
      <div
        v-if="aanvraagnummer"
        class="confetti"
        aria-hidden="true"
      >
        <span
          v-for="n in 14"
          :key="n"
          class="confetti-piece"
          :style="{
            left: `${n * 6.5 + 2}%`,
            backgroundColor: confettiKleuren[n % confettiKleuren.length],
            animationDelay: `${n * 45}ms`
          }"
        ></span>
      </div>

      <!-- Succesicoon -->
      <div
        class="success-icon"
        aria-hidden="true"
      >
        {{ aanvraagnummer ? '✓' : 'i' }}
      </div>

      <h1>
        {{ aanvraagnummer
          ? 'Testaanvraag ontvangen!'
          : 'Geen aanvraagnummer gevonden'
        }}
      </h1>

      <p class="success-description">
        <template v-if="aanvraagnummer">
          Je aanvraag is succesvol opgeslagen.
          Het aanvraagproces is hiermee afgerond.
        </template>

        <template v-else>
          Er is geen aanvraagnummer meegegeven.
          Ga terug naar de homepage om een aanvraag te starten.
        </template>
      </p>

      <!-- Aanvraagnummer -->
      <div v-if="aanvraagnummer" class="success-reference">
        <span>Aanvraagnummer</span>
        <strong>{{ aanvraagnummer }}</strong>
      </div>

      <!-- Testfase informatie -->
      <p v-if="aanvraagnummer" class="success-note">
        Dit is een testaanvraag. Er wordt nog geen e-mail
        verstuurd en IT verwerkt deze aanvraag nog niet.
      </p>

      <RouterLink to="/" class="success-home-button">
        Terug naar home
      </RouterLink>

    </section>
  </main>
</template>

<style scoped>
.success-card {
  position: relative;
  overflow: hidden;
  max-width: 640px;
  margin: 0 auto;
  padding: 48px 40px;
  background: var(--color-white);
  border: 1px solid #e8e8e8;
  border-radius: 14px;
  box-shadow: var(--shadow-card);
  text-align: center;
}

.success-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 70px;
  height: 70px;
  margin: 0 auto 24px;
  border-radius: 50%;
  background: #e8f7ef;
  color: #21845b;
  font-size: 38px;
  font-weight: bold;
}

.success-card h1 {
  margin: 0 0 16px;
  font-size: 1.7rem;
}

.success-description {
  max-width: 430px;
  margin: 0 auto 28px;
  color: #666;
  line-height: 1.7;
}

.success-reference {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 22px;
  margin-bottom: 24px;
  background: #fafafa;
  border: 1px solid #ededed;
  border-radius: 10px;
}

.success-reference span {
  color: #777;
  font-size: 0.85rem;
}

.success-reference strong {
  font-size: 1.4rem;
  color: var(--color-black);
}

.success-note {
  max-width: 440px;
  margin: 0 auto 30px;
  color: #777;
  font-size: 0.85rem;
  line-height: 1.6;
}

.success-home-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: 12px 28px;
  box-sizing: border-box;
  background: var(--color-primary);
  color: white;
  border-radius: 8px;
  font-weight: 600;
  text-decoration: none;
  transition: background var(--transition-fast);
}

.success-home-button:hover {
  background: var(--color-primary-dark);
}

.success-home-button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 3px;
}

/* Subtiele confetti */
.confetti {
  position: absolute;
  inset: 0 0 auto;
  height: 190px;
  pointer-events: none;
  overflow: hidden;
}

.confetti-piece {
  position: absolute;
  top: -12px;
  width: 7px;
  height: 11px;
  border-radius: 2px;
  opacity: 0;
  animation: confetti-fall 1.2s ease-out both;
}

.confetti-piece:nth-child(even) {
  --drift: -35px;
}

.confetti-piece:nth-child(odd) {
  --drift: 35px;
}

@keyframes confetti-fall {
  0% {
    opacity: 0;
    transform: translateY(0) rotate(0deg);
  }

  15% {
    opacity: 1;
  }

  100% {
    opacity: 0;
    transform: translate(var(--drift), 185px) rotate(360deg);
  }
}

/* Mobiele schermen */
@media (max-width: 640px) {
  .success-card {
    padding: 36px 22px;
  }

  .success-card h1 {
    font-size: 1.4rem;
  }
}

/* Animaties uitschakelen indien gewenst */
@media (prefers-reduced-motion: reduce) {
  .confetti {
    display: none;
  }

  .success-home-button {
    transition: none;
  }
}
</style>
