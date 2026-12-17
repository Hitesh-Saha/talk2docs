import { createRouter, createWebHistory } from 'vue-router'
import Login from '@/views/Login.vue'
import Dashboard from '@/views/Dashboard.vue'
import ChatInterface from '@/views/ChatInterface.vue'
import Ingest from '@/views/Ingest.vue'
import Embeddings from '@/views/Embeddings.vue'
import Settings from '@/views/Settings.vue'
import MainLayout from '@/views/MainLayout.vue'

const routes = [
  {
    path: '/',
    redirect: '/login',
  },
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: { title: 'Sign In | Talk2Docs', guestOnly: true },
  },
  {
    path: '/signup',
    name: 'Signup',
    component: Login,
    meta: { title: 'Sign Up | Talk2Docs', guestOnly: true, isSignUp: true },
  },
  {
    path: '/secure',
    name: 'Secure',
    component: MainLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/secure/dashboard',
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: Dashboard,
        meta: { title: 'Dashboard | Talk2Docs' },
      },
      {
        path: 'chat',
        name: 'ChatInterface',
        component: ChatInterface,
        meta: { title: 'Chat | Talk2Docs' },
      },
      {
        path: 'ingest',
        name: 'Ingest',
        component: Ingest,
        meta: { title: 'Ingest Documents | Talk2Docs' },
      },
      {
        path: 'embeddings',
        name: 'Embeddings',
        component: Embeddings,
        meta: { title: 'Embeddings | Talk2Docs' },
      },
      {
        path: 'settings',
        name: 'Settings',
        component: Settings,
        meta: { title: 'Settings | Talk2Docs' },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const hasSessionUser = Boolean(localStorage.getItem('user'))

  if (to.matched.some((record) => record.meta.requiresAuth) && !hasSessionUser) {
    return { name: 'Login' }
  }

  if (to.meta.guestOnly && hasSessionUser) {
    return { name: 'Dashboard' }
  }

  if (typeof to.meta.title === 'string') {
    document.title = to.meta.title
  }
})

export default router
