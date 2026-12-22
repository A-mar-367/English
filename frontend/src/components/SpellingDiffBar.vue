<template>
  <span class="diff-bar" :class="[`diff-${size}`]" :aria-label="ariaSummary">
    <template v-if="segments && segments.length">
      <span
        v-for="(seg, idx) in segments"
        :key="idx"
        class="diff-ch"
        :class="`diff-${seg.type}`"
        :title="titleOf(seg.type)"
      >{{ seg.ch === ' ' ? '␣' : seg.ch }}</span>
    </template>
    <span v-else class="diff-ch diff-same">{{ fallbackText }}</span>
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  segments: {
    type: Array,
    default: () => []
  },
  fallbackText: {
    type: String,
    default: ''
  },
  size: {
    type: String,
    default: 'md'
  }
})

function titleOf(type) {
  if (type === 'del') return '多拼/错拼字母'
  if (type === 'ins') return '漏拼/应补字母'
  return '拼写正确'
}

const ariaSummary = computed(() => {
  if (!props.segments?.length) return props.fallbackText || ''
  return props.segments
    .map((s) => (s.type === 'del' ? `[-${s.ch}]` : s.type === 'ins' ? `[+${s.ch}]` : s.ch))
    .join('')
})
</script>

<style scoped>
.diff-bar {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 1px;
  font-family: var(--font-mono);
  letter-spacing: 0.04em;
  line-height: 1.4;
}

.diff-md {
  font-size: 15px;
}

.diff-lg {
  font-size: 22px;
}

.diff-ch {
  display: inline-block;
  padding: 0 2px;
  border-radius: 3px;
}

.diff-same {
  color: var(--ink);
  font-weight: 600;
}

.diff-del {
  color: var(--red);
  background: var(--red-soft);
  text-decoration: line-through;
  text-decoration-thickness: 2px;
  opacity: 0.92;
}

.diff-ins {
  color: #ffffff;
  background: var(--red);
  font-weight: 700;
  padding: 0 4px;
  margin: 0 1px;
}
</style>
