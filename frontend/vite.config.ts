import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

// URL pública del sitio para la vista previa de WhatsApp. En Render se toma sola (RENDER_EXTERNAL_URL).
const SITE_URL = (process.env.SITE_URL ?? process.env.RENDER_EXTERNAL_URL ?? "").replace(/\/$/, "");
const siteUrlPlugin = { name: "site-url", transformIndexHtml: (html: string) => html.replaceAll("%SITE_URL%", SITE_URL) };

const proxy = { "/api": process.env.API_URL ?? "http://localhost:8000" };

export default defineConfig({
  plugins: [
    react(),
    siteUrlPlugin,
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["icon.svg", "apple-touch-icon.png", "og-image.png"],
      manifest: {
        name: "Pluviómetro Provincial de San Luis",
        short_name: "Pluviómetro SL",
        description: "Registro de lluvias de pluviómetros de San Luis",
        lang: "es-AR",
        start_url: "/",
        display: "standalone",
        orientation: "portrait",
        background_color: "#ffffff",
        theme_color: "#1258a8",
        icons: [
          { src: "icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      // Service worker propio (src/sw.ts): caché de la app + envío en segundo plano.
      strategies: "injectManifest",
      srcDir: "src",
      filename: "sw.ts",
      injectManifest: { globPatterns: ["**/*.{js,css,html,svg,png,ico,webmanifest}"] },
    }),
  ],
  server: { proxy },
  preview: { proxy },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
} as any);
