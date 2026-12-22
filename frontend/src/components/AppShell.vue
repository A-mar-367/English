<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <h1 class="brand-title">拾词听写</h1>
        <p class="brand-sub">SnapDictate · 纸笔生词听写本</p>
      </div>

      <nav class="nav-list" aria-label="主导航">
        <RouterLink class="nav-link" to="/import">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
            <circle cx="12" cy="13" r="4" />
          </svg>
          <span>速录导入</span>
        </RouterLink>
        <RouterLink class="nav-link" to="/wordbooks">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
            <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
          </svg>
          <span>词单与广场</span>
        </RouterLink>
        <RouterLink class="nav-link" to="/dictation">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
            <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
          </svg>
          <span>听写考场</span>
        </RouterLink>
        <RouterLink class="nav-link" to="/dashboard">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="18" y1="20" x2="18" y2="10" />
            <line x1="12" y1="20" x2="12" y2="4" />
            <line x1="6" y1="20" x2="6" y2="14" />
          </svg>
          <span>复听与学情</span>
          <span v-if="dueCount > 0" class="nav-badge">{{ dueCount }}</span>
        </RouterLink>
      </nav>

      <div v-if="auth.user" class="user-box">
        <div class="user-row">
          <span>{{ auth.user.display_name }}</span>
          <span class="role-chip" :class="{ admin: auth.isAdmin }">{{ auth.user.role }}</span>
        </div>
        <div style="color: var(--ink-muted); font-size: 12px; margin: 4px 0 8px;">
          账号：{{ auth.user.username }}
        </div>
        <button type="button" class="btn btn-sm" style="width: 100%;" @click="handleLogout">
          退出登录
        </button>
      </div>
    </aside>

    <div class="main-wrap">
      <header class="mobile-topbar">
        <h1>拾词听写</h1>
        <div style="display: flex; align-items: center; gap: 8px;">
          <span v-if="auth.user" class="role-chip" :class="{ admin: auth.isAdmin }">
            {{ auth.user.display_name }}
          </span>
          <button type="button" class="btn btn-sm" @click="handleLogout">退出</button>
        </div>
      </header>

      <main class="main-scroll">
        <div class="container">
          <RouterView />
        </div>
      </main>

      <nav class="bottom-nav" aria-label="移动端导航">
        <RouterLink to="/import">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
            <circle cx="12" cy="13" r="4" />
          </svg>
          <span>导入</span>
        </RouterLink>
        <RouterLink to="/wordbooks">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
            <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
          </svg>
          <span>词单</span>
        </RouterLink>
        <RouterLink to="/dictation">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
            <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
          </svg>
          <span>听写</span>
        </RouterLink>
        <RouterLink to="/dashboard">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="18" y1="20" x2="18" y2="10" />
            <line x1="12" y1="20" x2="12" y2="4" />
            <line x1="6" y1="20" x2="6" y2="14" />
          </svg>
          <span>复听 ({{ dueCount }})</span>
        </RouterLink>
      </nav>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useImportDraftStore } from '@/stores/importDraft'

const auth = useAuthStore()
const draftStore = useImportDraftStore()
const router = useRouter()

const dueCount = computed(() => auth.user?.stats?.due_count ?? 0)

function handleLogout() {
  draftStore.resetAll()
  auth.logout()
  router.push({ name: 'login' })
}
</script>
