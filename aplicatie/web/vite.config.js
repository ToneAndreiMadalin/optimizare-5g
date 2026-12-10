import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" -> site-ul functioneaza din orice subfolder (de exemplu https://<utilizator>.github.io/<repo>/)
export default defineConfig({ plugins: [react()], base: "./" });
