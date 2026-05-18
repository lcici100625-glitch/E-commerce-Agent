import Vue, { component } from "vue";
import VueRouter from "vue-router";

import Chat from "@/views/chat.vue";

Vue.use(VueRouter);

const routes = [
  {
    path: "/",
    component: Chat,
  },
];

const router = new VueRouter({
  mode: "history",
  base: process.env.BASE_URL,
  routes,
});

export default router;
