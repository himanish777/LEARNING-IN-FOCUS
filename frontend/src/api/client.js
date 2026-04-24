import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

// Attach JWT to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('rtrp_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Handle 401 — clear teacher token and redirect, but only outside of auth pages
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      const path = window.location.pathname
      // Don't redirect-loop on the login page itself or admin pages
      const isAuthPage = path === '/login' || path.startsWith('/admin')
      if (!isAuthPage) {
        localStorage.removeItem('rtrp_token')
        localStorage.removeItem('rtrp_user')
        window.location.href = '/login'
      }
    }
    return Promise.reject(err)
  }
)

export default api
