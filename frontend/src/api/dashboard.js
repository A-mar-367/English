import apiClient from './client'

export function getDashboardOverviewApi(days = 14) {
  return apiClient.get('/dashboard/overview', { params: { days } })
}

export function listAdminImportLogsApi(params = {}) {
  return apiClient.get('/admin/import-logs', { params })
}

export function listAdminPublicWordbooksApi() {
  return apiClient.get('/admin/public-wordbooks')
}
