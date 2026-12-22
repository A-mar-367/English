<template>
  <div class="bimp-root">
    <!-- Top Header -->
    <div class="bimp-flex bimp-between bimp-title">
      <div>
        <h2>速录导入</h2>
        <p>收集散落的生词，保留遇见它们时的语境。</p>
      </div>
      <button type="button" @click="router.push('/dashboard')">
        <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 6v6l4 2" />
        </svg>
        <span>今日待复听 {{ dueCount }} 词</span>
        <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M4 12h16m-6-6 6 6-6 6" />
        </svg>
      </button>
    </div>

    <!-- Two-Column Workbench -->
    <div class="bimp-grid">
      <!-- Left Card: Multi-source Input -->
      <section class="bimp-card">
        <div class="bimp-tabs" role="group" aria-label="导入来源">
          <button type="button" :aria-pressed="draftStore.activeTab === 'photo'" @click="draftStore.setTab('photo')">
            <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M3 7h4l2-3h6l2 3h4v13H3z M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0" />
            </svg>
            拍照传图
          </button>
          <button type="button" :aria-pressed="draftStore.activeTab === 'memo'" @click="draftStore.setTab('memo')">
            <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M5 3h14v13l-5 5H5zM14 21v-5h5M9 8h6m-6 4h4" />
            </svg>
            备忘录
          </button>
          <button type="button" :aria-pressed="draftStore.activeTab === 'manual'" @click="draftStore.setTab('manual')">
            <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
              <path d="m4 16 13-13 4 4-13 13-5 1zM14 6l4 4" />
            </svg>
            手动添加
          </button>
        </div>

        <!-- Tab 1: Memo -->
        <template v-if="draftStore.activeTab === 'memo'">
          <div class="bimp-flex bimp-between bimp-gap">
            <h4>粘贴备忘录</h4>
            <button type="button" class="bimp-link" @click="fillMemoExample">填入示例</button>
          </div>
          <div class="bimp-paper">
            <div class="bimp-sheet">
              <textarea
                ref="memoTextareaRef"
                :value="draft.raw"
                aria-label="备忘录原文"
                rows="5"
                maxlength="15000"
                placeholder="粘贴英文单词、释义和页码…"
                spellcheck="false"
                @input="handleRawInput($event.target.value)"
              />
            </div>
            <svg class="bimp-art" viewBox="0 0 410 155" aria-hidden="true">
              <path d="M0 101q50-27 104-4t105-9 105-15 96-11v93H0" fill="#edf3ff" />
              <path d="M-6 118q49-15 76-8c62 16 82-53 48-45-35 9 7 67 98 43s144-62 206-22" stroke="#92affe" stroke-width="2" fill="none" stroke-dasharray="5 5" />
              <g transform="rotate(-11 199 90)">
                <rect x="146" y="47" width="119" height="104" rx="9" fill="#254eb9" />
                <rect x="143" y="42" width="119" height="104" rx="9" fill="#ffcf62" />
                <rect x="151" y="41" width="111" height="99" rx="6" fill="white" stroke="#bfd2fa" stroke-width="2" />
                <path d="M167 58h69m-69 13h53m-53 13h75m-75 13h36" stroke="#c9dbff" stroke-width="3" stroke-linecap="round" />
                <path d="M167 74h50" stroke="#ffdb73" stroke-width="6" opacity=".7" />
                <path d="M173 110q13-8 21 1t22 0" stroke="#4976ea" stroke-width="2" fill="none" />
              </g>
              <g transform="rotate(15 244 75)">
                <path d="M180 88V67a61 61 0 0 1 122 0v27" fill="none" stroke="#16368e" stroke-width="13" />
                <path d="M180 68a61 61 0 0 1 122 0" fill="none" stroke="#467aff" stroke-width="13" />
                <path d="M185 48a61 61 0 0 1 79-39" fill="none" stroke="#91b6ff" stroke-width="4" stroke-linecap="round" />
                <rect x="165" y="70" width="31" height="53" rx="15" fill="#497bfa" />
                <rect x="182" y="64" width="19" height="64" rx="9" fill="#193fba" />
                <rect x="285" y="70" width="33" height="53" rx="15" fill="#497bfa" />
                <rect x="280" y="64" width="19" height="64" rx="9" fill="#193fba" />
                <path d="M171 94v7m135-17v14" stroke="#b2ceff" stroke-width="4" stroke-linecap="round" />
              </g>
              <path d="M107 27v22a7 6 0 1 1-4-5V28l22-5v20a7 6 0 1 1-4-5V29Z" fill="#517ef1" />
              <path d="M342 24q2 12 13 13-11 2-13 13-2-11-13-13 11-1 13-13M76 67l4 7 8 3-8 3-4 8-3-8-8-3 8-3Z" fill="#ffbc36" />
              <path d="M342 109v9m7-18v28m7-37v44m7-32v21m7-16v10M39 104v9m7-17v26m7-21v14" stroke="#7296ef" stroke-width="4" stroke-linecap="round" />
            </svg>
          </div>
          <p class="bimp-dim">支持空格、逗号、换行和斜杠分词。修改原文会清空当前校对，请重新解析。</p>

          <!-- Synced Direct Wordbook Selector on Memo Side -->
          <div class="bimp-gap">
            <label class="bimp-target">
              保存到词单
              <select v-model="draft.target" aria-label="备忘录保存位置">
                <option value="__new__">＋ 新建词单</option>
                <option v-for="b in wordbooks" :key="b.id" :value="String(b.id)">
                  {{ formatBookLabel(b) }}
                </option>
              </select>
            </label>
          </div>

          <div class="bimp-flex bimp-between bimp-gap">
            <button type="button" class="bimp-link" @click="clearMemo">清空</button>
            <button type="button" class="bimp-soft" :disabled="parsing" @click="handleParseText">
              <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M10 4q1 8 8 9-7 1-8 9-1-8-8-9 7-1 8-9M19 2v6m-3-3h6" />
              </svg>
              {{ parsing ? '正在解析...' : '解析文本' }}
            </button>
          </div>
        </template>

        <!-- Tab 2: Photo Capture / Upload -->
        <template v-else-if="draftStore.activeTab === 'photo'">
          <div
            class="bimp-drop bimp-gap"
            @dragover.prevent
            @drop.prevent="handleDropFile"
          >
            <img
              v-if="draft.image"
              :src="draft.image"
              :alt="draft.mock ? '模拟手写纸条样本' : '已压缩生词照片'"
            />
            <p v-else>拖入一张生词照片，或直接调手机后置相机拍照</p>
            <input
              ref="cameraInputRef"
              hidden
              type="file"
              accept="image/*"
              capture="environment"
              @change="handleFileInputChange"
            />
            <input
              ref="albumInputRef"
              hidden
              type="file"
              accept="image/*"
              @change="handleFileInputChange"
            />
            <div class="bimp-flex bimp-gap">
              <button type="button" class="bimp-main" :disabled="uploading" @click="cameraInputRef?.click()">
                <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M3 7h4l2-3h6l2 3h4v13H3z M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0" />
                </svg>
                {{ uploading ? '识别处理中...' : '拍照识词' }}
              </button>
              <button type="button" :disabled="uploading" @click="albumInputRef?.click()">
                <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 15v5h16v-5M12 16V3m-5 5 5-5 5 5" />
                </svg>
                相册选图
              </button>
            </div>
          </div>

          <button
            type="button"
            class="bimp-soft bimp-full bimp-gap"
            :disabled="uploading"
            @click="handleLoadDemoPhoto"
          >
            载入模拟手写纸条样本（后端真实解析纠偏）
          </button>

          <p class="bimp-note bimp-gap">
            {{ draft.meta || '拍照前将由前端 Canvas 自动压缩后传至后端 OCR 接口；未配置云端 OCR_API_KEY 时自动降级为对照转录。' }}
          </p>

          <h4 class="bimp-gap">对照转录</h4>
          <textarea
            class="bimp-full bimp-gap"
            :value="draft.raw"
            aria-label="图片转录文本"
            rows="4"
            maxlength="15000"
            placeholder="对照上方照片输入或微调识别出的英文单词…"
            spellcheck="false"
            @input="handleRawInput($event.target.value)"
          />
          <button type="button" class="bimp-soft bimp-full bimp-gap" :disabled="parsing" @click="handleParseText">
            {{ parsing ? '正在解析...' : '解析转录文本' }}
          </button>
        </template>

        <!-- Tab 3: Manual Entry -->
        <template v-else>
          <h4 class="bimp-gap">逐词录入</h4>
          <p class="bimp-dim" style="margin-top: 6px;">输入单词实时查库补全音标释义，备注选填，确认保存到词单后才入库。</p>
          <button type="button" class="bimp-main bimp-full bimp-gap" @click="openWordModal(-1)">
            <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 5v14M5 12h14" />
            </svg>
            添加候选词
          </button>
          <svg class="bimp-art" viewBox="0 0 410 155" aria-hidden="true">
            <path d="M0 101q50-27 104-4t105-9 105-15 96-11v93H0" fill="#edf3ff" />
            <g transform="rotate(-11 199 90)">
              <rect x="146" y="47" width="119" height="104" rx="9" fill="#254eb9" />
              <rect x="143" y="42" width="119" height="104" rx="9" fill="#ffcf62" />
              <rect x="151" y="41" width="111" height="99" rx="6" fill="white" stroke="#bfd2fa" stroke-width="2" />
              <path d="M167 58h69m-69 13h53m-53 13h75m-75 13h36" stroke="#c9dbff" stroke-width="3" stroke-linecap="round" />
            </g>
            <g transform="rotate(15 244 75)">
              <path d="M180 88V67a61 61 0 0 1 122 0v27" fill="none" stroke="#16368e" stroke-width="13" />
              <path d="M180 68a61 61 0 0 1 122 0" fill="none" stroke="#467aff" stroke-width="13" />
              <rect x="165" y="70" width="31" height="53" rx="15" fill="#497bfa" />
              <rect x="285" y="70" width="33" height="53" rx="15" fill="#497bfa" />
            </g>
          </svg>
        </template>
      </section>

      <!-- Right Card: Persistent Proofing Desk -->
      <section ref="proofSectionRef" class="bimp-card bimp-proof" aria-label="校对词条">
        <div class="bimp-top">
          <div class="bimp-flex bimp-between">
            <h3>
              校对词条
              <span class="bimp-tag">{{ draft.rows.length }}</span>
            </h3>
            <span v-if="pendingSelectedCount > 0" class="bimp-tag bimp-warn">
              {{ pendingSelectedCount }} 词待确认
            </span>
            <button type="button" class="bimp-link" @click="openWordModal(-1)">
              <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M12 5v14M5 12h14" />
              </svg>
              补词
            </button>
          </div>
          <p aria-live="polite">
            保存到 · {{ selectedTargetBook ? formatBookLabel(selectedTargetBook) : '＋ 新建词单（保存时命名）' }}
          </p>
        </div>

        <div v-if="draft.rows.length > 0" class="bimp-list">
          <div
            v-for="(item, idx) in draft.rows"
            :key="item.word + '_' + idx"
            class="bimp-row"
            :class="{ 'bimp-suspect': isPending(item) }"
          >
            <input
              type="checkbox"
              :checked="item.selected"
              :aria-label="'选取 ' + item.word"
              @change="toggleRowSelected(idx, $event.target.checked)"
            />
            <div>
              <div class="bimp-flex">
                <strong class="bimp-word">{{ item.word }}</strong>
                <button
                  type="button"
                  class="bimp-tool bimp-soft bimp-sound"
                  :aria-label="'朗读 ' + item.word"
                  title="试听读音"
                  @click="playWord(item.word)"
                >
                  <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M5 9H2v6h3l6 5V4zM15 8q4 4 0 8M18 5q7 7 0 14" />
                  </svg>
                </button>
                <small v-if="item.phonetic">{{ item.phonetic }}</small>
              </div>
              <div class="bimp-mean">{{ item.meaning_zh || '暂无释义' }}</div>
              <small v-if="item.user_note">备注：{{ item.user_note }}</small>

              <div v-if="isPending(item)" class="bimp-flex bimp-suggest">
                <span>未收录</span>
                <button
                  v-for="sug in item.suggestions"
                  :key="sug"
                  type="button"
                  @click="applySuggestion(idx, sug)"
                >
                  {{ sug }}
                </button>
                <button type="button" @click="keepOriginalWord(idx)">保留原词</button>
              </div>
            </div>
            <div class="bimp-actions">
              <button
                type="button"
                class="bimp-tool"
                :aria-label="'修改词条 ' + item.word"
                title="修改词条"
                @click="openWordModal(idx)"
              >
                <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="m4 16 13-13 4 4-13 13-5 1zM14 6l4 4" />
                </svg>
              </button>
              <button
                type="button"
                class="bimp-tool bimp-del"
                :aria-label="'移除候选词 ' + item.word"
                title="移除候选词"
                @click="removeRow(idx)"
              >
                <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M6 6l12 12M6 18 18 6" />
                </svg>
              </button>
            </div>
          </div>
        </div>
        <div v-else class="bimp-empty">
          {{ draftStore.activeTab === 'manual' ? '点击左侧「添加候选词」开始录入。' : '解析后，在这里核对单词、音标和个人备注。' }}
        </div>

        <!-- Bottom Save Bar -->
        <div class="bimp-save">
          <div class="bimp-flex bimp-between">
            <label class="bimp-flex">
              <input
                type="checkbox"
                :disabled="draft.rows.length === 0"
                :checked="draft.rows.length > 0 && selectedCount === draft.rows.length"
                :indeterminate.prop="selectedCount > 0 && selectedCount < draft.rows.length"
                @change="toggleAllSelected($event.target.checked)"
              />
              全选 · 已选 {{ selectedCount }} 词
            </label>
            <small>同词单自动去重，不覆盖旧进度</small>
          </div>

          <div class="bimp-flex bimp-gap bimp-commit">
            <label class="bimp-target">
              保存到词单
              <select v-model="draft.target" aria-label="校对区保存位置">
                <option value="__new__">＋ 新建词单</option>
                <option v-for="b in wordbooks" :key="b.id" :value="String(b.id)">
                  {{ formatBookLabel(b) }}
                </option>
              </select>
            </label>
            <button
              type="button"
              class="bimp-main"
              :disabled="selectedCount === 0 || saving"
              @click="handleSaveClick"
            >
              <svg class="bimp-ico" viewBox="0 0 24 24" aria-hidden="true">
                <path d="m4 12 5 5L20 6" />
              </svg>
              {{ saving ? '正在保存...' : '保存到词单' }}
            </button>
          </div>

          <p v-if="selectedTargetBook?.is_public" class="bimp-note bimp-warn bimp-gap">
            《{{ selectedTargetBook.title }}》为公开词单：新词的拼写、音标和释义会同步公开，保存前需确认。
          </p>
        </div>
      </section>
    </div>

    <!-- Modal 1: Add / Edit Word -->
    <div v-if="wordModal.open" class="bimp-modal-mask" role="dialog" aria-modal="true" @click.self="wordModal.open = false">
      <div class="bimp-modal-card">
        <div class="bimp-flex bimp-between">
          <h3>{{ wordModal.index >= 0 ? '修改词条' : '添加候选词' }}</h3>
          <button type="button" class="bimp-tool" aria-label="关闭" @click="wordModal.open = false">
            <svg class="bimp-ico" viewBox="0 0 24 24"><path d="M6 6l12 12M6 18 18 6" /></svg>
          </button>
        </div>
        <form class="bimp-modal-form" @submit.prevent="submitWordModal">
          <label>
            英文单词
            <input
              v-model.trim="wordModal.word"
              required
              maxlength="64"
              placeholder="例如：guarantee"
              @blur="lookupForModal"
            />
          </label>
          <label>
            音标（查词自动补全，可手动改）
            <input v-model.trim="wordModal.phonetic" maxlength="128" placeholder="/ˌɡærənˈtiː/" />
          </label>
          <label>
            中文释义
            <input v-model.trim="wordModal.meaning_zh" maxlength="500" placeholder="v./n. 保证；担保" />
          </label>
          <label>
            个人语境备注
            <input v-model.trim="wordModal.user_note" maxlength="255" placeholder="例如：阅读 A 篇 p23" />
          </label>
          <p v-if="wordModal.error" class="bimp-error" role="alert">{{ wordModal.error }}</p>
          <div class="bimp-flex bimp-between">
            <button type="button" @click="wordModal.open = false">取消</button>
            <button type="submit" class="bimp-main">确认候选词</button>
          </div>
        </form>
      </div>
    </div>

    <!-- Modal 2: Create New Wordbook Name -->
    <div v-if="newBookModal.open" class="bimp-modal-mask" role="dialog" aria-modal="true" @click.self="newBookModal.open = false">
      <div class="bimp-modal-card">
        <div class="bimp-flex bimp-between">
          <h3>新建词单并保存</h3>
          <button type="button" class="bimp-tool" aria-label="关闭" @click="newBookModal.open = false">
            <svg class="bimp-ico" viewBox="0 0 24 24"><path d="M6 6l12 12M6 18 18 6" /></svg>
          </button>
        </div>
        <form class="bimp-modal-form" @submit.prevent="submitNewBookCommit">
          <label>
            词单名称（新建默认私有，1–40 字）
            <input v-model.trim="newBookModal.title" required maxlength="40" placeholder="例如：12.22 阅读摘录" />
          </label>
          <p v-if="newBookModal.error" class="bimp-error" role="alert">{{ newBookModal.error }}</p>
          <div class="bimp-flex bimp-between">
            <button type="button" @click="newBookModal.open = false">取消</button>
            <button type="submit" class="bimp-main" :disabled="saving">{{ saving ? '保存中...' : '新建并保存' }}</button>
          </div>
        </form>
      </div>
    </div>

    <!-- Modal 3: Confirm Save into Public Wordbook -->
    <div v-if="publicConfirmModal.open" class="bimp-modal-mask" role="dialog" aria-modal="true" @click.self="publicConfirmModal.open = false">
      <div class="bimp-modal-card">
        <h3 style="margin-bottom: 8px;">确认保存到公开词单</h3>
        <p class="bimp-note">
          《{{ selectedTargetBook?.title }}》当前处于公开状态。保存到该词单的新词，其拼写、音标和释义会同步在公共广场可见（你的个人备注仍仅自己可见）。确认继续吗？
        </p>
        <div class="bimp-flex bimp-between bimp-gap">
          <button type="button" @click="publicConfirmModal.open = false">取消</button>
          <button type="button" class="bimp-main" :disabled="saving" @click="confirmPublicSave">
            {{ saving ? '保存中...' : '确认保存到公开词单' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  commitImportApi,
  getImportWordbooksApi,
  loadDemoSampleApi,
  lookupWordApi,
  parseMemoApi,
  uploadOcrApi
} from '@/api/imports'
import { useAuthStore } from '@/stores/auth'
import { MEMO_SAMPLE, useImportDraftStore } from '@/stores/importDraft'
import { useToastStore } from '@/stores/toast'
import { buildSimulatedHandwrittenPhoto, compressImageFile } from '@/utils/imageCompress'
import { speakWord } from '@/utils/speech'
import '@/styles/import-workbench.css'

const router = useRouter()
const auth = useAuthStore()
const draftStore = useImportDraftStore()
const toast = useToastStore()

const wordbooks = ref([])
const parsing = ref(false)
const uploading = ref(false)
const saving = ref(false)

const memoTextareaRef = ref(null)
const cameraInputRef = ref(null)
const albumInputRef = ref(null)
const proofSectionRef = ref(null)
let photoTaskSeq = 0

const draft = computed(() => draftStore.currentDraft)
const dueCount = computed(() => auth.user?.stats?.due_count ?? 0)

function isPending(item) {
  return !item.matched && !item.confirmed
}

const selectedCount = computed(() => draft.value.rows.filter((r) => r.selected).length)
const pendingSelectedCount = computed(() =>
  draft.value.rows.filter((r) => r.selected && isPending(r)).length
)

const selectedTargetBook = computed(() => {
  if (draft.value.target === '__new__') return null
  return wordbooks.value.find((b) => String(b.id) === String(draft.value.target)) || null
})

function formatBookLabel(book) {
  return `${book.title}${book.is_public ? ' · 公开' : ''}（${book.word_count} 词）`
}

function hydrateCandidates(rawList) {
  return rawList.map((c) => ({
    word: c.word,
    user_note: c.user_note || '',
    phonetic: c.phonetic || '',
    meaning_zh: c.meaning_zh || '',
    matched: Boolean(c.matched),
    confirmed: Boolean(c.matched),
    selected: true,
    suggestions: Array.isArray(c.suggestions) ? c.suggestions : []
  }))
}

async function fetchWordbooks() {
  try {
    wordbooks.value = await getImportWordbooksApi()
    for (const tabKey of ['photo', 'memo', 'manual']) {
      const target = draftStore.drafts[tabKey].target
      if (target !== '__new__' && !wordbooks.value.some((b) => String(b.id) === String(target))) {
        draftStore.drafts[tabKey].target = '__new__'
      }
    }
  } catch (err) {
    toast.show(err.message || '加载词单列表失败', true)
  }
}

function handleRawInput(val) {
  if (draftStore.activeTab === 'photo') photoTaskSeq++
  draft.value.raw = val
  if (draft.value.rows.length > 0) {
    draft.value.rows = []
    draft.value.dirty = false
  }
}

async function fillMemoExample() {
  const d = draftStore.drafts.memo
  if (d.dirty && !window.confirm('填入示例将替换当前备忘录原文与校对内容，继续吗？')) return
  d.raw = MEMO_SAMPLE
  d.dirty = false
  await handleParseText()
}

function clearMemo() {
  draft.value.raw = ''
  draft.value.rows = []
  draft.value.dirty = false
  memoTextareaRef.value?.focus()
}

async function handleParseText() {
  const d = draft.value
  if (!d.raw.trim()) {
    toast.show('请先粘贴或输入包含英文单词的文本', true)
    return
  }
  if (d.dirty && !window.confirm('重新解析会覆盖当前校对与补词修改，继续吗？')) return

  parsing.value = true
  try {
    const srcType = draftStore.activeTab === 'memo' ? 'memo' : 'transcript'
    const res = await parseMemoApi(d.raw, srcType)
    d.rows = hydrateCandidates(res.candidates)
    d.dirty = false
    d.engineName = res.engine_name
    d.ms = res.latency_ms
    if (d.rows.length > 0) {
      toast.show(`已提取 ${d.rows.length} 个不重复生词（命中词典 ${res.matched_count} 词）`)
      if (window.innerWidth <= 768) {
        proofSectionRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
    } else {
      toast.show('没有提取到有效英文单词', true)
    }
  } catch (err) {
    toast.show(err.message || '解析文本失败', true)
  } finally {
    parsing.value = false
  }
}

async function processPhotoFile(file) {
  if (!file) return
  if (!file.type.startsWith('image/')) {
    toast.show('请选择 JPG/PNG/WebP 等图片文件', true)
    return
  }
  const d = draftStore.drafts.photo
  if ((d.raw || d.rows.length > 0) && !window.confirm('更换图片会清空当前转录和校对内容，继续吗？')) {
    return
  }

  const seq = ++photoTaskSeq
  uploading.value = true
  try {
    const info = await compressImageFile(file)
    if (seq !== photoTaskSeq) return
    d.image = info.dataUrl
    d.mock = false
    d.raw = ''
    d.rows = []
    d.dirty = false

    const res = await uploadOcrApi(info.blob, file.name || 'photo.jpg')
    if (seq !== photoTaskSeq) return
    d.engineName = res.engine_name
    d.ms = res.latency_ms
    d.raw = res.raw_text || ''
    d.rows = hydrateCandidates(res.candidates || [])
    d.meta = `前端压缩 ${info.origKB} KB → ${info.compressedKB} KB（${info.width}×${info.height}）。${res.message}`
    toast.show(res.candidates?.length ? `识别提取 ${res.candidates.length} 词，请校对` : '图片已压缩预览，请对照转录')
  } catch (err) {
    if (seq === photoTaskSeq) {
      toast.show(err.message || '图片处理失败', true)
    }
  } finally {
    if (seq === photoTaskSeq) uploading.value = false
  }
}

function handleFileInputChange(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (file) processPhotoFile(file)
}

function handleDropFile(e) {
  const file = e.dataTransfer?.files?.[0]
  if (file) processPhotoFile(file)
}

async function handleLoadDemoPhoto() {
  const d = draftStore.drafts.photo
  if (d.dirty && !window.confirm('载入模拟纸条样本将覆盖当前拍照草稿，继续吗？')) return
  const seq = ++photoTaskSeq
  uploading.value = true
  try {
    const res = await loadDemoSampleApi()
    if (seq !== photoTaskSeq) return
    d.image = buildSimulatedHandwrittenPhoto()
    d.mock = true
    d.raw = res.raw_text
    d.rows = hydrateCandidates(res.candidates)
    d.dirty = false
    d.engineName = res.engine_name
    d.ms = res.latency_ms
    d.meta = res.message
    toast.show('模拟手写纸条已就绪，请点击标黄词的编辑距离芯片修正')
  } catch (err) {
    toast.show(err.message || '载入模拟样本失败', true)
  } finally {
    if (seq === photoTaskSeq) uploading.value = false
  }
}

function playWord(word) {
  speakWord(word, { onError: (msg) => toast.show(msg, true) })
}

function toggleRowSelected(idx, checked) {
  draft.value.rows[idx].selected = checked
  draft.value.dirty = true
}

function toggleAllSelected(checked) {
  draft.value.rows.forEach((r) => {
    r.selected = checked
  })
  draft.value.dirty = true
}

async function applySuggestion(idx, fixedWord) {
  const cur = draft.value.rows[idx]
  if (draft.value.rows.some((r, i) => i !== idx && r.word === fixedWord)) {
    toast.show('候选列表中已有这个词，请合并备注后移除重复项', true)
    return
  }
  try {
    const info = await lookupWordApi(fixedWord)
    draft.value.rows[idx] = {
      word: info.word,
      user_note: cur.user_note,
      phonetic: info.phonetic,
      meaning_zh: info.meaning_zh,
      matched: info.matched,
      confirmed: true,
      selected: cur.selected,
      suggestions: info.suggestions
    }
    draft.value.dirty = true
  } catch (err) {
    toast.show(err.message || '查词修正失败', true)
  }
}

function keepOriginalWord(idx) {
  draft.value.rows[idx].confirmed = true
  draft.value.dirty = true
}

function removeRow(idx) {
  draft.value.rows.splice(idx, 1)
  draft.value.dirty = true
}

// ===== Word Add/Edit Modal =====
const wordModal = reactive({
  open: false,
  index: -1,
  word: '',
  phonetic: '',
  meaning_zh: '',
  user_note: '',
  error: ''
})

function openWordModal(index) {
  const old = index >= 0 ? draft.value.rows[index] : null
  wordModal.open = true
  wordModal.index = index
  wordModal.word = old ? old.word : ''
  wordModal.phonetic = old ? old.phonetic : ''
  wordModal.meaning_zh = old ? old.meaning_zh : ''
  wordModal.user_note = old ? old.user_note : ''
  wordModal.error = ''
}

async function lookupForModal() {
  const w = wordModal.word.trim().toLowerCase()
  if (!w || !/^[a-z]+(?:['-][a-z]+)*$/.test(w)) return
  try {
    const info = await lookupWordApi(w)
    if (info.matched) {
      if (!wordModal.phonetic) wordModal.phonetic = info.phonetic
      if (!wordModal.meaning_zh) wordModal.meaning_zh = info.meaning_zh
    }
  } catch {}
}

async function submitWordModal() {
  const w = wordModal.word.trim().toLowerCase()
  if (!/^[a-z]+(?:['-][a-z]+)*$/.test(w) || w.length > 64) {
    wordModal.error = '请输入单个合法英文单词（最长 64 位）'
    return
  }
  if (draft.value.rows.some((r, i) => i !== wordModal.index && r.word === w)) {
    wordModal.error = '候选列表中已存在同名单词'
    return
  }
  let matched = false
  let phonetic = wordModal.phonetic.trim()
  let meaningZh = wordModal.meaning_zh.trim()
  try {
    const info = await lookupWordApi(w)
    matched = info.matched
    if (!phonetic && info.phonetic) phonetic = info.phonetic
    if (!meaningZh && info.meaning_zh) meaningZh = info.meaning_zh
  } catch {}

  const nextRow = {
    word: w,
    user_note: wordModal.user_note.trim(),
    phonetic,
    meaning_zh: meaningZh,
    matched,
    confirmed: true,
    selected: wordModal.index >= 0 ? draft.value.rows[wordModal.index].selected : true,
    suggestions: []
  }

  if (wordModal.index >= 0) {
    draft.value.rows[wordModal.index] = nextRow
  } else {
    draft.value.rows.unshift(nextRow)
  }
  draft.value.dirty = true
  wordModal.open = false
}

// ===== Save & Commit Flow =====
const newBookModal = reactive({ open: false, title: '', error: '' })
const publicConfirmModal = reactive({ open: false })

function getValidatedPicked() {
  const picked = draft.value.rows.filter((r) => r.selected)
  if (picked.length === 0) {
    toast.show('请至少勾选 1 个单词再保存', true)
    return null
  }
  if (picked.some(isPending)) {
    toast.show('请先修正标黄词、点击「保留原词」或取消勾选', true)
    return null
  }
  return picked
}

async function executeCommit({ targetWordbookId, newWordbookTitle = '', confirmedPublic = false }) {
  const picked = getValidatedPicked()
  if (!picked) return false

  const sourceType = draftStore.activeTab
  const importType = sourceType === 'photo'
    ? (draft.value.mock ? 'ocr' : 'transcript')
    : sourceType

  saving.value = true
  try {
    const res = await commitImportApi({
      source_type: sourceType,
      import_type: importType,
      engine_name: draft.value.engineName || `${sourceType}-import`,
      latency_ms: draft.value.ms || 0,
      target_wordbook_id: targetWordbookId,
      new_wordbook_title: newWordbookTitle,
      confirmed_public: confirmedPublic,
      candidates: picked.map((r) => ({
        word: r.word,
        phonetic: r.phonetic,
        meaning_zh: r.meaning_zh,
        user_note: r.user_note,
        confirmed: Boolean(r.confirmed || r.matched)
      }))
    })

    draftStore.resetTab(sourceType)
    await Promise.all([auth.refreshMe(), fetchWordbooks()])
    toast.show(
      `已向《${res.wordbook_title}》保存 ${res.added_count} 词` +
      (res.skipped_count > 0 ? `，跳过 ${res.skipped_count} 个重复词` : '')
    )
    await router.push({ name: 'wordbooks', query: { bookId: String(res.wordbook_id) } })
    return true
  } catch (err) {
    if (newBookModal.open) {
      newBookModal.error = err.message || '新建保存失败'
    } else {
      toast.show(err.message || '保存失败', true)
    }
    return false
  } finally {
    saving.value = false
  }
}

async function handleSaveClick() {
  if (!getValidatedPicked()) return
  if (draft.value.target === '__new__') {
    newBookModal.title = ''
    newBookModal.error = ''
    newBookModal.open = true
    return
  }
  if (selectedTargetBook.value?.is_public) {
    publicConfirmModal.open = true
    return
  }
  await executeCommit({ targetWordbookId: Number(draft.value.target), confirmedPublic: false })
}

async function submitNewBookCommit() {
  const title = newBookModal.title.trim()
  if (!title || title.length > 40) {
    newBookModal.error = '词单名称需要 1–40 个字符'
    return
  }
  newBookModal.error = ''
  const ok = await executeCommit({ targetWordbookId: null, newWordbookTitle: title })
  if (ok) newBookModal.open = false
}

async function confirmPublicSave() {
  const ok = await executeCommit({
    targetWordbookId: Number(draft.value.target),
    confirmedPublic: true
  })
  if (ok) publicConfirmModal.open = false
}

onMounted(async () => {
  await fetchWordbooks()
  // 首次打开且备忘录草稿为空时预载示例文本并解析，开箱即验手感
  if (
    draftStore.activeTab === 'memo' &&
    !draftStore.drafts.memo.raw &&
    draftStore.drafts.memo.rows.length === 0
  ) {
    draftStore.drafts.memo.raw = MEMO_SAMPLE
    await handleParseText()
  }
})
</script>
