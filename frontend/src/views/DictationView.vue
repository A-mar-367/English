<template>
  <div class="dictation-page">
    <div class="page-head">
      <div>
        <h2>沉浸式听写考场</h2>
        <p class="page-desc">
          支持「在线拼写（红笔逐字母 Diff）」与「纸笔定时播报」双模式，结算后按艾宾浩斯间隔自动重排下次复听。
        </p>
      </div>
      <div class="head-actions">
        <span class="status-pill" :class="mode === 'typing' ? 'pill-ok' : 'pill-warn'">
          {{ mode === 'typing' ? '在线拼写 · 红笔批改' : '纸笔模式 · 定时播报' }}
        </span>
      </div>
    </div>

    <!-- 顶部考场配置条（开考前 / 战报页可调整） -->
    <section class="panel config-bar" :class="{ locked: isExamActive }">
      <div class="config-grid">
        <label class="cfg-field cfg-scope">
          <span class="cfg-label">听写队列来源</span>
          <select
            v-model="selectedScopeKey"
            class="input cfg-select"
            :disabled="isExamActive || loadingQueue"
            data-testid="dictation-scope-select"
            @change="handleScopeSelectChange"
          >
            <option value="due">今日到期复听（{{ auth.user?.stats?.due_count ?? 0 }} 词）</option>
            <option value="wrong">高频错词专项（{{ auth.user?.stats?.wrong_count ?? 0 }} 词）</option>
            <option v-if="singleWordOption" :value="singleWordOption.key">
              {{ singleWordOption.label }}
            </option>
            <optgroup v-if="myBooks.length" label="我的个人词单">
              <option v-for="b in myBooks" :key="b.id" :value="`book:${b.id}`">
                {{ b.title }}（{{ b.word_count }} 词）
              </option>
            </optgroup>
          </select>
        </label>

        <div class="cfg-field">
          <span class="cfg-label">听写模式</span>
          <div class="seg-group" role="radiogroup" aria-label="听写模式">
            <button
              type="button"
              class="seg-btn"
              :class="{ active: mode === 'typing' }"
              :disabled="isExamActive"
              data-testid="mode-typing-btn"
              @click="mode = 'typing'"
            >
              在线拼写
            </button>
            <button
              type="button"
              class="seg-btn"
              :class="{ active: mode === 'paper' }"
              :disabled="isExamActive"
              data-testid="mode-paper-btn"
              @click="mode = 'paper'"
            >
              纸笔播报
            </button>
          </div>
        </div>

        <label class="cfg-field cfg-compact">
          <span class="cfg-label">发音口音</span>
          <select v-model="accent" class="input cfg-select" :disabled="isExamActive">
            <option value="en-US">美音 (US)</option>
            <option value="en-GB">英音 (UK)</option>
          </select>
        </label>

        <label class="cfg-field cfg-compact">
          <span class="cfg-label">播报语速</span>
          <select v-model.number="speechRate" class="input cfg-select" :disabled="isExamActive">
            <option :value="0.75">0.75x 慢速</option>
            <option :value="1.0">1.0x 标准</option>
            <option :value="1.2">1.2x 快速</option>
          </select>
        </label>
      </div>

      <div class="config-toggles">
        <label class="toggle-item">
          <input v-model="showZhHint" type="checkbox" :disabled="isExamActive" />
          <span>听写时显示中文释义提示</span>
        </label>
        <label class="toggle-item">
          <input v-model="shuffleWords" type="checkbox" :disabled="isExamActive" />
          <span>开考前随机乱序</span>
        </label>
        <span v-if="isExamActive" class="lock-hint">本轮听写进行中，结束后可更换配置</span>
      </div>
    </section>

    <!-- 阶段 1：准备开考 -->
    <section v-if="phase === 'setup'" class="panel stage-card">
      <div v-if="loadingQueue" class="empty-box">正在从后端加载听写队列…</div>

      <div v-else-if="!queueWords.length" class="empty-box">
        <p class="empty-title">当前队列「{{ queueTitle }}」暂无待听写单词</p>
        <p class="empty-sub">
          你可以切换上方的个人词单，或先去工作台拍照 / 粘贴备忘录录入生词。
        </p>
        <div class="empty-actions">
          <RouterLink class="btn btn-primary" to="/import">去速录导入生词</RouterLink>
          <RouterLink class="btn" to="/wordbooks">管理我的词单</RouterLink>
        </div>
      </div>

      <div v-else class="setup-body">
        <div class="setup-top">
          <div>
            <div class="queue-kicker">本轮听写清单</div>
            <h3 class="queue-title" data-testid="queue-title">{{ queueTitle }}</h3>
            <p class="queue-meta">
              共 <strong>{{ queueWords.length }}</strong> 词 ·
              {{ mode === 'typing' ? '逐词在线盲打，回车即时红笔比对，末题统一写入数据库' : '按设定遍数与间隔自动朗读，播完后核对纸面手写结果' }}
            </p>
          </div>
          <button type="button" class="btn btn-soft" @click="handleSampleVoice">
            试听 “practice”
          </button>
        </div>

        <!-- 纸笔模式专属参数 -->
        <div v-if="mode === 'paper'" class="panel-muted paper-opts">
          <div class="paper-opt-row">
            <label class="cfg-field">
              <span class="cfg-label">每词连读遍数</span>
              <select v-model.number="paperRepeats" class="input cfg-select" data-testid="paper-repeats-select">
                <option :value="1">连读 1 遍</option>
                <option :value="2">连读 2 遍（推荐）</option>
                <option :value="3">连读 3 遍</option>
              </select>
            </label>
            <label class="cfg-field">
              <span class="cfg-label">每词写字留白倒计时</span>
              <select v-model.number="paperPauseSec" class="input cfg-select" data-testid="paper-pause-select">
                <option :value="3">3 秒（速写）</option>
                <option :value="5">5 秒（标准）</option>
                <option :value="8">8 秒（从容）</option>
              </select>
            </label>
            <label class="toggle-item paper-zh-toggle">
              <input v-model="paperSpeakZh" type="checkbox" />
              <span>英文读完后附带朗读中文释义</span>
            </label>
          </div>
        </div>

        <!-- 待考词汇概览标签（隐藏具体拼写防剧透，仅显示词数与备注概览） -->
        <div class="preview-strip">
          <span class="preview-pill">含个人备注词条：{{ notedWordCount }} 个</span>
          <span class="preview-pill">历史曾拼错词条：{{ wrongHistoryCount }} 个</span>
          <span class="preview-pill">答错词将自动设为「今日立即复听」</span>
        </div>

        <div class="setup-footer">
          <button
            type="button"
            class="btn btn-primary start-btn"
            data-testid="start-dictation-btn"
            @click="startRound()"
          >
            开始本轮听写（共 {{ queueWords.length }} 词）
          </button>
        </div>
      </div>
    </section>

    <!-- 阶段 2A：在线拼写进行中 -->
    <section v-else-if="phase === 'typing' && currentWord" class="panel stage-card exam-paper">
      <div class="exam-topbar">
        <div class="exam-progress-meta">
          <span class="progress-text" data-testid="typing-progress">
            第 {{ currentIndex + 1 }} / {{ activeWords.length }} 词
          </span>
          <span class="progress-sub">
            已答对 {{ typingCorrectSoFar }} 词 · 用时 {{ formatSec(elapsedSec) }}
          </span>
        </div>
        <button type="button" class="btn btn-sm" @click="abortRound">退出本轮</button>
      </div>

      <div class="progress-track">
        <div
          class="progress-fill"
          :style="{ width: `${((currentIndex + (currentFeedback ? 1 : 0)) / activeWords.length) * 100}%` }"
        ></div>
      </div>

      <div class="typing-stage">
        <div class="audio-hero">
          <button
            type="button"
            class="btn btn-soft audio-play-btn"
            data-testid="replay-audio-btn"
            @click="speakCurrentWord"
          >
            播放单词发音（Ctrl + Space）
          </button>
          <span class="audio-meta">{{ accent === 'en-US' ? '美音' : '英音' }} · {{ speechRate }}x</span>
        </div>

        <div v-if="showZhHint || currentWord.user_note" class="hint-card">
          <div v-if="showZhHint" class="hint-zh">
            {{ currentWord.meaning_zh || '（暂无中文释义）' }}
          </div>
          <div v-if="currentWord.user_note" class="hint-note">
            语境备注：{{ currentWord.user_note }}
          </div>
        </div>

        <form class="typing-form" @submit.prevent="handleTypingSubmit">
          <input
            ref="typingInputRef"
            v-model="typingInput"
            type="text"
            class="typing-input"
            :class="{
              'input-ok': currentFeedback?.isCorrect,
              'input-err': currentFeedback && !currentFeedback.isCorrect
            }"
            :readonly="Boolean(currentFeedback)"
            placeholder="听音后在此输入英文拼写，按 Enter 核对…"
            autocomplete="off"
            autocorrect="off"
            autocapitalize="off"
            spellcheck="false"
            data-testid="typing-input"
            @keydown.ctrl.space.prevent="speakCurrentWord"
          />

          <div class="typing-actions">
            <template v-if="!currentFeedback">
              <button type="submit" class="btn btn-primary" data-testid="typing-check-btn">
                提交核对（Enter）
              </button>
              <button
                type="button"
                class="btn"
                data-testid="typing-skip-btn"
                @click="handleGiveUpWord"
              >
                不会 / 看答案
              </button>
            </template>
            <template v-else>
              <button
                type="submit"
                class="btn btn-primary"
                :disabled="submitting"
                data-testid="typing-next-btn"
              >
                {{
                  isLastWord
                    ? (submitting ? '正在写入数据库并生成战报…' : '完成并生成红笔战报（Enter）')
                    : '下一词（Enter）'
                }}
              </button>
            </template>
          </div>
        </form>

        <!-- 即时红笔反馈区 -->
        <div
          v-if="currentFeedback"
          class="feedback-box"
          :class="currentFeedback.isCorrect ? 'fb-ok' : 'fb-err'"
          data-testid="typing-feedback"
        >
          <div class="fb-head">
            <span class="status-pill" :class="currentFeedback.isCorrect ? 'pill-ok' : 'pill-err'">
              {{ currentFeedback.isCorrect ? '拼写完全正确' : '拼写有误 · 红笔批改' }}
            </span>
            <span class="fb-word-serif">{{ currentWord.word }}</span>
            <span v-if="currentWord.phonetic" class="fb-phonetic">{{ currentWord.phonetic }}</span>
          </div>

          <div v-if="!currentFeedback.isCorrect" class="fb-diff-row">
            <span class="fb-diff-label">逐字母批改：</span>
            <SpellingDiffBar :segments="currentFeedback.segments" :fallback-text="currentWord.word" size="lg" />
            <span class="fb-legend">（删除线 = 多拼/错拼，红底 = 漏拼应补）</span>
          </div>

          <div class="fb-zh">{{ currentWord.meaning_zh || '—' }}</div>
        </div>
      </div>
    </section>

    <!-- 阶段 2B：纸笔定时播报进行中 -->
    <section v-else-if="phase === 'paper-playing' && currentWord" class="panel stage-card paper-stage">
      <div class="exam-topbar">
        <div class="exam-progress-meta">
          <span class="progress-text" data-testid="paper-progress">
            第 {{ currentIndex + 1 }} / {{ activeWords.length }} 词
          </span>
          <span class="progress-sub">
            纸笔模式 · 每词 {{ paperRepeats }} 遍 · 留白 {{ paperPauseSec }} 秒 · 已用 {{ formatSec(elapsedSec) }}
          </span>
        </div>
        <button type="button" class="btn btn-sm" @click="abortRound">退出</button>
      </div>

      <div class="progress-track">
        <div
          class="progress-fill"
          :style="{ width: `${((currentIndex + 1) / activeWords.length) * 100}%` }"
        ></div>
      </div>

      <div class="paper-center">
        <div class="paper-index-badge">No. {{ String(currentIndex + 1).padStart(2, '0') }}</div>

        <div class="paper-status-line" data-testid="paper-status">
          <template v-if="paperPaused">已暂停播报，点击「继续」恢复倒计时</template>
          <template v-else-if="paperStep === 'speaking'">
            正在朗读第 {{ paperRepeatDone }} / {{ paperRepeats }} 遍…
          </template>
          <template v-else>
            请在纸上书写，距下一词还有 <strong>{{ paperCountdown }}</strong> 秒
          </template>
        </div>

        <div v-if="showZhHint || currentWord.user_note" class="hint-card paper-hint">
          <div v-if="showZhHint" class="hint-zh">{{ currentWord.meaning_zh || '—' }}</div>
          <div v-if="currentWord.user_note" class="hint-note">语境备注：{{ currentWord.user_note }}</div>
        </div>

        <div class="peek-row">
          <button type="button" class="btn btn-sm" @click="paperPeekWord = !paperPeekWord">
            {{ paperPeekWord ? '隐藏当前拼写' : '临时偷看拼写' }}
          </button>
          <span v-if="paperPeekWord" class="peek-word">{{ currentWord.word }}</span>
        </div>

        <div class="paper-controls">
          <button type="button" class="btn" @click="togglePaperPause">
            {{ paperPaused ? '继续播报' : '暂停' }}
          </button>
          <button type="button" class="btn btn-soft" @click="rereadPaperWord">重读当前词</button>
          <button type="button" class="btn" @click="advancePaperWord">
            {{ isLastWord ? '结束播报去核对' : '下一词' }}
          </button>
          <button
            type="button"
            class="btn btn-primary"
            data-testid="paper-finish-now-btn"
            @click="enterPaperCheck"
          >
            提前结束并核对
          </button>
        </div>
      </div>
    </section>

    <!-- 阶段 2C：纸笔核对勾选清单 -->
    <section v-else-if="phase === 'paper-check'" class="panel stage-card">
      <div class="check-head">
        <div>
          <h3 style="margin: 0; color: var(--ink);">纸笔核对清单</h3>
          <p class="page-desc" style="margin-top: 4px;">
            请对照刚刚写在纸上的答案：默认全部标为「写对」，<strong>点选你写错或漏写的单词</strong>即可标红记错。
          </p>
        </div>
        <div class="check-summary">
          写对 <strong style="color: var(--green);">{{ paperCheckCorrectCount }}</strong> /
          写错 <strong style="color: var(--red);">{{ paperCheckWrongCount }}</strong>
        </div>
      </div>

      <div class="paper-check-list" data-testid="paper-check-list">
        <div
          v-for="(item, idx) in paperCheckItems"
          :key="item.word.id"
          class="paper-check-row"
          :class="{ wrong: !item.isCorrect }"
          :data-testid="`paper-check-item-${idx}`"
          @click="item.isCorrect = !item.isCorrect"
        >
          <div class="pcr-left">
            <span class="pcr-num">{{ idx + 1 }}</span>
            <div>
              <div class="pcr-word-line">
                <span class="pcr-word">{{ item.word.word }}</span>
                <span v-if="item.word.phonetic" class="pcr-phonetic">{{ item.word.phonetic }}</span>
              </div>
              <div class="pcr-zh">{{ item.word.meaning_zh || '—' }}</div>
            </div>
          </div>

          <div class="pcr-right">
            <button
              type="button"
              class="btn btn-sm"
              @click.stop="speakWord(item.word.word, { lang: accent, rate: speechRate })"
            >
              读音
            </button>
            <span class="status-pill" :class="item.isCorrect ? 'pill-ok' : 'pill-err'">
              {{ item.isCorrect ? '写对了 ✓' : '写错了 ✗' }}
            </span>
          </div>
        </div>
      </div>

      <div class="check-footer">
        <button type="button" class="btn" @click="abortRound">放弃本次记录</button>
        <button
          type="button"
          class="btn btn-primary"
          :disabled="submitting"
          data-testid="paper-submit-btn"
          @click="submitPaperRound"
        >
          {{ submitting ? '正在保存听写记录…' : `提交纸笔结果（${paperCheckCorrectCount}/${paperCheckItems.length} 正确）` }}
        </button>
      </div>
    </section>

    <!-- 阶段 3：服务端权威红笔战报 -->
    <section v-else-if="phase === 'report' && sessionReport" class="panel stage-card" data-testid="dictation-report">
      <div class="report-head">
        <div>
          <div class="queue-kicker">服务端批改战报 · 已落库并重排复听计划</div>
          <h3 class="queue-title">{{ sessionReport.wordbook_title }}</h3>
        </div>
        <span class="status-pill" :class="sessionReport.mode === 'typing' ? 'pill-ok' : 'pill-warn'">
          {{ sessionReport.mode === 'typing' ? '在线拼写模式' : '纸笔自检模式' }}
        </span>
      </div>

      <div class="metrics-row" style="margin-top: 14px;">
        <div class="metric-box">
          <div class="metric-label">本轮正确率</div>
          <div
            class="metric-val"
            :style="{ color: sessionReport.accuracy >= 80 ? 'var(--green)' : sessionReport.accuracy >= 60 ? 'var(--blue)' : 'var(--red)' }"
            data-testid="report-accuracy"
          >
            {{ sessionReport.accuracy }}%
          </div>
        </div>
        <div class="metric-box">
          <div class="metric-label">答对 / 总词数</div>
          <div class="metric-val" data-testid="report-ratio">
            {{ sessionReport.correct_count }} / {{ sessionReport.total_count }}
          </div>
        </div>
        <div class="metric-box">
          <div class="metric-label">拼错待重练</div>
          <div class="metric-val" style="color: var(--red);">
            {{ sessionReport.total_count - sessionReport.correct_count }}
          </div>
        </div>
        <div class="metric-box">
          <div class="metric-label">本轮用时</div>
          <div class="metric-val">{{ formatSec(sessionReport.duration_sec) }}</div>
        </div>
      </div>

      <div class="report-table-wrap">
        <table class="report-table">
          <thead>
            <tr>
              <th style="width: 48px;">#</th>
              <th>标准单词</th>
              <th>你的作答 / 红笔逐字母批改</th>
              <th style="width: 90px;">判定</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(rec, idx) in sessionReport.records" :key="rec.id || idx" :class="{ 'row-err': !rec.is_correct }">
              <td class="num-cell">{{ idx + 1 }}</td>
              <td>
                <div class="report-word-cell">
                  <button
                    type="button"
                    class="word-audio-link"
                    title="点击听读音"
                    @click="speakWord(rec.expected_word, { lang: accent, rate: speechRate })"
                  >
                    {{ rec.expected_word }}
                  </button>
                </div>
              </td>
              <td>
                <template v-if="sessionReport.mode === 'typing'">
                  <div v-if="rec.is_correct" class="ok-input-text">{{ rec.user_input }}</div>
                  <div v-else class="diff-cell-wrap">
                    <SpellingDiffBar :segments="rec.diff" :fallback-text="rec.expected_word" size="md" />
                    <span class="raw-typed">（原拼：{{ rec.user_input || '未作答' }}）</span>
                  </div>
                </template>
                <span v-else class="paper-rec-note">{{ rec.user_input }}</span>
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

      <div class="report-actions">
        <button
          v-if="wrongWordsFromReport.length"
          type="button"
          class="btn btn-danger"
          data-testid="retry-wrong-btn"
          @click="practiceWrongOnly"
        >
          立刻只练错词（{{ wrongWordsFromReport.length }}）
        </button>
        <button type="button" class="btn btn-primary" @click="startRound(activeWords, queueTitle)">
          再听一轮
        </button>
        <RouterLink class="btn" to="/dashboard">去复听看板看趋势</RouterLink>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getDictationQueueApi, submitDictationSessionApi } from '@/api/dictation'
import { listMyWordbooksApi } from '@/api/wordbooks'
import SpellingDiffBar from '@/components/SpellingDiffBar.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { cancelSpeech, speakItems, speakWord } from '@/utils/speech'
import { computeSpellingDiff } from '@/utils/spellingDiff'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

// 配置项
const myBooks = ref([])
const selectedScopeKey = ref('due')
const singleWordOption = ref(null)
const mode = ref('typing')
const accent = ref('en-US')
const speechRate = ref(1.0)
const showZhHint = ref(true)
const shuffleWords = ref(false)

// 纸笔播报参数
const paperRepeats = ref(2)
const paperPauseSec = ref(5)
const paperSpeakZh = ref(false)

// 队列数据
const loadingQueue = ref(false)
const queueTitle = ref('今日到期复听队列')
const queueWordbookId = ref(null)
const queueWords = ref([])

// 运行态：setup | typing | paper-playing | paper-check | report
const phase = ref('setup')
const activeWords = ref([])
const currentIndex = ref(0)
const elapsedSec = ref(0)
const submitting = ref(false)
let elapsedTimer = null

// 在线拼写态
const typingInputRef = ref(null)
const typingInput = ref('')
const currentFeedback = ref(null)
const typingRecords = ref([])

// 纸笔播报态
const paperStep = ref('speaking') // speaking | countdown
const paperRepeatDone = ref(1)
const paperCountdown = ref(5)
const paperPaused = ref(false)
const paperPeekWord = ref(false)
const paperReachedIndex = ref(0)
const paperCheckItems = ref([])
let paperTimer = null

// 战报态
const sessionReport = ref(null)

const isExamActive = computed(
  () => phase.value === 'typing' || phase.value === 'paper-playing' || phase.value === 'paper-check'
)
const currentWord = computed(() => activeWords.value[currentIndex.value] || null)
const isLastWord = computed(() => currentIndex.value >= activeWords.value.length - 1)
const notedWordCount = computed(() => queueWords.value.filter((w) => (w.user_note || '').trim()).length)
const wrongHistoryCount = computed(() => queueWords.value.filter((w) => (w.wrong_count || 0) > 0).length)
const typingCorrectSoFar = computed(() => typingRecords.value.filter((r) => r.isCorrect).length)
const paperCheckCorrectCount = computed(() => paperCheckItems.value.filter((i) => i.isCorrect).length)
const paperCheckWrongCount = computed(() => paperCheckItems.value.filter((i) => !i.isCorrect).length)

const wrongWordsFromReport = computed(() => {
  if (!sessionReport.value?.records?.length) return []
  const byId = new Map(activeWords.value.map((w) => [w.id, w]))
  const byWord = new Map(activeWords.value.map((w) => [w.word.toLowerCase(), w]))
  const list = []
  for (const rec of sessionReport.value.records) {
    if (rec.is_correct) continue
    const found = (rec.word_item_id && byId.get(rec.word_item_id)) || byWord.get(rec.expected_word.toLowerCase())
    if (found) list.push(found)
  }
  return list
})

function formatSec(sec) {
  const s = Math.max(0, Number(sec) || 0)
  const m = Math.floor(s / 60)
  const r = s % 60
  return m > 0 ? `${m}分${String(r).padStart(2, '0')}秒` : `${r}秒`
}

function clearAllTimers() {
  if (elapsedTimer) {
    clearInterval(elapsedTimer)
    elapsedTimer = null
  }
  if (paperTimer) {
    clearTimeout(paperTimer)
    paperTimer = null
  }
  cancelSpeech()
}

function startElapsedClock() {
  if (elapsedTimer) clearInterval(elapsedTimer)
  elapsedSec.value = 0
  elapsedTimer = setInterval(() => {
    elapsedSec.value += 1
  }, 1000)
}

async function loadMyBooks() {
  try {
    myBooks.value = await listMyWordbooksApi()
  } catch {
    myBooks.value = []
  }
}

async function loadQueueFromParams(params) {
  loadingQueue.value = true
  try {
    const res = await getDictationQueueApi(params)
    queueTitle.value = res.title
    queueWordbookId.value = res.wordbook_id ?? null
    queueWords.value = res.words || []
    if (params.scope === 'word' && res.words?.length) {
      singleWordOption.value = {
        key: `word:${params.word_id}`,
        label: `单练 · ${res.words[0].word}`
      }
      selectedScopeKey.value = `word:${params.word_id}`
    } else if (params.scope !== 'word') {
      singleWordOption.value = null
    }
  } catch (err) {
    queueWords.value = []
    toast.show(err.message || '加载听写队列失败', true)
  } finally {
    loadingQueue.value = false
  }
}

async function syncFromRouteQuery() {
  const q = route.query
  if (q.wordId) {
    const wid = Number(q.wordId)
    if (Number.isInteger(wid) && wid > 0) {
      await loadQueueFromParams({ scope: 'word', word_id: wid })
      return
    }
  }
  if (q.bookId) {
    const bid = Number(q.bookId)
    if (Number.isInteger(bid) && bid > 0) {
      selectedScopeKey.value = `book:${bid}`
      await loadQueueFromParams({ scope: 'book', book_id: bid })
      return
    }
  }
  if (q.scope === 'wrong') {
    selectedScopeKey.value = 'wrong'
    await loadQueueFromParams({ scope: 'wrong' })
    return
  }
  selectedScopeKey.value = 'due'
  await loadQueueFromParams({ scope: 'due' })
}

async function handleScopeSelectChange() {
  if (isExamActive.value) return
  phase.value = 'setup'
  sessionReport.value = null
  const val = selectedScopeKey.value
  if (val.startsWith('book:')) {
    const bid = Number(val.slice(5))
    router.replace({ path: '/dictation', query: { bookId: String(bid) } })
    await loadQueueFromParams({ scope: 'book', book_id: bid })
  } else if (val.startsWith('word:')) {
    const wid = Number(val.slice(5))
    await loadQueueFromParams({ scope: 'word', word_id: wid })
  } else {
    router.replace({ path: '/dictation', query: { scope: val } })
    await loadQueueFromParams({ scope: val })
  }
}

function handleSampleVoice() {
  const ok = speakWord('practice', {
    lang: accent.value,
    rate: speechRate.value,
    onError: (msg) => toast.show(msg, true)
  })
  if (ok) toast.show(`已按 ${accent.value === 'en-US' ? '美音' : '英音'} ${speechRate.value}x 试听 practice`)
}

function buildOrderedWords(sourceList) {
  const arr = [...sourceList]
  if (shuffleWords.value && arr.length > 1) {
    for (let i = arr.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1))
      ;[arr[i], arr[j]] = [arr[j], arr[i]]
    }
  }
  return arr
}

function startRound(customWords = null, customTitle = null) {
  const base = customWords || queueWords.value
  if (!base.length) {
    toast.show('当前队列没有可听写的单词', true)
    return
  }
  clearAllTimers()
  if (customTitle) queueTitle.value = customTitle
  activeWords.value = buildOrderedWords(base)
  currentIndex.value = 0
  sessionReport.value = null
  startElapsedClock()

  if (mode.value === 'typing') {
    typingRecords.value = []
    typingInput.value = ''
    currentFeedback.value = null
    phase.value = 'typing'
    nextTick(() => {
      typingInputRef.value?.focus()
      speakCurrentWord()
    })
  } else {
    paperPaused.value = false
    paperPeekWord.value = false
    paperReachedIndex.value = 0
    phase.value = 'paper-playing'
    runPaperWordStep(1)
  }
}

function speakCurrentWord() {
  if (!currentWord.value) return
  speakWord(currentWord.value.word, {
    lang: accent.value,
    rate: speechRate.value
  })
}

function handleTypingSubmit() {
  if (!currentWord.value) return
  if (currentFeedback.value) {
    goNextTypingWord()
    return
  }
  const raw = typingInput.value.trim()
  if (!raw) {
    toast.show('请先输入拼写，或点击「不会 / 看答案」', true)
    typingInputRef.value?.focus()
    return
  }
  commitLocalTypingAnswer(raw)
}

function handleGiveUpWord() {
  if (!currentWord.value || currentFeedback.value) return
  typingInput.value = ''
  commitLocalTypingAnswer('')
}

function commitLocalTypingAnswer(userInput) {
  const wordObj = currentWord.value
  const { isCorrect, segments } = computeSpellingDiff(wordObj.word, userInput)
  const record = {
    word_item_id: wordObj.id,
    expected_word: wordObj.word,
    user_input: userInput,
    isCorrect,
    segments
  }
  currentFeedback.value = record
  typingRecords.value.push(record)
}

async function goNextTypingWord() {
  if (submitting.value) return
  if (!isLastWord.value) {
    currentIndex.value += 1
    typingInput.value = ''
    currentFeedback.value = null
    nextTick(() => {
      typingInputRef.value?.focus()
      speakCurrentWord()
    })
    return
  }
  await submitTypingRound()
}

async function submitTypingRound() {
  if (submitting.value || !typingRecords.value.length) return
  submitting.value = true
  try {
    const duration = Math.max(1, elapsedSec.value)
    const report = await submitDictationSessionApi({
      wordbook_id: queueWordbookId.value,
      wordbook_title: queueTitle.value,
      mode: 'typing',
      duration_sec: duration,
      records: typingRecords.value.map((r) => ({
        word_item_id: r.word_item_id,
        expected_word: r.expected_word,
        user_input: r.user_input
      }))
    })
    clearAllTimers()
    sessionReport.value = report
    phase.value = 'report'
    await auth.refreshMe()
    toast.show(`本轮听写已入库：正确率 ${report.accuracy}%（${report.correct_count}/${report.total_count}）`)
  } catch (err) {
    toast.show(err.message || '提交听写结果失败', true)
  } finally {
    submitting.value = false
  }
}

// ===== 纸笔定时播报引擎 =====
function runPaperWordStep(repeatNum) {
  if (phase.value !== 'paper-playing' || !currentWord.value) return
  paperReachedIndex.value = Math.max(paperReachedIndex.value, currentIndex.value)
  paperStep.value = 'speaking'
  paperRepeatDone.value = repeatNum
  paperPeekWord.value = false

  const wordObj = currentWord.value
  const isFinalRepeat = repeatNum >= paperRepeats.value
  const items = [{ text: wordObj.word, lang: accent.value, rate: speechRate.value }]
  if (isFinalRepeat && paperSpeakZh.value && wordObj.meaning_zh) {
    items.push({ text: wordObj.meaning_zh, lang: 'zh-CN', rate: 1.0 })
  }
  speakItems(items)

  if (paperTimer) clearTimeout(paperTimer)
  const speakDelayMs = isFinalRepeat && paperSpeakZh.value ? 2200 : 1500
  paperTimer = setTimeout(() => {
    if (paperPaused.value || phase.value !== 'paper-playing') return
    if (repeatNum < paperRepeats.value) {
      runPaperWordStep(repeatNum + 1)
    } else {
      startPaperCountdown(paperPauseSec.value)
    }
  }, speakDelayMs)
}

function startPaperCountdown(secondsLeft) {
  if (phase.value !== 'paper-playing') return
  paperStep.value = 'countdown'
  paperCountdown.value = secondsLeft
  if (paperTimer) clearTimeout(paperTimer)
  if (secondsLeft <= 0) {
    advancePaperWord()
    return
  }
  paperTimer = setTimeout(() => {
    if (paperPaused.value || phase.value !== 'paper-playing') return
    startPaperCountdown(secondsLeft - 1)
  }, 1000)
}

function togglePaperPause() {
  paperPaused.value = !paperPaused.value
  if (paperPaused.value) {
    if (paperTimer) clearTimeout(paperTimer)
    cancelSpeech()
  } else if (paperStep.value === 'countdown') {
    startPaperCountdown(paperCountdown.value)
  } else {
    runPaperWordStep(paperRepeatDone.value)
  }
}

function rereadPaperWord() {
  paperPaused.value = false
  runPaperWordStep(1)
}

function advancePaperWord() {
  if (paperTimer) clearTimeout(paperTimer)
  cancelSpeech()
  if (!isLastWord.value) {
    currentIndex.value += 1
    paperPaused.value = false
    runPaperWordStep(1)
  } else {
    enterPaperCheck()
  }
}

function enterPaperCheck() {
  if (paperTimer) clearTimeout(paperTimer)
  cancelSpeech()
  const count = Math.min(activeWords.value.length, paperReachedIndex.value + 1)
  paperCheckItems.value = activeWords.value.slice(0, count).map((w) => ({
    word: w,
    isCorrect: true
  }))
  phase.value = 'paper-check'
}

async function submitPaperRound() {
  if (submitting.value || !paperCheckItems.value.length) return
  submitting.value = true
  try {
    const duration = Math.max(1, elapsedSec.value)
    const report = await submitDictationSessionApi({
      wordbook_id: queueWordbookId.value,
      wordbook_title: queueTitle.value,
      mode: 'paper',
      duration_sec: duration,
      records: paperCheckItems.value.map((item) => ({
        word_item_id: item.word.id,
        expected_word: item.word.word,
        user_input: '',
        is_correct: item.isCorrect
      }))
    })
    clearAllTimers()
    sessionReport.value = report
    phase.value = 'report'
    await auth.refreshMe()
    toast.show(`纸笔听写已归档：正确率 ${report.accuracy}%（${report.correct_count}/${report.total_count}）`)
  } catch (err) {
    toast.show(err.message || '提交纸笔结果失败', true)
  } finally {
    submitting.value = false
  }
}

function practiceWrongOnly() {
  const wrongs = wrongWordsFromReport.value
  if (!wrongs.length) return
  const baseTitle = queueTitle.value.replace(/^错词即时重练 · /, '')
  startRound(wrongs, `错词即时重练 · ${baseTitle}`)
}

function abortRound() {
  clearAllTimers()
  phase.value = 'setup'
  sessionReport.value = null
}

watch(
  () => route.query,
  () => {
    if (!isExamActive.value) {
      phase.value = 'setup'
      sessionReport.value = null
      syncFromRouteQuery()
    }
  }
)

onMounted(async () => {
  await loadMyBooks()
  await syncFromRouteQuery()
})

onBeforeUnmount(() => {
  clearAllTimers()
})
</script>

<style scoped>
.dictation-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.config-bar.locked {
  opacity: 0.78;
}

.config-grid {
  display: grid;
  grid-template-columns: minmax(220px, 1.8fr) auto minmax(120px, 0.8fr) minmax(120px, 0.8fr);
  gap: 12px;
  align-items: end;
}

@media (max-width: 860px) {
  .config-grid {
    grid-template-columns: 1fr 1fr;
  }
  .cfg-scope {
    grid-column: 1 / -1;
  }
}

@media (max-width: 520px) {
  .config-grid {
    grid-template-columns: 1fr;
  }
}

.cfg-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.cfg-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-muted);
}

.cfg-select {
  height: 38px;
  padding: 6px 10px;
}

.seg-group {
  display: inline-flex;
  border: 1px solid var(--hairline-strong);
  border-radius: var(--radius-sm);
  overflow: hidden;
  background: var(--sheet);
  height: 38px;
}

.seg-btn {
  border: none;
  background: transparent;
  padding: 0 14px;
  font-weight: 600;
  color: var(--ink-muted);
  cursor: pointer;
  white-space: nowrap;
}

.seg-btn.active {
  background: var(--blue);
  color: #ffffff;
}

.seg-btn:disabled {
  cursor: not-allowed;
}

.config-toggles {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--hairline);
}

.toggle-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--ink-body);
  cursor: pointer;
}

.lock-hint {
  margin-left: auto;
  font-size: 12px;
  color: var(--amber);
}

.stage-card {
  padding: 24px;
}

@media (max-width: 520px) {
  .stage-card {
    padding: 16px;
  }
}

.empty-box {
  text-align: center;
  padding: 36px 16px;
  color: var(--ink-muted);
}

.empty-title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: var(--ink);
}

.empty-sub {
  margin: 8px 0 18px;
  font-size: 13.5px;
}

.empty-actions {
  display: flex;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
}

.setup-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}

.queue-kicker {
  font-size: 12px;
  font-weight: 600;
  color: var(--blue);
  margin-bottom: 4px;
}

.queue-title {
  margin: 0;
  font-size: 20px;
  color: var(--ink);
}

.queue-meta {
  margin: 6px 0 0;
  color: var(--ink-muted);
  font-size: 13.5px;
}

.paper-opts {
  margin-top: 16px;
}

.paper-opt-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(160px, 220px)) 1fr;
  gap: 14px;
  align-items: end;
}

@media (max-width: 720px) {
  .paper-opt-row {
    grid-template-columns: 1fr;
  }
}

.paper-zh-toggle {
  padding-bottom: 8px;
}

.preview-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
}

.preview-pill {
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--sheet);
  border: 1px solid var(--hairline);
  color: var(--ink-muted);
}

.setup-footer {
  margin-top: 22px;
  display: flex;
  justify-content: flex-end;
}

.start-btn {
  padding: 11px 22px;
  font-size: 15px;
}

/* 考场顶部进度条 */
.exam-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.exam-progress-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 10px;
}

.progress-text {
  font-size: 16px;
  font-weight: 700;
  color: var(--ink);
}

.progress-sub {
  font-size: 12.5px;
  color: var(--ink-muted);
}

.progress-track {
  height: 6px;
  background: var(--sheet-deep);
  border-radius: 999px;
  overflow: hidden;
  margin-bottom: 24px;
}

.progress-fill {
  height: 100%;
  background: var(--blue);
  transition: width 0.25s ease;
}

/* 在线拼写考场 */
.typing-stage {
  max-width: 640px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.audio-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.audio-play-btn {
  padding: 10px 18px;
  font-size: 14.5px;
}

.audio-meta {
  font-size: 12.5px;
  color: var(--ink-muted);
}

.hint-card {
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: var(--sheet);
  border-left: 3px solid var(--blue);
}

.hint-zh {
  font-size: 15px;
  font-weight: 600;
  color: var(--ink);
}

.hint-note {
  margin-top: 4px;
  font-size: 12.5px;
  color: var(--amber);
}

.typing-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.typing-input {
  width: 100%;
  padding: 14px 16px;
  font-family: var(--font-serif);
  font-size: 26px;
  letter-spacing: 0.03em;
  color: var(--ink);
  border: 2px solid var(--hairline-strong);
  border-radius: var(--radius-md);
  background: var(--paper);
}

.typing-input:focus {
  border-color: var(--blue);
  outline: none;
}

.typing-input.input-ok {
  border-color: var(--green);
  background: var(--green-soft);
}

.typing-input.input-err {
  border-color: var(--red);
  background: var(--red-soft);
}

.typing-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.feedback-box {
  padding: 16px;
  border-radius: var(--radius-md);
  border: 1px solid var(--hairline);
}

.fb-ok {
  background: var(--green-soft);
  border-color: #bbf7d0;
}

.fb-err {
  background: #fff8f8;
  border-color: #fecaca;
}

.fb-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}

.fb-word-serif {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 700;
  color: var(--ink);
}

.fb-phonetic {
  font-family: var(--font-mono);
  font-size: 13px;
  color: var(--ink-muted);
}

.fb-diff-row {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.fb-diff-label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--red);
}

.fb-legend {
  font-size: 12px;
  color: var(--ink-muted);
}

.fb-zh {
  margin-top: 8px;
  font-size: 13.5px;
  color: var(--ink-body);
}

/* 纸笔播报台 */
.paper-center {
  max-width: 580px;
  margin: 0 auto;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 12px 0;
}

.paper-index-badge {
  font-family: var(--font-serif);
  font-size: 42px;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: 0.04em;
}

.paper-status-line {
  font-size: 16px;
  color: var(--blue);
  font-weight: 600;
}

.paper-hint {
  width: 100%;
  text-align: left;
}

.peek-row {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 32px;
}

.peek-word {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 700;
  color: var(--ink);
}

.paper-controls {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 8px;
}

/* 纸笔核对列表 */
.check-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}

.check-summary {
  font-size: 14px;
  padding: 6px 12px;
  border-radius: var(--radius-sm);
  background: var(--sheet);
  border: 1px solid var(--hairline);
}

.paper-check-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.paper-check-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  cursor: pointer;
  background: var(--paper);
}

.paper-check-row:hover {
  border-color: var(--blue);
}

.paper-check-row.wrong {
  background: var(--red-soft);
  border-color: #fca5a5;
}

.pcr-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.pcr-num {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--sheet);
  color: var(--ink-muted);
  font-size: 12px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.pcr-word-line {
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
}

.pcr-word {
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 700;
  color: var(--ink);
}

.pcr-phonetic {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--ink-muted);
}

.pcr-zh {
  font-size: 13px;
  color: var(--ink-muted);
}

.pcr-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.check-footer {
  margin-top: 18px;
  display: flex;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

/* 战报表 */
.report-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}

.report-table-wrap {
  overflow-x: auto;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
}

.report-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13.5px;
}

.report-table th,
.report-table td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--hairline);
  text-align: left;
  vertical-align: middle;
}

.report-table th {
  background: var(--sheet);
  color: var(--ink-muted);
  font-size: 12px;
  font-weight: 600;
}

.report-table tr:last-child td {
  border-bottom: none;
}

.report-table tr.row-err {
  background: #fffafa;
}

.num-cell {
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
}

.word-audio-link {
  border: none;
  background: transparent;
  padding: 0;
  font-family: var(--font-serif);
  font-size: 16px;
  font-weight: 700;
  color: var(--ink);
  cursor: pointer;
}

.word-audio-link:hover {
  color: var(--blue);
  text-decoration: underline;
}

.ok-input-text {
  font-family: var(--font-mono);
  color: var(--green);
  font-weight: 600;
}

.diff-cell-wrap {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.raw-typed {
  font-size: 12px;
  color: var(--ink-muted);
}

.paper-rec-note {
  color: var(--ink-body);
}

.report-actions {
  margin-top: 18px;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.btn-danger {
  background: var(--red);
  border-color: var(--red);
  color: #ffffff;
}

.btn-danger:hover:not(:disabled) {
  background: #991b1b;
  border-color: #991b1b;
}
</style>
