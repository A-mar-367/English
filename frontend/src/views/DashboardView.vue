<template>
  <div class="dashboard-page">
    <div class="page-head">
      <div>
        <h2>复听看板与运维日志</h2>
        <p class="page-desc">
          追踪今日到期词、高频错词榜、每日正确率走势，以及管理员视角的导入审计与公共广场治理。
        </p>
      </div>
      <div class="head-cta">
        <RouterLink
          class="btn btn-primary"
          :to="overview.stats.due_count > 0 ? '/dictation?scope=due' : '/dictation?scope=wrong'"
          data-testid="dashboard-start-due-btn"
        >
          {{
            overview.stats.due_count > 0
              ? `立即复听今日到期（${overview.stats.due_count} 词）`
              : '进入错词专项听写'
          }}
        </RouterLink>
      </div>
    </div>

    <!-- 4 项实时数据库统计卡片 -->
    <div class="metrics-row">
      <div class="metric-box">
        <div class="metric-label">个人生词总数</div>
        <div class="metric-val" data-testid="metric-word-count">{{ overview.stats.word_count }}</div>
      </div>
      <div class="metric-box">
        <div class="metric-label">今日待复听</div>
        <div class="metric-val" style="color: var(--blue);" data-testid="metric-due-count">
          {{ overview.stats.due_count }}
        </div>
      </div>
      <div class="metric-box">
        <div class="metric-label">高频拼错词</div>
        <div class="metric-val" style="color: var(--red);" data-testid="metric-wrong-count">
          {{ overview.stats.wrong_count }}
        </div>
      </div>
      <div class="metric-box">
        <div class="metric-label">累计听写场次</div>
        <div class="metric-val" data-testid="metric-session-count">{{ overview.stats.session_count }}</div>
      </div>
    </div>

    <!-- 主看板双栏 -->
    <div class="board-grid">
      <!-- 左栏：今日到期队列 + 高频错词 Top 10 -->
      <div class="board-col">
        <section class="panel">
          <div class="card-head">
            <div>
              <h3>今日到期复听队列</h3>
              <p class="card-sub">按到期日期与错次优先排序，支持单练或整列开听</p>
            </div>
            <span class="status-pill" :class="overview.due_words.length ? 'pill-warn' : 'pill-ok'">
              {{ overview.due_words.length }} 词到期
            </span>
          </div>

          <div v-if="loadingOverview" class="empty-inline">正在加载复听数据…</div>
          <div v-else-if="!overview.due_words.length" class="empty-inline">
            今日到期单词已全部清空，保持得很棒。
          </div>
          <div v-else class="word-list">
            <div v-for="w in displayedDueWords" :key="w.id" class="word-row">
              <div class="wr-main">
                <div class="wr-top">
                  <span class="wr-word">{{ w.word }}</span>
                  <span v-if="w.phonetic" class="wr-phonetic">{{ w.phonetic }}</span>
                  <span v-if="w.wrong_count > 0" class="mini-err">错 {{ w.wrong_count }}</span>
                </div>
                <div class="wr-zh">{{ w.meaning_zh || '—' }}</div>
              </div>
              <div class="wr-actions">
                <button
                  type="button"
                  class="btn btn-sm"
                  @click="speakWord(w.word)"
                >
                  听音
                </button>
                <RouterLink class="btn btn-soft btn-sm" :to="`/dictation?wordId=${w.id}`">
                  单练
                </RouterLink>
              </div>
            </div>
            <button
              v-if="overview.due_words.length > 8"
              type="button"
              class="btn btn-sm expand-btn"
              @click="showAllDue = !showAllDue"
            >
              {{ showAllDue ? '收起到期列表' : `展开全部 ${overview.due_words.length} 个到期词` }}
            </button>
          </div>
        </section>

        <section class="panel">
          <div class="card-head">
            <div>
              <h3>高频错词榜（Top 10）</h3>
              <p class="card-sub">红色进度条直观标记顽固拼错词</p>
            </div>
            <RouterLink
              v-if="overview.top_wrong_words.length"
              class="btn btn-sm"
              to="/dictation?scope=wrong"
            >
              专项重练
            </RouterLink>
          </div>

          <div v-if="!overview.top_wrong_words.length" class="empty-inline">
            目前还没有拼错记录，听写后错词会自动汇聚在这里。
          </div>
          <div v-else class="wrong-bars" data-testid="top-wrong-list">
            <div v-for="w in overview.top_wrong_words" :key="w.id" class="wrong-item">
              <div class="wrong-row-head">
                <div class="wrong-word-info">
                  <button type="button" class="word-link" @click="speakWord(w.word)">
                    {{ w.word }}
                  </button>
                  <span class="wrong-zh">{{ w.meaning_zh || '—' }}</span>
                </div>
                <div class="wrong-right">
                  <span class="wrong-count-tag">错 {{ w.wrong_count }} 次</span>
                  <span class="wrong-due-tag">复听 {{ w.next_review_at }}</span>
                  <RouterLink class="btn btn-sm" :to="`/dictation?wordId=${w.id}`">单练</RouterLink>
                </div>
              </div>
              <div class="bar-track">
                <div
                  class="bar-fill"
                  :style="{ width: `${Math.max(12, Math.round((w.wrong_count / maxWrongCount) * 100))}%` }"
                ></div>
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- 右栏：ECharts 每日正确率走势 + 近期听写历史 -->
      <div class="board-col">
        <section class="panel">
          <div class="card-head">
            <div>
              <h3>每日综合正确率走势</h3>
              <p class="card-sub">按自然日汇总总答对 / 总题数，未听写日期保持留白</p>
            </div>
            <div class="range-toggle">
              <button
                type="button"
                class="btn btn-sm"
                :class="{ 'btn-primary': trendDays === 14 }"
                data-testid="trend-14-btn"
                @click="switchTrendDays(14)"
              >
                近 14 天
              </button>
              <button
                type="button"
                class="btn btn-sm"
                :class="{ 'btn-primary': trendDays === 30 }"
                data-testid="trend-30-btn"
                @click="switchTrendDays(30)"
              >
                近 30 天
              </button>
            </div>
          </div>

          <div ref="chartElRef" class="trend-chart" data-testid="echarts-trend-box"></div>
        </section>

        <section class="panel">
          <div class="card-head">
            <div>
              <h3>近期听写战报记录</h3>
              <p class="card-sub">点击「明细」可回看当次逐字母红笔批改详情</p>
            </div>
            <span class="card-count">{{ overview.recent_sessions.length }} 条</span>
          </div>

          <div v-if="!overview.recent_sessions.length" class="empty-inline">
            还没有听写场次记录，完成一次在线或纸笔听写后将自动归档。
          </div>
          <div v-else class="session-list" data-testid="recent-sessions-list">
            <div v-for="s in overview.recent_sessions" :key="s.id" class="session-row">
              <div class="sr-left">
                <div class="sr-title-line">
                  <span class="sr-title">{{ s.wordbook_title }}</span>
                  <span class="status-pill" :class="s.mode === 'typing' ? 'pill-ok' : 'pill-warn'">
                    {{ s.mode === 'typing' ? '在线拼写' : '纸笔自检' }}
                  </span>
                </div>
                <div class="sr-meta">
                  {{ formatDateTime(s.created_at) }} · 用时 {{ s.duration_sec }} 秒
                </div>
              </div>
              <div class="sr-right">
                <div class="sr-score">
                  <strong
                    :style="{ color: s.accuracy >= 80 ? 'var(--green)' : s.accuracy >= 60 ? 'var(--blue)' : 'var(--red)' }"
                  >
                    {{ s.accuracy }}%
                  </strong>
                  <span>{{ s.correct_count }}/{{ s.total_count }}</span>
                </div>
                <button
                  type="button"
                  class="btn btn-sm"
                  :data-testid="`session-detail-btn-${s.id}`"
                  @click="openSessionDetail(s.id)"
                >
                  明细
                </button>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>

    <!-- 底部 RBAC 管理员审计与公共词单治理专区 -->
    <section class="panel admin-section" data-testid="admin-audit-section">
      <div class="card-head">
        <div>
          <h3>运维审计日志与公共词单治理（RBAC 边界）</h3>
          <p class="card-sub">
            {{
              auth.isAdmin
                ? '管理员权限已激活：可按条件检索全站导入/OCR 审计日志，并下架违规公共词单。'
                : '当前为普通用户权限（user），管理员审计与治理接口由后端 require_admin 强制返回 403。'
            }}
          </p>
        </div>
        <span class="status-pill" :class="auth.isAdmin ? 'pill-ok' : 'pill-warn'">
          {{ auth.isAdmin ? 'admin 管理员视角' : 'user 普通用户视角' }}
        </span>
      </div>

      <div v-if="!auth.isAdmin" class="rbac-locked-box">
        如需演示管理员审计日志分页查询或公共广场词单下架，请使用右上角退出并切换管理员演示号（<code>admin / admin123</code>）登录。
      </div>

      <div v-else class="admin-body">
        <div class="admin-tabs">
          <button
            type="button"
            class="btn btn-sm"
            :class="{ 'btn-primary': adminTab === 'logs' }"
            data-testid="admin-tab-logs"
            @click="adminTab = 'logs'"
          >
            导入与 OCR 审计日志（{{ logPage.total }}）
          </button>
          <button
            type="button"
            class="btn btn-sm"
            :class="{ 'btn-primary': adminTab === 'public' }"
            data-testid="admin-tab-public"
            @click="adminTab = 'public'"
          >
            公开词单治理（{{ adminPublicBooks.length }}）
          </button>
        </div>

        <!-- Tab 1: import_logs 分页筛选表 -->
        <div v-if="adminTab === 'logs'" class="logs-panel">
          <div class="log-filters">
            <select
              v-model="logFilters.import_type"
              class="input filter-input"
              data-testid="log-filter-type"
              @change="loadImportLogs(1)"
            >
              <option value="">全部导入方式</option>
              <option value="ocr">拍照 OCR 识词 (ocr)</option>
              <option value="memo">备忘录解析 (memo)</option>
              <option value="transcript">真图文本转写 (transcript)</option>
              <option value="image">图片降级 (image)</option>
              <option value="manual">手动录入 (manual)</option>
            </select>

            <select
              v-model="logFilters.status_filter"
              class="input filter-input"
              data-testid="log-filter-status"
              @change="loadImportLogs(1)"
            >
              <option value="">全部执行状态</option>
              <option value="success">成功入库 (success)</option>
              <option value="parsed">解析完成 (parsed)</option>
              <option value="fallback">降级兜底 (fallback)</option>
              <option value="failed">失败 (failed)</option>
            </select>

            <input
              v-model="logFilters.date_str"
              type="date"
              class="input filter-input"
              data-testid="log-filter-date"
              @change="loadImportLogs(1)"
            />

            <button type="button" class="btn btn-sm" @click="resetLogFilters">重置筛选</button>
          </div>

          <div class="table-wrap">
            <table class="audit-table" data-testid="import-logs-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>账号</th>
                  <th>导入方式</th>
                  <th>引擎 / 模型</th>
                  <th>提取 / 匹配</th>
                  <th>耗时</th>
                  <th>状态</th>
                  <th>错误 / 备注</th>
                  <th>时间</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="loadingLogs">
                  <td colspan="9" class="empty-cell">正在查询审计日志…</td>
                </tr>
                <tr v-else-if="!logPage.items.length">
                  <td colspan="9" class="empty-cell">没有符合筛选条件的导入日志</td>
                </tr>
                <tr v-for="l in logPage.items" :key="l.id">
                  <td class="mono-cell">#{{ l.id }}</td>
                  <td><strong>{{ l.username }}</strong></td>
                  <td>{{ importTypeLabel(l.import_type) }}</td>
                  <td class="mono-cell">{{ l.engine_name || '—' }}</td>
                  <td class="mono-cell">{{ l.extracted_count }} / {{ l.matched_count }}</td>
                  <td class="mono-cell">{{ l.latency_ms }} ms</td>
                  <td>
                    <span
                      class="status-pill"
                      :class="logStatusClass(l.status)"
                    >
                      {{ logStatusLabel(l.status) }}
                    </span>
                  </td>
                  <td class="err-msg-cell">{{ l.error_message || '—' }}</td>
                  <td class="mono-cell">{{ formatDateTime(l.created_at) }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="pager-row">
            <span class="pager-info">
              第 {{ logPage.page }} / {{ logPage.total_pages }} 页 · 共 {{ logPage.total }} 条日志
            </span>
            <div class="pager-btns">
              <button
                type="button"
                class="btn btn-sm"
                :disabled="logPage.page <= 1 || loadingLogs"
                @click="loadImportLogs(logPage.page - 1)"
              >
                上一页
              </button>
              <button
                type="button"
                class="btn btn-sm"
                :disabled="logPage.page >= logPage.total_pages || loadingLogs"
                @click="loadImportLogs(logPage.page + 1)"
              >
                下一页
              </button>
            </div>
          </div>
        </div>

        <!-- Tab 2: 公开词单治理 -->
        <div v-else class="public-gov-panel">
          <div v-if="loadingPublicBooks" class="empty-inline">正在加载公开词单…</div>
          <div v-else-if="!adminPublicBooks.length" class="empty-inline">
            公共广场当前暂无公开词单。
          </div>
          <div v-else class="gov-list">
            <div v-for="b in adminPublicBooks" :key="b.id" class="gov-row">
              <div>
                <div class="gov-title">{{ b.title }}</div>
                <div class="gov-meta">
                  作者：{{ b.author_name || '未知' }} · 共 {{ b.word_count }} 词 · 来源 {{ b.source_type }}
                </div>
              </div>
              <button
                type="button"
                class="btn btn-sm btn-danger-outline"
                @click="handleUnpublishBook(b)"
              >
                下架公开
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 历史听写明细只读弹窗 -->
    <div
      v-if="detailModalOpen"
      class="modal-mask"
      role="dialog"
      aria-modal="true"
      aria-label="听写场次明细"
      data-testid="session-detail-modal"
      @click.self="detailModalOpen = false"
    >
      <div class="modal-card">
        <div class="modal-head">
          <div>
            <h3>{{ detailSession?.wordbook_title || '听写场次明细' }}</h3>
            <p v-if="detailSession" class="card-sub">
              {{ detailSession.mode === 'typing' ? '在线拼写（红笔 Diff）' : '纸笔自检' }} ·
              正确率 {{ detailSession.accuracy }}%（{{ detailSession.correct_count }}/{{ detailSession.total_count }}） ·
              {{ formatDateTime(detailSession.created_at) }}
            </p>
          </div>
          <button type="button" class="btn btn-sm" @click="detailModalOpen = false">关闭</button>
        </div>

        <div v-if="loadingDetail" class="empty-inline">正在加载当次逐题批改记录…</div>
        <div v-else-if="detailSession" class="table-wrap modal-table-wrap">
          <table class="audit-table">
            <thead>
              <tr>
                <th style="width: 44px;">#</th>
                <th>标准单词</th>
                <th>作答 / 红笔批改</th>
                <th style="width: 78px;">结果</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(rec, idx) in detailSession.records" :key="rec.id || idx">
                <td class="mono-cell">{{ idx + 1 }}</td>
                <td>
                  <button type="button" class="word-link" @click="speakWord(rec.expected_word)">
                    {{ rec.expected_word }}
                  </button>
                </td>
                <td>
                  <template v-if="detailSession.mode === 'typing'">
                    <span v-if="rec.is_correct" style="color: var(--green); font-family: var(--font-mono);">
                      {{ rec.user_input }}
                    </span>
                    <div v-else class="modal-diff-cell">
                      <SpellingDiffBar :segments="rec.diff" :fallback-text="rec.expected_word" size="md" />
                      <span class="raw-note">（原拼：{{ rec.user_input || '未作答' }}）</span>
                    </div>
                  </template>
                  <span v-else>{{ rec.user_input }}</span>
                </td>
                <td>
                  <span class="status-pill" :class="rec.is_correct ? 'pill-ok' : 'pill-err'">
                    {{ rec.is_correct ? '正确' : '拼错' }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import * as echarts from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import {
  getDashboardOverviewApi,
  listAdminImportLogsApi,
  listAdminPublicWordbooksApi
} from '@/api/dashboard'
import { getDictationSessionApi } from '@/api/dictation'
import { unpublishPublicWordbookApi } from '@/api/wordbooks'
import SpellingDiffBar from '@/components/SpellingDiffBar.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { speakWord } from '@/utils/speech'

echarts.use([LineChart, GridComponent, TooltipComponent, CanvasRenderer])

const auth = useAuthStore()
const toast = useToastStore()

const trendDays = ref(14)
const loadingOverview = ref(false)
const showAllDue = ref(false)

const overview = reactive({
  stats: {
    wordbook_count: 0,
    word_count: 0,
    due_count: 0,
    wrong_count: 0,
    session_count: 0
  },
  due_words: [],
  top_wrong_words: [],
  daily_trend: [],
  recent_sessions: []
})

const displayedDueWords = computed(() =>
  showAllDue.value ? overview.due_words : overview.due_words.slice(0, 8)
)

const maxWrongCount = computed(() => {
  if (!overview.top_wrong_words.length) return 1
  return Math.max(1, ...overview.top_wrong_words.map((w) => w.wrong_count || 0))
})

// ECharts 实例
const chartElRef = ref(null)
let chartInstance = null
let resizeObserver = null

function renderTrendChart() {
  if (!chartElRef.value) return
  if (!chartInstance) {
    chartInstance = echarts.init(chartElRef.value)
  }
  const points = overview.daily_trend || []
  const labels = points.map((p) => p.date.slice(5))
  const values = points.map((p) => (p.accuracy === null || p.accuracy === undefined ? null : p.accuracy))

  chartInstance.setOption({
    animationDuration: 300,
    grid: { top: 20, right: 18, bottom: 28, left: 42 },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#ffffff',
      borderColor: '#dce2ec',
      borderWidth: 1,
      textStyle: { color: '#172554', fontSize: 12 },
      formatter(params) {
        const item = Array.isArray(params) ? params[0] : params
        const pt = points[item.dataIndex]
        if (!pt) return ''
        if (pt.accuracy === null || pt.accuracy === undefined) {
          return `<div style="font-weight:600">${pt.date}</div><div style="color:#5a677d">当日暂无听写记录</div>`
        }
        return [
          `<div style="font-weight:700;margin-bottom:4px">${pt.date}</div>`,
          `<div>综合正确率：<strong style="color:#1d4ed8">${pt.accuracy}%</strong></div>`,
          `<div style="color:#5a677d">答对 ${pt.correct} / 共 ${pt.total} 词</div>`
        ].join('')
      }
    },
    xAxis: {
      type: 'category',
      data: labels,
      axisLine: { lineStyle: { color: '#dce2ec' } },
      axisLabel: { color: '#5a677d', fontSize: 11 }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      interval: 25,
      axisLabel: { color: '#5a677d', fontSize: 11, formatter: '{value}%' },
      splitLine: { lineStyle: { color: '#eaedf3', type: 'dashed' } }
    },
    series: [
      {
        name: '综合正确率',
        type: 'line',
        data: values,
        connectNulls: true,
        smooth: 0.2,
        symbol: 'circle',
        symbolSize: 7,
        itemStyle: { color: '#1d4ed8' },
        lineStyle: { color: '#1d4ed8', width: 2.5 },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(29, 78, 216, 0.16)' },
              { offset: 1, color: 'rgba(29, 78, 216, 0.01)' }
            ]
          }
        }
      }
    ]
  })
}

async function loadOverview() {
  loadingOverview.value = true
  try {
    const res = await getDashboardOverviewApi(trendDays.value)
    overview.stats = res.stats
    overview.due_words = res.due_words || []
    overview.top_wrong_words = res.top_wrong_words || []
    overview.daily_trend = res.daily_trend || []
    overview.recent_sessions = res.recent_sessions || []
    await nextTick()
    renderTrendChart()
  } catch (err) {
    toast.show(err.message || '加载复听看板失败', true)
  } finally {
    loadingOverview.value = false
  }
}

async function switchTrendDays(days) {
  if (trendDays.value === days) return
  trendDays.value = days
  await loadOverview()
}

// 历史战报明细弹窗
const detailModalOpen = ref(false)
const loadingDetail = ref(false)
const detailSession = ref(null)

async function openSessionDetail(sessionId) {
  detailModalOpen.value = true
  loadingDetail.value = true
  detailSession.value = null
  try {
    detailSession.value = await getDictationSessionApi(sessionId)
  } catch (err) {
    toast.show(err.message || '读取战报明细失败', true)
    detailModalOpen.value = false
  } finally {
    loadingDetail.value = false
  }
}

// 管理员审计日志与公共词单治理
const adminTab = ref('logs')
const loadingLogs = ref(false)
const logFilters = reactive({
  import_type: '',
  status_filter: '',
  date_str: ''
})
const logPage = reactive({
  items: [],
  total: 0,
  page: 1,
  page_size: 8,
  total_pages: 1
})
const loadingPublicBooks = ref(false)
const adminPublicBooks = ref([])

async function loadImportLogs(page = 1) {
  if (!auth.isAdmin) return
  loadingLogs.value = true
  try {
    const res = await listAdminImportLogsApi({
      import_type: logFilters.import_type,
      status_filter: logFilters.status_filter,
      date_str: logFilters.date_str,
      page,
      page_size: logPage.page_size
    })
    logPage.items = res.items || []
    logPage.total = res.total || 0
    logPage.page = res.page || 1
    logPage.total_pages = res.total_pages || 1
  } catch (err) {
    toast.show(err.message || '加载审计日志失败', true)
  } finally {
    loadingLogs.value = false
  }
}

function resetLogFilters() {
  logFilters.import_type = ''
  logFilters.status_filter = ''
  logFilters.date_str = ''
  loadImportLogs(1)
}

async function loadAdminPublicBooks() {
  if (!auth.isAdmin) return
  loadingPublicBooks.value = true
  try {
    adminPublicBooks.value = await listAdminPublicWordbooksApi()
  } catch (err) {
    toast.show(err.message || '加载公开词单失败', true)
  } finally {
    loadingPublicBooks.value = false
  }
}

async function handleUnpublishBook(book) {
  try {
    await unpublishPublicWordbookApi(book.id)
    toast.show(`已下架公开词单「${book.title}」`)
    await loadAdminPublicBooks()
  } catch (err) {
    toast.show(err.message || '下架失败', true)
  }
}

function importTypeLabel(t) {
  if (t === 'ocr' || t === 'photo') return '拍照 OCR'
  if (t === 'image') return '原图降级'
  if (t === 'memo') return '备忘录解析'
  if (t === 'transcript') return '真图转写'
  if (t === 'manual') return '手动录入'
  return t || '—'
}

function logStatusClass(s) {
  if (s === 'success' || s === 'parsed') return 'pill-ok'
  if (s === 'fallback') return 'pill-warn'
  return 'pill-err'
}

function logStatusLabel(s) {
  if (s === 'success') return '成功入库'
  if (s === 'parsed') return '解析完成'
  if (s === 'fallback') return '降级兜底'
  if (s === 'failed') return '执行失败'
  return s || '—'
}

function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return String(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

onMounted(async () => {
  await loadOverview()
  if (chartElRef.value && typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      chartInstance?.resize()
    })
    resizeObserver.observe(chartElRef.value)
  }
  if (auth.isAdmin) {
    await Promise.all([loadImportLogs(1), loadAdminPublicBooks()])
  }
})

onBeforeUnmount(() => {
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.board-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.12fr);
  gap: 16px;
  align-items: start;
}

@media (max-width: 920px) {
  .board-grid {
    grid-template-columns: 1fr;
  }
}

.board-col {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

.card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}

.card-head h3 {
  margin: 0;
  font-size: 16px;
  color: var(--ink);
}

.card-sub {
  margin: 3px 0 0;
  font-size: 12.5px;
  color: var(--ink-muted);
}

.card-count {
  font-size: 12px;
  color: var(--ink-muted);
}

.empty-inline {
  padding: 20px 10px;
  text-align: center;
  color: var(--ink-muted);
  font-size: 13px;
}

/* 到期词列表 */
.word-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.word-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-sm);
  background: var(--paper);
}

.wr-main {
  min-width: 0;
}

.wr-top {
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
}

.wr-word {
  font-family: var(--font-serif);
  font-size: 16px;
  font-weight: 700;
  color: var(--ink);
}

.wr-phonetic {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--ink-muted);
}

.mini-err {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--red-soft);
  color: var(--red);
  font-weight: 600;
}

.wr-zh {
  font-size: 12.5px;
  color: var(--ink-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.wr-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.expand-btn {
  align-self: center;
  margin-top: 4px;
}

/* 高频错词排行 */
.wrong-bars {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.wrong-row-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.wrong-word-info {
  display: flex;
  align-items: baseline;
  gap: 8px;
  min-width: 0;
}

.word-link {
  border: none;
  background: transparent;
  padding: 0;
  font-family: var(--font-serif);
  font-size: 15.5px;
  font-weight: 700;
  color: var(--ink);
  cursor: pointer;
}

.word-link:hover {
  color: var(--blue);
  text-decoration: underline;
}

.wrong-zh {
  font-size: 12.5px;
  color: var(--ink-muted);
}

.wrong-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.wrong-count-tag {
  font-size: 12px;
  font-weight: 700;
  color: var(--red);
}

.wrong-due-tag {
  font-size: 11.5px;
  color: var(--ink-muted);
}

.bar-track {
  height: 7px;
  border-radius: 999px;
  background: var(--red-soft);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: var(--red);
  border-radius: 999px;
}

/* ECharts 容器 */
.range-toggle {
  display: flex;
  gap: 6px;
}

.trend-chart {
  width: 100%;
  height: 240px;
}

/* 近期战报 */
.session-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.session-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-sm);
}

.sr-left {
  min-width: 0;
}

.sr-title-line {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.sr-title {
  font-weight: 600;
  color: var(--ink);
}

.sr-meta {
  font-size: 12px;
  color: var(--ink-muted);
  margin-top: 2px;
}

.sr-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.sr-score {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  font-variant-numeric: tabular-nums;
  line-height: 1.25;
}

.sr-score span {
  font-size: 11.5px;
  color: var(--ink-muted);
}

/* 管理员专区 */
.rbac-locked-box {
  padding: 14px 16px;
  border-radius: var(--radius-sm);
  background: var(--sheet);
  border: 1px dashed var(--hairline-strong);
  color: var(--ink-muted);
  font-size: 13px;
}

.admin-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}

.log-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.filter-input {
  width: auto;
  min-width: 150px;
  height: 34px;
  padding: 4px 10px;
  font-size: 13px;
}

.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-sm);
}

.audit-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}

.audit-table th,
.audit-table td {
  padding: 9px 10px;
  border-bottom: 1px solid var(--hairline);
  text-align: left;
  white-space: nowrap;
}

.audit-table th {
  background: var(--sheet);
  color: var(--ink-muted);
  font-weight: 600;
}

.audit-table tr:last-child td {
  border-bottom: none;
}

.mono-cell {
  font-family: var(--font-mono);
  font-size: 12px;
}

.err-msg-cell {
  max-width: 240px;
  white-space: normal !important;
  color: var(--ink-muted);
}

.empty-cell {
  text-align: center !important;
  color: var(--ink-muted);
  padding: 20px !important;
}

.pager-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 12px;
  flex-wrap: wrap;
}

.pager-info {
  font-size: 12.5px;
  color: var(--ink-muted);
}

.pager-btns {
  display: flex;
  gap: 6px;
}

.gov-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.gov-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-sm);
}

.gov-title {
  font-weight: 700;
  color: var(--ink);
}

.gov-meta {
  font-size: 12.5px;
  color: var(--ink-muted);
  margin-top: 2px;
}

.btn-danger-outline {
  color: var(--red);
  border-color: #fca5a5;
  background: var(--red-soft);
}

/* 弹窗 */
.modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(23, 37, 84, 0.35);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  z-index: 60;
}

.modal-card {
  width: min(760px, 100%);
  max-height: 85vh;
  overflow: auto;
  background: var(--paper);
  border-radius: var(--radius-md);
  border: 1px solid var(--hairline);
  padding: 18px 20px;
}

.modal-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}

.modal-head h3 {
  margin: 0;
  font-size: 17px;
  color: var(--ink);
}

.modal-table-wrap {
  max-height: 55vh;
  overflow: auto;
}

.modal-diff-cell {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.raw-note {
  font-size: 12px;
  color: var(--ink-muted);
}
</style>
