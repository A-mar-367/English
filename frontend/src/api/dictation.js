import apiClient from './client'

export function getDictationQueueApi(params = {}) {
  return apiClient.get('/dictation/queue', { params })
}

export function submitDictationSessionApi(payload) {
  return apiClient.post('/dictation/sessions', payload)
}

export function getDictationSessionApi(sessionId) {
  return apiClient.get(`/dictation/sessions/${sessionId}`)
}
