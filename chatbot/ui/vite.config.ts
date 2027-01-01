import { resolve } from "node:path"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vitest/config"

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": resolve(import.meta.dirname, "./src"),
    },
  },
  build: {
    rollupOptions: {
      input: {
        window: resolve(import.meta.dirname, "index.html"),
        legalbot: resolve(import.meta.dirname, "src/loader.ts"),
      },
      output: {
        entryFileNames: ({ name }) =>
          name === "legalbot" ? "legalbot.js" : "assets/[name]-[hash].js",
      },
    },
  },
  test: { include: ["src/**/*.test.{ts,tsx}"] },
})
