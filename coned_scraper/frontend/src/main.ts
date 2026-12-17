import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './assets/global.css'

function showBoot(message: string) {
  const boot = document.getElementById('boot')
  if (!boot) return
  boot.textContent = message
  boot.style.display = 'block'
}

function hideBoot() {
  const boot = document.getElementById('boot')
  if (boot) boot.remove()
}

window.addEventListener('error', (event) => {
  showBoot('Con Edison UI failed to load: ' + (event.message || 'script error'))
})
window.addEventListener('unhandledrejection', (event) => {
  const reason = event.reason
  const message = reason && reason.message ? reason.message : String(reason || 'unknown error')
  showBoot('Con Edison UI failed to load: ' + message)
})

try {
  const app = createApp(App)
  app.config.errorHandler = (err) => {
    const message = err && (err as Error).message ? (err as Error).message : String(err)
    console.error(err)
    showBoot('Con Edison UI error: ' + message)
  }
  app.use(router)
  app.mount('#app')
  hideBoot()
} catch (err) {
  const message = err && (err as Error).message ? (err as Error).message : String(err)
  showBoot('Con Edison UI failed to start: ' + message)
}
