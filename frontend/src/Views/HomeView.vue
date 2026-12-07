
<template>
  <main class="content">
    <h1>IT Bestelportaal</h1>
    <p>Vraag nieuwe apparatuur aan en volg je aanvragen.</p>

    <div class="cards">
      <RouterLink to="/nieuwe-aanvraag" class="card aanvraag-link">
        <h2>Nieuwe aanvraag</h2>
        <p>Vraag nieuwe IT-apparatuur aan.</p>
      </RouterLink>

      <section class="card">
        <h2>Mijn aanvragen</h2>
        <p>Bekijk de status van je aanvragen.</p>
      </section>
    </div>

    <section class="help">
      <h2>Hulp nodig?</h2>
      <p>
        Werkt je apparatuur niet goed?
        Neem dan rechtstreeks contact op met IT via e-mail.
      </p>
    </section>
  </main>
</template>
