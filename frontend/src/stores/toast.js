import { ref } from 'vue'
import { defineStore } from 'pinia'

export const useToastStore = defineStore('toast', () => {
  const message = ref('')
  const isError = ref(false)
  let timer = null

  function show(msg, error = false) {
    message.value = msg
    isError.value = error
    clearTimeout(timer)
    timer = setTimeout(() => {
      message.value = ''
    }, 3400)
  }

  return { message, isError, show }
})
