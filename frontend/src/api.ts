import axios, { type InternalAxiosRequestConfig } from 'axios'

type StoredAuth = {
  accessToken: string
  refreshToken?: string
  role: string
  name: string
}

type RetryConfig = InternalAxiosRequestConfig & { _retried?: boolean }

const configuredApiUrl = import.meta.env.VITE_API_URL?.replace(/\/$/, '')
const apiBaseUrl = configuredApiUrl?.includes('talentmatch-api.onrender.com')
  ? `${window.location.origin}/api`
  : configuredApiUrl
    ? `${configuredApiUrl}/api`
    : '/api'

const api = axios.create({ baseURL: apiBaseUrl })
let refreshInFlight: Promise<StoredAuth> | null = null

function readStoredAuth(): StoredAuth | null {
  const raw = localStorage.getItem('talentmatch_auth')
  if (!raw) return null
  try {
    return JSON.parse(raw) as StoredAuth
  } catch {
    localStorage.removeItem('talentmatch_auth')
    return null
  }
}

function expireSession() {
  localStorage.removeItem('talentmatch_auth')
  window.dispatchEvent(new CustomEvent('talentmatch-session-expired'))
}

api.interceptors.request.use((config) => {
  const auth = readStoredAuth()
  if (auth?.accessToken) config.headers.Authorization = `Bearer ${auth.accessToken}`
  return config
})

api.interceptors.response.use(undefined, async (error: unknown) => {
  if (!axios.isAxiosError(error) || error.response?.status !== 401) {
    return Promise.reject(error)
  }

  const request = error.config as RetryConfig | undefined
  if (!request || request._retried || request.url?.includes('/auth/')) {
    return Promise.reject(error)
  }
  request._retried = true

  const auth = readStoredAuth()
  if (!auth?.refreshToken) {
    expireSession()
    return Promise.reject(error)
  }

  if (!refreshInFlight) {
    refreshInFlight = axios.post(`${apiBaseUrl}/auth/refresh`, {
      refresh_token: auth.refreshToken,
    }).then(({ data }) => {
      const updatedAuth: StoredAuth = {
        ...auth,
        accessToken: data.access_token,
        refreshToken: data.refresh_token,
        role: data.role,
      }
      localStorage.setItem('talentmatch_auth', JSON.stringify(updatedAuth))
      return updatedAuth
    }).catch((refreshError: unknown) => {
      if (axios.isAxiosError(refreshError) && refreshError.response?.status === 401) {
        expireSession()
      }
      throw refreshError
    }).finally(() => {
      refreshInFlight = null
    })
  }

  try {
    const refreshedAuth = await refreshInFlight
    request.headers.Authorization = `Bearer ${refreshedAuth.accessToken}`
    return api(request)
  } catch (refreshError) {
    return Promise.reject(refreshError)
  }
})

export default api
