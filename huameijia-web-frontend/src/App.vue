<template>
  <div id="app">
    <router-view></router-view>
    <LoginSignup v-if="showLoginSignup" :showLoginSignup="showLoginSignup"
      @update:showLoginSignup="updateShowLoginSignup" />
  </div>
</template>

<script>
import LoginSignup from './components/LoginSignup.vue';
import { mapState } from 'vuex';

export default {
  name: 'app',
  components: {
    LoginSignup,
  },
  computed: {
    ...mapState(['showLoginSignup', 'isLoading']),
  },
  methods: {
    updateShowLoginSignup() {
      this.$store.commit('hideLoginSignup');
    }
  }
};
</script>
