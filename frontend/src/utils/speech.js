export function cancelSpeech() {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      window.speechSynthesis.cancel()
    } catch {
      // ignore
    }
  }
}

export function speakWord(text, { lang = 'en-US', rate = 1.0, onEnd, onError } = {}) {
  if (!text) {
    onEnd?.()
    return false
  }
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
    onError?.('当前浏览器不支持语音合成，已切换为静音模式')
    onEnd?.()
    return false
  }
  try {
    window.speechSynthesis.cancel()
    const utter = new SpeechSynthesisUtterance(text)
    utter.lang = lang
    utter.rate = rate
    if (onEnd) {
      let finished = false
      const done = () => {
        if (finished) return
        finished = true
        onEnd()
      }
      utter.onend = done
      utter.onerror = done
    }
    window.speechSynthesis.speak(utter)
    return true
  } catch {
    onError?.('语音播报失败，请检查系统语音包')
    onEnd?.()
    return false
  }
}

export function speakItems(items, { onError } = {}) {
  if (!Array.isArray(items) || !items.length) return false
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
    onError?.('当前浏览器不支持语音合成，已切换为静音倒计时')
    return false
  }
  try {
    window.speechSynthesis.cancel()
    for (const item of items) {
      if (!item?.text) continue
      const utter = new SpeechSynthesisUtterance(item.text)
      utter.lang = item.lang || 'en-US'
      utter.rate = item.rate ?? 1.0
      window.speechSynthesis.speak(utter)
    }
    return true
  } catch {
    onError?.('语音播报失败，请检查系统语音包')
    return false
  }
}
