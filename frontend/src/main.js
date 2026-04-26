import { createApp } from 'vue'
import App from './App.vue'
import vuetify from './plugins/vuetify'
import router from './router' // Импортируем роутер
import './styles/styles.css'

const app = createApp(App)

// Используем Vuetify
app.use(vuetify)
// Используем Vue Router
app.use(router)

app.mount('#app')