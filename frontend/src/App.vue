<script setup>
import AppHeader from './Components/AppHeader.vue'
import { RouterView } from 'vue-router'
</script>

<template>
  <div class="app">
    <AppHeader />
    <RouterView />
  </div>
</template>
