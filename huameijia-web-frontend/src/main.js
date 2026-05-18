import Vue from 'vue'
import App from './App.vue'
import router from './router/'
import store from './store'
import './plugins/element.js'
import 'normalize.css'
import '@/assets/css/base.css'
import '@/assets/css/markdownStyles.css'
import 'highlight.js/styles/vs2015.css'; // 或其他主题
import 'element-ui/lib/theme-chalk/index.css'; // 确保选择器的样式正常

Vue.config.productionTip = false

new Vue({
  router,
  store,
  render: h => h(App),
}).$mount('#app')
