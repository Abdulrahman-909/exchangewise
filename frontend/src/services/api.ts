
import axios from 'axios'

const api = axios.create({
  baseURL: '/api/',

  timeout: 15000,

  withCredentials: true,

  xsrfCookieName: 'csrftoken',

  xsrfHeaderName: 'X-CSRFToken',

  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

export default api
