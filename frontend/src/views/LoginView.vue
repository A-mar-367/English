<template>
  <div class="login-page">
    <div class="login-grid">
      <section class="login-intro">
        <div class="brand-mark">
          <svg width="42" height="42" viewBox="0 0 42 42" aria-hidden="true">
            <rect width="42" height="42" rx="12" fill="#1d4ed8" />
            <path stroke="white" stroke-width="3.2" stroke-linecap="round" d="M9 19v5m6-10v15m6-19v23m6-18v13m6-10v6" />
          </svg>
          <div>
            <div class="mark-title">拾词听写</div>
            <div class="mark-sub">SnapDictate</div>
          </div>
        </div>
        <h1>把随手记在纸上和备忘录里的生词，真正听写一遍。</h1>
        <p class="intro-copy">
          支持原生后置相机拍照识词、备忘录杂乱文本清洗（保留书本页码与语境备注）、词典编辑距离纠偏，以及在线拼写红笔 Diff 与纸笔定时播报双模式听写。
        </p>

        <svg class="intro-art" viewBox="0 0 410 155" aria-hidden="true">
          <path d="M0 101q50-27 104-4t105-9 105-15 96-11v93H0" fill="#edf3ff" />
          <path d="M-6 118q49-15 76-8c62 16 82-53 48-45-35 9 7 67 98 43s144-62 206-22" stroke="#92affe" stroke-width="2" fill="none" stroke-dasharray="5 5" />
          <g transform="rotate(-11 199 90)">
            <rect x="146" y="47" width="119" height="104" rx="9" fill="#254eb9" />
            <rect x="143" y="42" width="119" height="104" rx="9" fill="#ffcf62" />
            <rect x="151" y="41" width="111" height="99" rx="6" fill="white" stroke="#bfd2fa" stroke-width="2" />
            <path d="M167 58h69m-69 13h53m-53 13h75m-75 13h36" stroke="#c9dbff" stroke-width="3" stroke-linecap="round" />
            <path d="M167 74h50" stroke="#ffdb73" stroke-width="6" opacity=".7" />
          </g>
          <g transform="rotate(15 244 75)">
            <path d="M180 88V67a61 61 0 0 1 122 0v27" fill="none" stroke="#16368e" stroke-width="13" />
            <path d="M180 68a61 61 0 0 1 122 0" fill="none" stroke="#467aff" stroke-width="13" />
            <rect x="165" y="70" width="31" height="53" rx="15" fill="#497bfa" />
            <rect x="182" y="64" width="19" height="64" rx="9" fill="#193fba" />
            <rect x="285" y="70" width="33" height="53" rx="15" fill="#497bfa" />
            <rect x="280" y="64" width="19" height="64" rx="9" fill="#193fba" />
          </g>
        </svg>

        <div v-if="health" class="health-line">
          <span class="status-pill pill-ok">后端连接正常</span>
          <span>数据库：{{ health.database }} · 内置词典 {{ health.dict_entries }} 词</span>
        </div>
      </section>

      <section class="login-card">
        <div class="auth-tabs" role="tablist">
          <button type="button" :class="{ active: mode === 'login' }" @click="switchMode('login')">登录</button>
          <button type="button" :class="{ active: mode === 'register' }" @click="switchMode('register')">注册</button>
        </div>

        <form class="auth-form" @submit.prevent="handleSubmit">
          <label class="field">
            <span>用户名</span>
            <input
              v-model.trim="form.username"
              class="input"
              required
              minlength="3"
              maxlength="32"
              autocomplete="username"
              placeholder="英文、数字或下划线，如 demo_student"
            />
          </label>

          <label v-if="mode === 'register'" class="field">
            <span>显示昵称</span>
            <input
              v-model.trim="form.display_name"
              class="input"
              required
              maxlength="40"
              placeholder="例如：李同学"
            />
          </label>

          <label class="field">
            <span>密码</span>
            <input
              v-model="form.password"
              type="password"
              class="input"
              required
              minlength="6"
              maxlength="64"
              :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
              placeholder="至少 6 位密码"
            />
          </label>

          <div v-if="mode === 'login'" class="demo-bar">
            <button type="button" class="btn btn-soft btn-sm" @click="fillDemo('student')">
              填入学生演示号
            </button>
            <button type="button" class="btn btn-soft btn-sm" @click="fillDemo('admin')">
              填入管理员演示号
            </button>
          </div>

          <p v-if="errorMsg" class="error-box" role="alert">{{ errorMsg }}</p>

          <button type="submit" class="btn btn-primary" style="width: 100%; padding: 10px;" :disabled="submitting">
            {{ submitting ? '正在验证...' : (mode === 'login' ? '登录进入工作台' : '注册并进入工作台') }}
          </button>
        </form>
      </section>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getHealthApi } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const mode = ref('login')
const submitting = ref(false)
const errorMsg = ref('')
const health = ref(null)

const form = reactive({
  username: '',
  display_name: '',
  password: ''
})

function switchMode(nextMode) {
  mode.value = nextMode
  errorMsg.value = ''
}

function fillDemo(role) {
  errorMsg.value = ''
  if (role === 'admin') {
    form.username = 'admin'
    form.password = 'admin123'
  } else {
    form.username = 'demo_student'
    form.password = '123456'
  }
}

async function handleSubmit() {
  errorMsg.value = ''
  submitting.value = true
  try {
    if (mode.value === 'login') {
      await auth.login(form.username, form.password)
    } else {
      await auth.register(form.username, form.display_name, form.password)
    }
    const target = typeof route.query.redirect === 'string' ? route.query.redirect : '/import'
    await router.push(target)
  } catch (err) {
    errorMsg.value = err.message || '认证失败，请重试'
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  try {
    health.value = await getHealthApi()
  } catch {
    health.value = null
  }
})
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  background: var(--sheet);
}

.login-grid {
  width: 100%;
  max-width: 920px;
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 32px;
  align-items: center;
}

@media (max-width: 820px) {
  .login-grid {
    grid-template-columns: 1fr;
    gap: 20px;
  }
}

.brand-mark {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.mark-title {
  font-size: 20px;
  font-weight: 800;
  color: var(--ink);
  line-height: 1.1;
}

.mark-sub {
  font-size: 12px;
  color: var(--blue);
  font-weight: 600;
  margin-top: 2px;
}

.login-intro h1 {
  margin: 0 0 12px;
  font-size: 26px;
  line-height: 1.35;
  color: var(--ink);
}

.intro-copy {
  margin: 0;
  color: var(--ink-muted);
  font-size: 14px;
}

.intro-art {
  display: block;
  width: 100%;
  max-width: 390px;
  height: auto;
  margin-top: 18px;
}

.health-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 14px;
  font-size: 12.5px;
  color: var(--ink-muted);
}

.login-card {
  background: var(--paper);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-lg);
  padding: 24px;
}

.auth-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  background: var(--sheet);
  padding: 4px;
  border-radius: var(--radius-md);
  margin-bottom: 18px;
}

.auth-tabs button {
  border: 0;
  background: transparent;
  padding: 8px;
  border-radius: 7px;
  color: var(--ink-muted);
  font-weight: 600;
  cursor: pointer;
}

.auth-tabs button.active {
  background: var(--paper);
  color: var(--blue);
}

.auth-form {
  display: grid;
  gap: 14px;
}

.field {
  display: grid;
  gap: 5px;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--ink);
}

.demo-bar {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.error-box {
  margin: 0;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  background: var(--red-soft);
  color: var(--red);
  font-size: 13px;
}
</style>
