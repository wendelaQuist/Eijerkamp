
import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../Views/HomeView.vue'
import NieuweAanvraagView from '../Views/NieuweAanvraagView.vue'
import AanvraagBevestigingView from '@/Views/AanvraagBevestigingView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
    },
    
    {
     path: '/nieuwe-aanvraag',
     name: 'nieuwe-aanvraag',
     component: NieuweAanvraagView,
    },
    {
      path: '/aanvraag-bevestiging',
      name: 'aanvraag-bevestiging',
      component: AanvraagBevestigingView,
    },
  ],
})

export default router
