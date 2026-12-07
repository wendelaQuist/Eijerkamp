import { createApp } from 'vue'
import App from './App.vue'
import './Style.css'
import router from './Router/Index.js'

createApp(App).use(router).mount('#app')
