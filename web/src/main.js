import "@fontsource-variable/geist/wght.css";
import "@fontsource-variable/geist-mono/wght.css";
import "./style.css";
import { createApp } from "vue";
import { createRouter, createWebHashHistory } from "vue-router";
import App from "./App.vue";
import Activity from "./pages/Activity.vue";
import Home from "./pages/Home.vue";
import Project from "./pages/Project.vue";
import Projects from "./pages/Projects.vue";
import Time from "./pages/Time.vue";
import { start } from "./store.js";

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: "/", name: "home", component: Home },
    { path: "/projects", name: "projects", component: Projects, meta: { title: "Projects" } },
    { path: "/projects/:name", name: "project", component: Project, props: true },
    { path: "/activity", name: "activity", component: Activity, meta: { title: "Activity" } },
    { path: "/time", name: "time", component: Time, meta: { title: "Time and tasks" } },
    { path: "/:rest(.*)", redirect: "/" },
  ],
  scrollBehavior: () => ({ top: 0 }),
});
router.afterEach((to) => {
  const title = to.params.name || to.meta.title;
  document.title = title ? `${title} · Overture` : "Overture";
});

start();
createApp(App).use(router).mount("#app");
