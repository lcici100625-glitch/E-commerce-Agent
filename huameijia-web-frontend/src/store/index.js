import Vue from "vue";
import Vuex from "vuex";

Vue.use(Vuex);

export default new Vuex.Store({
  // 数据库，存储需要全局管理的数据，方便在任何组件中访问或修改
  state: {
    showLoginSignup: false, // 是否显示登录注册弹窗
    isLoading: false,
  },
  // 定义修改state的方法，通过actions中的commit来调用，只能处理同步操作
  mutations: {
    showLoginSignup(state) {
      state.showLoginSignup = true;
    },
    hideLoginSignup(state) {
      state.showLoginSignup = false;
    }
  },
  // 通过commit调用mutations中定义的方法，处理异步操作
  actions: {},
  // 计算state
  getters: {}
});
