import { createRouter, createWebHistory } from 'vue-router'
import HomePage from '@/pages/HomePage.vue'
import MonitoringPage from '@/pages/MonitoringPage.vue'
import CalculatorPage from '@/pages/CalculatorPage.vue'
import ReportsPage from '@/pages/ReportsPage.vue' // <-- ДОБАВЛЯЕМ

const routes = [
  {
    path: '/',
    name: 'home',
    component: HomePage
  },
  {
    path: '/monitoring',
    name: 'monitoring',
    component: MonitoringPage
  },
  {
    path: '/calculator',
    name: 'calculator',
    component: CalculatorPage
  },
  {
    path: '/reports',
    name: 'reports',
    component: ReportsPage // <-- ДОБАВЛЯЕМ
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router