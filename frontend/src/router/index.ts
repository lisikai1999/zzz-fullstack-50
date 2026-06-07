import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: () => import('../views/HomeView.vue') },
    { path: '/event/:id', component: () => import('../views/SeatSelectionView.vue') },
    { path: '/queue/:eventId', component: () => import('../views/QueueView.vue') },
    { path: '/order/:id', component: () => import('../views/OrderView.vue') },
  ],
})

export default router
