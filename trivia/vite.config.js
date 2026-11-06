import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig } from "vite";

// https://vite.dev/config/
export default defineConfig({
  plugins: [svelte()],
  base: "/trivia/", // where FastAPI will serve the finished app
  server: {
    proxy: {
      // Ask FastAPI for the flashcard site's stylesheet
      "/static": "http://127.0.0.1:8000",
    },
  },
});
