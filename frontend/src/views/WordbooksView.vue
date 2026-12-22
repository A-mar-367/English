<template>
  <div>
    <div class="page-head">
      <div>
        <h2>词单与公共广场</h2>
        <p class="page-desc">整理个人生词本、按掌握度检索复习，或从公共广场克隆独立副本（严格隔离原作者个人备注）。</p>
      </div>
      <div style="display: flex; gap: 8px; flex-wrap: wrap;">
        <button type="button" class="btn btn-primary btn-sm" @click="openBookModal(null)">+ 新建词单</button>
        <RouterLink class="btn btn-soft btn-sm" to="/import">去速录导入</RouterLink>
      </div>
    </div>

    <div class="wb-tabs" role="tablist">
      <button type="button" :class="{ active: activeTab === 'mine' }" @click="switchTab('mine')">
        我的词单 ({{ myBooks.length }})
      </button>
      <button type="button" :class="{ active: activeTab === 'public' }" @click="switchTab('public')">
        公共词单广场 ({{ publicData.total }})
      </button>
    </div>

    <!-- ===== TAB 1: My Wordbooks ===== -->
    <div v-if="activeTab === 'mine'" class="wb-grid">
      <!-- Left Rail: Book Directory -->
      <aside class="wb-rail">
        <div class="wb-rail-filters">
          <input
            v-model.trim="bookSearch"
            class="input"
            type="search"
            placeholder="搜索个人词单..."
            @input="loadMyBooks"
          />
          <select v-model="bookSourceFilter" class="input" aria-label="按来源筛选词单" @change="loadMyBooks">
            <option value="">全部来源</option>
            <option value="photo">拍照识词</option>
            <option value="memo">备忘录导入</option>
            <option value="manual">手动录入</option>
            <option value="cloned">广场克隆</option>
          </select>
        </div>

        <div v-if="myBooks.length > 0" class="wb-card-list">
          <button
            v-for="b in myBooks"
            :key="b.id"
            type="button"
            class="wb-item-btn"
            :class="{ active: b.id === selectedBookId }"
            @click="selectBook(b.id)"
          >
            <div class="wb-item-title">{{ b.title }}</div>
            <div class="wb-item-meta">
              <span>{{ sourceLabel(b.source_type) }}</span>
              <span>{{ b.word_count }} 词</span>
              <span>{{ b.is_public ? '公开' : '私有' }}</span>
            </div>
          </button>
        </div>
        <div v-else class="wb-empty">暂无匹配的个人词单</div>
      </aside>

      <!-- Right Detail Panel -->
      <section class="wb-main">
        <template v-if="selectedBook">
          <div class="panel wb-book-head">
            <div>
              <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                <h3 style="margin: 0; font-size: 18px; color: var(--ink);">{{ selectedBook.title }}</h3>
                <span class="status-pill" :class="selectedBook.is_public ? 'pill-ok' : 'pill-warn'">
                  {{ selectedBook.is_public ? '广场公开中' : '仅自己私有' }}
                </span>
              </div>
              <p style="margin: 4px 0 0; font-size: 13px; color: var(--ink-muted);">
                {{ selectedBook.description || '无描述' }} · 来源：{{ sourceLabel(selectedBook.source_type) }} · 共 {{ selectedBook.word_count }} 词
              </p>
            </div>

            <div class="wb-book-actions">
              <button
                type="button"
                class="btn btn-primary btn-sm"
                :disabled="selectedBook.word_count === 0"
                @click="router.push({ name: 'dictation', query: { bookId: String(selectedBook.id) } })"
              >
                开始听写本词单
              </button>
              <button type="button" class="btn btn-sm" @click="openWordModal(null)">+ 添加单词</button>
              <button type="button" class="btn btn-sm" @click="toggleBookPublic">
                {{ selectedBook.is_public ? '设为私有' : '发布到广场' }}
              </button>
              <button type="button" class="btn btn-sm" @click="openBookModal(selectedBook)">编辑</button>
              <button type="button" class="btn btn-sm btn-danger" @click="handleDeleteBook">删除词单</button>
            </div>
          </div>

          <div class="wb-word-toolbar">
            <input
              v-model.trim="wordSearch"
              class="input"
              style="flex: 1; min-width: 170px;"
              type="search"
              placeholder="搜索单词拼写、中文释义或个人备注..."
              @input="resetAndLoadWords"
            />
            <select v-model="wordStatusFilter" class="input" style="width: auto;" aria-label="按复习状态筛选" @change="resetAndLoadWords">
              <option value="all">全部状态</option>
              <option value="due">今日待复听</option>
              <option value="wrong">高频错词</option>
              <option value="mastered">已掌握 (Lv.3+)</option>
            </select>
            <select v-model="wordLevelFilter" class="input" style="width: auto;" aria-label="按掌握度等级筛选" @change="resetAndLoadWords">
              <option value="">全部等级</option>
              <option v-for="lv in [0, 1, 2, 3, 4, 5]" :key="lv" :value="String(lv)">Lv.{{ lv }}</option>
            </select>
          </div>

          <div v-if="wordsPage.items.length > 0" class="panel" style="padding: 0; overflow-x: auto;">
            <table class="wb-table">
              <thead>
                <tr>
                  <th>单词与发音</th>
                  <th>释义与个人备注</th>
                  <th class="hide-sm">复习状态</th>
                  <th style="width: 118px;">操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="w in wordsPage.items" :key="w.id">
                  <td>
                    <div style="display: flex; align-items: center; gap: 7px;">
                      <span class="wb-headword">{{ w.word }}</span>
                      <button type="button" class="wb-sound-btn" :aria-label="'朗读 ' + w.word" title="试听读音" @click="playWord(w.word)">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                          <path d="M5 9H2v6h3l6 5V4zM15 8q4 4 0 8" />
                        </svg>
                      </button>
                    </div>
                    <div class="wb-phonetic">{{ w.phonetic }}</div>
                  </td>
                  <td>
                    <div>{{ w.meaning_zh }}</div>
                    <div class="wb-note-text">备注：{{ w.user_note || '无' }}</div>
                  </td>
                  <td class="hide-sm">
                    <div style="display: flex; gap: 5px; flex-wrap: wrap;">
                      <span class="status-pill pill-ok">Lv.{{ w.mastery_level }}</span>
                      <span v-if="w.wrong_count > 0" class="status-pill pill-err">错 {{ w.wrong_count }} 次</span>
                    </div>
                    <div class="wb-note-text">下次：{{ w.next_review_at }}</div>
                  </td>
                  <td>
                    <div style="display: flex; gap: 6px;">
                      <button type="button" class="btn btn-sm" @click="openWordModal(w)">改</button>
                      <button type="button" class="btn btn-sm btn-danger" @click="handleDeleteWord(w)">删</button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="wb-empty">
            {{ selectedBook.word_count === 0 ? '该词单暂无词条，点上方「+ 添加单词」或前往速录导入添加。' : '当前搜索或筛选条件下没有匹配词条。' }}
          </div>

          <div v-if="wordsPage.total > 0" class="wb-pager">
            <span>共 {{ wordsPage.total }} 条，第 {{ wordsPage.page }} / {{ wordsPage.total_pages }} 页</span>
            <div style="display: flex; gap: 6px;">
              <button type="button" class="btn btn-sm" :disabled="wordsPage.page <= 1" @click="goWordsPage(wordsPage.page - 1)">上一页</button>
              <button type="button" class="btn btn-sm" :disabled="wordsPage.page >= wordsPage.total_pages" @click="goWordsPage(wordsPage.page + 1)">下一页</button>
            </div>
          </div>
        </template>
        <div v-else class="wb-empty">
          请先在左侧选择一个词单，或新建 / 克隆一份词单。
        </div>
      </section>
    </div>

    <!-- ===== TAB 2: Public Wordbook Plaza ===== -->
    <div v-else>
      <div class="wb-word-toolbar">
        <input
          v-model.trim="publicSearch"
          class="input"
          style="max-width: 340px;"
          type="search"
          placeholder="搜索公共词单标题或说明..."
          @input="loadPublicBooks(1)"
        />
      </div>

      <div v-if="publicData.items.length > 0" class="wb-plaza-grid">
        <article v-for="b in publicData.items" :key="b.id" class="panel wb-plaza-card">
          <div style="display: flex; justify-content: space-between; align-items: start; gap: 8px;">
            <strong style="font-size: 16px; color: var(--ink);">{{ b.title }}</strong>
            <span class="status-pill pill-ok">{{ b.word_count }} 词</span>
          </div>
          <p style="margin: 0; font-size: 13px; color: var(--ink-muted);">{{ b.description || '社区公开分享词单' }}</p>
          <div style="font-size: 12px; color: var(--ink-muted);">作者：{{ b.author_name }} · 仅展示拼写、音标与释义</div>

          <div style="display: flex; gap: 8px; flex-wrap: wrap; margin-top: auto; padding-top: 6px;">
            <button type="button" class="btn btn-primary btn-sm" @click="handleCloneBook(b)">克隆到我的词库</button>
            <button type="button" class="btn btn-soft btn-sm" @click="togglePreviewPublic(b.id)">
              {{ previewBookId === b.id ? '收起预览' : '预览词条' }}
            </button>
            <button
              v-if="auth.isAdmin || b.user_id === auth.user?.id"
              type="button"
              class="btn btn-sm btn-danger"
              @click="handleUnpublishPublic(b)"
            >
              {{ auth.isAdmin && b.user_id !== auth.user?.id ? '管理员下架' : '取消公开' }}
            </button>
          </div>

          <div v-if="previewBookId === b.id" class="wb-preview-box">
            <div v-if="previewWords.items.length > 0">
              <div v-for="pw in previewWords.items" :key="pw.id" class="wb-preview-row">
                <div>
                  <strong class="wb-headword" style="font-size: 15px;">{{ pw.word }}</strong>
                  <span class="wb-phonetic" style="margin-left: 6px;">{{ pw.phonetic }}</span>
                  <div style="font-size: 12.5px; color: var(--ink-body);">{{ pw.meaning_zh }}</div>
                </div>
                <button type="button" class="wb-sound-btn" aria-label="试听" @click="playWord(pw.word)">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M5 9H2v6h3l6 5V4zM15 8q4 4 0 8" />
                  </svg>
                </button>
              </div>
              <div v-if="previewWords.total_pages > 1" class="wb-pager" style="margin-top: 8px;">
                <span>第 {{ previewWords.page }}/{{ previewWords.total_pages }} 页</span>
                <div style="display: flex; gap: 4px;">
                  <button type="button" class="btn btn-sm" :disabled="previewWords.page <= 1" @click="loadPreviewPage(b.id, previewWords.page - 1)">上页</button>
                  <button type="button" class="btn btn-sm" :disabled="previewWords.page >= previewWords.total_pages" @click="loadPreviewPage(b.id, previewWords.page + 1)">下页</button>
                </div>
              </div>
            </div>
            <div v-else style="font-size: 12.5px; color: var(--ink-muted);">该词单暂无词条</div>
          </div>
        </article>
      </div>
      <div v-else class="wb-empty">暂无匹配的公开词单</div>

      <div v-if="publicData.total > 0" class="wb-pager">
        <span>共 {{ publicData.total }} 本公开词单，第 {{ publicData.page }} / {{ publicData.total_pages }} 页</span>
        <div style="display: flex; gap: 6px;">
          <button type="button" class="btn btn-sm" :disabled="publicData.page <= 1" @click="loadPublicBooks(publicData.page - 1)">上一页</button>
          <button type="button" class="btn btn-sm" :disabled="publicData.page >= publicData.total_pages" @click="loadPublicBooks(publicData.page + 1)">下一页</button>
        </div>
      </div>
    </div>

    <!-- Modal: Create / Edit Wordbook -->
    <div v-if="bookModal.open" class="wb-modal-mask" role="dialog" aria-modal="true" @click.self="bookModal.open = false">
      <div class="wb-modal-card">
        <h3 style="margin: 0 0 12px; color: var(--ink);">{{ bookModal.id ? '编辑词单' : '新建个人词单' }}</h3>
        <form class="wb-modal-form" @submit.prevent="submitBookModal">
          <label>
            词单名称（1–40 字）
            <input v-model.trim="bookModal.title" class="input" required maxlength="40" placeholder="例如：专升本真题高频词" />
          </label>
          <label>
            说明（选填）
            <input v-model.trim="bookModal.description" class="input" maxlength="255" placeholder="例如：整理自阅读 B 篇" />
          </label>
          <label style="display: flex; align-items: center; gap: 8px; font-weight: 500;">
            <input v-model="bookModal.is_public" type="checkbox" />
            同时公开到公共广场（仅展示词形、音标与释义，绝不公开个人备注）
          </label>
          <p v-if="bookModal.error" class="wb-err" role="alert">{{ bookModal.error }}</p>
          <div style="display: flex; justify-content: flex-end; gap: 8px;">
            <button type="button" class="btn" @click="bookModal.open = false">取消</button>
            <button type="submit" class="btn btn-primary">确认保存</button>
          </div>
        </form>
      </div>
    </div>

    <!-- Modal: Add / Edit Word Item -->
    <div v-if="wordModal.open" class="wb-modal-mask" role="dialog" aria-modal="true" @click.self="wordModal.open = false">
      <div class="wb-modal-card">
        <h3 style="margin: 0 0 12px; color: var(--ink);">{{ wordModal.id ? '编辑单词与备注' : '添加单词到本词单' }}</h3>
        <form class="wb-modal-form" @submit.prevent="submitWordModal">
          <label>
            英文单词
            <input
              v-model.trim="wordModal.word"
              class="input"
              required
              maxlength="64"
              :disabled="Boolean(wordModal.id)"
              placeholder="例如：guarantee"
              @blur="lookupNewWord"
            />
          </label>
          <label>
            音标（留空则自动匹配词典）
            <input v-model.trim="wordModal.phonetic" class="input" maxlength="128" />
          </label>
          <label>
            中文释义
            <input v-model.trim="wordModal.meaning_zh" class="input" maxlength="500" />
          </label>
          <label>
            个人语境备注
            <input v-model.trim="wordModal.user_note" class="input" maxlength="255" placeholder="例如：阅读 p23 遇到" />
          </label>
          <p v-if="wordModal.error" class="wb-err" role="alert">{{ wordModal.error }}</p>
          <div style="display: flex; justify-content: flex-end; gap: 8px;">
            <button type="button" class="btn" @click="wordModal.open = false">取消</button>
            <button type="submit" class="btn btn-primary">确认保存</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { lookupWordApi } from '@/api/imports'
import {
  addWordItemApi,
  clonePublicWordbookApi,
  createWordbookApi,
  deleteWordItemApi,
  deleteWordbookApi,
  listMyWordbooksApi,
  listPublicWordbooksApi,
  listWordbookWordsApi,
  previewPublicWordsApi,
  unpublishPublicWordbookApi,
  updateWordItemApi,
  updateWordbookApi
} from '@/api/wordbooks'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { speakWord } from '@/utils/speech'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const activeTab = ref('mine')
const myBooks = ref([])
const selectedBookId = ref(null)
const bookSearch = ref('')
const bookSourceFilter = ref('')

const wordSearch = ref('')
const wordStatusFilter = ref('all')
const wordLevelFilter = ref('')
const wordsPage = reactive({ items: [], total: 0, page: 1, page_size: 6, total_pages: 1 })

const publicSearch = ref('')
const publicData = reactive({ items: [], total: 0, page: 1, page_size: 6, total_pages: 1 })
const previewBookId = ref(null)
const previewWords = reactive({ items: [], total: 0, page: 1, page_size: 6, total_pages: 1 })

const selectedBook = computed(() => myBooks.value.find((b) => b.id === selectedBookId.value) || null)

function sourceLabel(s) {
  return { photo: '拍照', memo: '备忘录', manual: '手录', cloned: '克隆' }[s] || s
}

function playWord(w) {
  speakWord(w, { onError: (msg) => toast.show(msg, true) })
}

async function loadMyBooks(preferredId = null) {
  try {
    myBooks.value = await listMyWordbooksApi({
      q: bookSearch.value,
      source_type: bookSourceFilter.value
    })
    if (preferredId && myBooks.value.some((b) => b.id === preferredId)) {
      selectedBookId.value = preferredId
    } else if (!myBooks.value.some((b) => b.id === selectedBookId.value)) {
      selectedBookId.value = myBooks.value[0]?.id ?? null
    }
    if (selectedBookId.value) {
      await loadWords(1)
    } else {
      Object.assign(wordsPage, { items: [], total: 0, page: 1, total_pages: 1 })
    }
  } catch (err) {
    toast.show(err.message || '加载词单失败', true)
  }
}

async function loadWords(page = wordsPage.page) {
  if (!selectedBookId.value) return
  try {
    const params = {
      q: wordSearch.value,
      status_filter: wordStatusFilter.value,
      page,
      page_size: 6
    }
    if (wordLevelFilter.value !== '') params.level = Number(wordLevelFilter.value)
    const res = await listWordbookWordsApi(selectedBookId.value, params)
    Object.assign(wordsPage, res)
  } catch (err) {
    toast.show(err.message || '加载词条失败', true)
  }
}

function selectBook(id) {
  selectedBookId.value = id
  wordSearch.value = ''
  wordStatusFilter.value = 'all'
  wordLevelFilter.value = ''
  loadWords(1)
}

function resetAndLoadWords() {
  loadWords(1)
}

function goWordsPage(p) {
  loadWords(p)
}

async function loadPublicBooks(page = 1) {
  try {
    const res = await listPublicWordbooksApi({ q: publicSearch.value, page, page_size: 6 })
    Object.assign(publicData, res)
  } catch (err) {
    toast.show(err.message || '加载公共词单失败', true)
  }
}

async function switchTab(tab) {
  activeTab.value = tab
  if (tab === 'public') {
    await loadPublicBooks(1)
  } else {
    await loadMyBooks()
  }
}

async function togglePreviewPublic(bookId) {
  if (previewBookId.value === bookId) {
    previewBookId.value = null
    return
  }
  previewBookId.value = bookId
  await loadPreviewPage(bookId, 1)
}

async function loadPreviewPage(bookId, page) {
  try {
    const res = await previewPublicWordsApi(bookId, { page, page_size: 6 })
    Object.assign(previewWords, res)
  } catch (err) {
    toast.show(err.message || '预览词条失败', true)
  }
}

async function handleCloneBook(book) {
  try {
    const res = await clonePublicWordbookApi(book.id)
    await auth.refreshMe()
    bookSearch.value = ''
    bookSourceFilter.value = ''
    wordSearch.value = ''
    wordStatusFilter.value = 'all'
    wordLevelFilter.value = ''
    await loadMyBooks(res.wordbook_id)
    activeTab.value = 'mine'
    toast.show(`已克隆《${res.title}》（${res.cloned_count} 词，已剥离原作者个人备注）`)
  } catch (err) {
    toast.show(err.message || '克隆失败', true)
  }
}

async function handleUnpublishPublic(book) {
  if (!window.confirm(`确认将《${book.title}》从公共广场下架？这不会删除作者词单或已克隆的副本。`)) return
  try {
    await unpublishPublicWordbookApi(book.id)
    toast.show(`已下架公开词单《${book.title}》`)
    previewBookId.value = null
    await Promise.all([loadPublicBooks(publicData.page), loadMyBooks()])
  } catch (err) {
    toast.show(err.message || '下架失败', true)
  }
}

async function toggleBookPublic() {
  if (!selectedBook.value) return
  const nextPub = !selectedBook.value.is_public
  if (nextPub && !window.confirm(`确认将《${selectedBook.value.title}》发布到公共广场？（仅展示词形、音标与释义，不暴露个人备注）`)) {
    return
  }
  try {
    await updateWordbookApi(selectedBook.value.id, { is_public: nextPub })
    toast.show(nextPub ? '已发布到公共广场' : '已设为私有')
    await Promise.all([loadMyBooks(selectedBook.value.id), loadPublicBooks(1)])
  } catch (err) {
    toast.show(err.message || '更新状态失败', true)
  }
}

async function handleDeleteBook() {
  if (!selectedBook.value) return
  if (!window.confirm(`确认删除词单《${selectedBook.value.title}》及其全部词条？历史听写战报快照仍会保留。`)) return
  try {
    await deleteWordbookApi(selectedBook.value.id)
    await auth.refreshMe()
    toast.show('词单已删除')
    await Promise.all([loadMyBooks(), loadPublicBooks(1)])
  } catch (err) {
    toast.show(err.message || '删除失败', true)
  }
}

// ===== Modals =====
const bookModal = reactive({ open: false, id: null, title: '', description: '', is_public: false, error: '' })

function openBookModal(book) {
  bookModal.open = true
  bookModal.id = book ? book.id : null
  bookModal.title = book ? book.title : ''
  bookModal.description = book ? book.description : ''
  bookModal.is_public = book ? book.is_public : false
  bookModal.error = ''
}

async function submitBookModal() {
  bookModal.error = ''
  try {
    if (bookModal.id) {
      await updateWordbookApi(bookModal.id, {
        title: bookModal.title,
        description: bookModal.description,
        is_public: bookModal.is_public
      })
      toast.show('词单信息已更新')
      await Promise.all([loadMyBooks(bookModal.id), loadPublicBooks(1)])
      bookModal.open = false
    } else {
      const created = await createWordbookApi({
        title: bookModal.title,
        description: bookModal.description,
        is_public: bookModal.is_public
      })
      await auth.refreshMe()
      toast.show(`已新建词单《${created.title}》`)
      activeTab.value = 'mine'
      await Promise.all([loadMyBooks(created.id), loadPublicBooks(1)])
      bookModal.open = false
    }
  } catch (err) {
    bookModal.error = err.message || '保存失败'
  }
}

const wordModal = reactive({ open: false, id: null, word: '', phonetic: '', meaning_zh: '', user_note: '', error: '' })

function openWordModal(item) {
  wordModal.open = true
  wordModal.id = item ? item.id : null
  wordModal.word = item ? item.word : ''
  wordModal.phonetic = item ? item.phonetic : ''
  wordModal.meaning_zh = item ? item.meaning_zh : ''
  wordModal.user_note = item ? item.user_note : ''
  wordModal.error = ''
}

async function lookupNewWord() {
  if (wordModal.id) return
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
  if (!selectedBook.value) return
  wordModal.error = ''
  try {
    if (wordModal.id) {
      await updateWordItemApi(selectedBook.value.id, wordModal.id, {
        phonetic: wordModal.phonetic,
        meaning_zh: wordModal.meaning_zh,
        user_note: wordModal.user_note
      })
      toast.show('词条已更新')
    } else {
      await addWordItemApi(selectedBook.value.id, {
        word: wordModal.word,
        phonetic: wordModal.phonetic,
        meaning_zh: wordModal.meaning_zh,
        user_note: wordModal.user_note
      })
      await auth.refreshMe()
      toast.show('已添加到当前词单')
    }
    await loadMyBooks(selectedBook.value.id)
    wordModal.open = false
  } catch (err) {
    wordModal.error = err.message || '操作失败'
  }
}

async function handleDeleteWord(w) {
  if (!selectedBook.value) return
  if (!window.confirm(`确认从当前词单删除「${w.word}」？`)) return
  try {
    await deleteWordItemApi(selectedBook.value.id, w.id)
    await auth.refreshMe()
    toast.show(`已删除「${w.word}」`)
    await loadMyBooks(selectedBook.value.id)
  } catch (err) {
    toast.show(err.message || '删除失败', true)
  }
}

onMounted(async () => {
  const queryBookId = route.query.bookId ? Number(route.query.bookId) : null
  await Promise.all([loadMyBooks(queryBookId), loadPublicBooks(1)])
})
</script>

<style scoped>
.wb-tabs {
  display: flex;
  gap: 6px;
  border-bottom: 1px solid var(--hairline);
  margin-bottom: 18px;
}

.wb-tabs button {
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  padding: 9px 14px;
  margin-bottom: -1px;
  color: var(--ink-muted);
  font-weight: 600;
  cursor: pointer;
}

.wb-tabs button.active {
  color: var(--blue);
  border-bottom-color: var(--blue);
}

.wb-grid {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}

@media (max-width: 820px) {
  .wb-grid {
    grid-template-columns: 1fr;
  }
}

.wb-rail {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.wb-rail-filters {
  display: grid;
  gap: 8px;
}

.wb-card-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.wb-item-btn {
  width: 100%;
  text-align: left;
  padding: 11px 12px;
  border-radius: var(--radius-md);
  border: 1px solid var(--hairline);
  background: var(--paper);
  cursor: pointer;
}

.wb-item-btn:hover {
  background: var(--sheet);
}

.wb-item-btn.active {
  border-color: var(--blue);
  background: var(--blue-soft);
}

.wb-item-title {
  font-weight: 700;
  color: var(--ink);
  font-size: 14px;
  word-break: break-word;
}

.wb-item-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12px;
  color: var(--ink-muted);
  margin-top: 4px;
}

.wb-book-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}

.wb-book-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.wb-word-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  margin-bottom: 12px;
}

.wb-table {
  width: 100%;
  border-collapse: collapse;
}

.wb-table th, .wb-table td {
  text-align: left;
  padding: 11px 12px;
  border-bottom: 1px solid var(--hairline);
  vertical-align: top;
}

.wb-table th {
  font-size: 12px;
  font-weight: 600;
  color: var(--ink-muted);
  background: var(--sheet);
}

.wb-table tr:last-child td {
  border-bottom: 0;
}

.wb-headword {
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 700;
  color: var(--ink);
}

.wb-phonetic {
  font-family: var(--font-serif);
  font-size: 12.5px;
  color: var(--ink-muted);
}

.wb-note-text {
  font-size: 12px;
  color: var(--ink-muted);
  margin-top: 3px;
}

.wb-sound-btn {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 0;
  background: var(--blue-soft);
  color: var(--blue);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex: none;
}

.wb-sound-btn:hover {
  background: #dbeafe;
}

.btn-danger {
  color: var(--red);
  border-color: #f3c4c4;
  background: var(--red-soft);
}

.btn-danger:hover:not(:disabled) {
  background: #fee2e2;
}

.wb-pager {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 12px;
  font-size: 12.5px;
  color: var(--ink-muted);
}

.wb-plaza-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 14px;
}

.wb-plaza-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.wb-preview-box {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--hairline-strong);
}

.wb-preview-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 0;
  border-bottom: 1px solid var(--hairline);
}

.wb-preview-row:last-child {
  border-bottom: 0;
}

.wb-empty {
  padding: 28px 16px;
  text-align: center;
  color: var(--ink-muted);
  border: 1px dashed var(--hairline-strong);
  border-radius: var(--radius-md);
  background: var(--sheet);
}

.wb-modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(18, 36, 68, 0.45);
  z-index: 80;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}

.wb-modal-card {
  width: min(440px, 94vw);
  background: var(--paper);
  border: 1px solid var(--hairline);
  border-radius: 16px;
  padding: 20px;
}

.wb-modal-form {
  display: grid;
  gap: 12px;
}

.wb-modal-form > label {
  display: grid;
  gap: 5px;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--ink);
}

.wb-err {
  margin: 0;
  color: var(--red);
  font-size: 13px;
}

@media (max-width: 640px) {
  .hide-sm {
    display: none;
  }
}
</style>
