import { computed, reactive, ref } from 'vue'
import { defineStore } from 'pinia'

export const MEMO_SAMPLE =
  '1. ambiguous 模棱两可的 p23\nresilent - 有韧性的，阅读遇到的\npragmatic / ephemeral'

function createBlankDraft() {
  return {
    raw: '',
    rows: [],
    target: '__new__',
    image: '',
    meta: '',
    mock: false,
    dirty: false,
    engineName: 'local-regex-parser',
    ms: 0
  }
}

export const useImportDraftStore = defineStore('importDraft', () => {
  const activeTab = ref('memo')
  const drafts = reactive({
    photo: createBlankDraft(),
    memo: createBlankDraft(),
    manual: createBlankDraft()
  })

  const currentDraft = computed(() => drafts[activeTab.value])

  function setTab(tab) {
    if (['photo', 'memo', 'manual'].includes(tab)) {
      activeTab.value = tab
    }
  }

  function resetTab(tab = activeTab.value) {
    const keepTarget = drafts[tab].target
    Object.assign(drafts[tab], createBlankDraft(), { target: keepTarget })
  }

  function resetAll() {
    activeTab.value = 'memo'
    Object.assign(drafts.photo, createBlankDraft())
    Object.assign(drafts.memo, createBlankDraft())
    Object.assign(drafts.manual, createBlankDraft())
  }

  return {
    activeTab,
    drafts,
    currentDraft,
    setTab,
    resetTab,
    resetAll
  }
})
