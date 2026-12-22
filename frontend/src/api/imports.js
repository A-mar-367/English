import apiClient from './client'

export function getImportWordbooksApi() {
  return apiClient.get('/imports/wordbooks')
}

export function lookupWordApi(word) {
  return apiClient.get('/imports/lookup', { params: { word } })
}

export function parseMemoApi(rawText, sourceType = 'memo') {
  return apiClient.post('/imports/memo', {
    raw_text: rawText,
    source_type: sourceType
  })
}

export function uploadOcrApi(blob, filename = 'photo.jpg') {
  const formData = new FormData()
  formData.append('file', blob, filename)
  return apiClient.post('/imports/ocr', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function loadDemoSampleApi() {
  return apiClient.post('/imports/demo-sample')
}

export function commitImportApi(payload) {
  return apiClient.post('/imports/commit', payload)
}
