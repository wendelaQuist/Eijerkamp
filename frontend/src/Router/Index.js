
import { createRouter, createWebHistory } from 'vue-router'

import HomeView from '../Views/HomeView.vue'
import NieuweAanvraagView from '../Views/NieuweAanvraagView.vue'
import AanvraagBevestigingView from '../Views/AanvraagBevestigingView.vue'
import ITDashboardView from '../Views/ITDashboardView.vue'
import AanvraagDetailsView from '../Views/AanvraagDetailsView.vue'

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
    {
      path: '/it-dashboard',
      name: 'it-dashboard',
      component: ITDashboardView,
    },
    {
      path: '/it-dashboard/aanvraag/:id',
      name: 'aanvraag-details',
      component: AanvraagDetailsView,
    },
  ],
})

export default router
