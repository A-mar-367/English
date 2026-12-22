<template>
  <RouterView />
  <div v-if="toast.message" class="global-toast" :class="{ error: toast.isError }" role="status" aria-live="polite">
    {{ toast.message }}
  </div>
</template>

<script setup>
import { useToastStore } from '@/stores/toast'
const toast = useToastStore()
</script>

<style scoped>
.global-toast {
  position: fixed;
  right: 20px;
  bottom: 24px;
  z-index: 100;
  background: var(--ink);
  color: #ffffff;
  padding: 10px 16px;
  border-radius: 10px;
  font-size: 13.5px;
  max-width: min(380px, 90vw);
  box-shadow: 0 8px 24px rgba(23, 37, 84, 0.22);
}

.global-toast.error {
  background: var(--red);
}
</style>
