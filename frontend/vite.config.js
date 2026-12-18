import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// dev: `npm run dev` on :5173, API calls proxied to the FastAPI server on :8000
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000", "/health": "http://localhost:8000" } },
});
