import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import AppShell from '@/components/AppShell.vue'
import LoginView from '@/views/LoginView.vue'

const ImportView = () => import('@/views/ImportView.vue')
const WordbooksView = () => import('@/views/WordbooksView.vue')
const DictationView = () => import('@/views/DictationView.vue')
const DashboardView = () => import('@/views/DashboardView.vue')

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: LoginView,
      meta: { guestOnly: true }
    },
    {
      path: '/',
      component: AppShell,
      meta: { requiresAuth: true },
      redirect: '/import',
      children: [
        { path: 'import', name: 'import', component: ImportView },
        { path: 'wordbooks', name: 'wordbooks', component: WordbooksView },
        { path: 'dictation', name: 'dictation', component: DictationView },
        { path: 'dashboard', name: 'dashboard', component: DashboardView }
      ]
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/import'
    }
  ]
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.initialized) {
    await auth.hydrate()
  }
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { name: 'import' }
  }
  return true
})

export default router
