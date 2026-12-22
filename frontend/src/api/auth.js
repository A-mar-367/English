import apiClient from './client'

export function loginApi(payload) {
  return apiClient.post('/auth/login', payload)
}

export function registerApi(payload) {
  return apiClient.post('/auth/register', payload)
}

export function getMeApi() {
  return apiClient.get('/auth/me')
}

export function getHealthApi() {
  return apiClient.get('/health')
}
