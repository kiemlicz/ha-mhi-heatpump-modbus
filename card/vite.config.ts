import { defineConfig } from "vite";

export default defineConfig({
  build: {
    outDir: "../custom_components/mhi_heatpump/www",
    emptyOutDir: false,
    target: "es2022",
    minify: true,
    sourcemap: false,
    lib: {
      entry: "src/mhi-heatpump-card.ts",
      formats: ["es"],
      fileName: () => "mhi-heatpump-card.js",
    },
  },
});
