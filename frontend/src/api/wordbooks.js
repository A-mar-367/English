import apiClient from './client'

export function listMyWordbooksApi(params = {}) {
  return apiClient.get('/wordbooks', { params })
}

export function createWordbookApi(payload) {
  return apiClient.post('/wordbooks', payload)
}

export function updateWordbookApi(bookId, payload) {
  return apiClient.put(`/wordbooks/${bookId}`, payload)
}

export function deleteWordbookApi(bookId) {
  return apiClient.delete(`/wordbooks/${bookId}`)
}

export function listWordbookWordsApi(bookId, params = {}) {
  return apiClient.get(`/wordbooks/${bookId}/words`, { params })
}

export function addWordItemApi(bookId, payload) {
  return apiClient.post(`/wordbooks/${bookId}/words`, payload)
}

export function updateWordItemApi(bookId, wordId, payload) {
  return apiClient.put(`/wordbooks/${bookId}/words/${wordId}`, payload)
}

export function deleteWordItemApi(bookId, wordId) {
  return apiClient.delete(`/wordbooks/${bookId}/words/${wordId}`)
}

export function listPublicWordbooksApi(params = {}) {
  return apiClient.get('/public/wordbooks', { params })
}

export function previewPublicWordsApi(bookId, params = {}) {
  return apiClient.get(`/public/wordbooks/${bookId}/words`, { params })
}

export function clonePublicWordbookApi(bookId) {
  return apiClient.post(`/public/wordbooks/${bookId}/clone`)
}

export function unpublishPublicWordbookApi(bookId) {
  return apiClient.patch(`/public/wordbooks/${bookId}/unpublish`)
}
