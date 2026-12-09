import { resolve } from 'node:path';
import { defineConfig } from 'vite';

// De bundel van het thema: src/flux.js naar theme/assets/flux/flux.js, met de stukken van Mermaid (die enkel laden op
// een pagina met een diagram) ernaast. MkDocs kopieert theme/assets/ mee naar de site.
export default defineConfig({
    base: './',
    publicDir: false,
    build: {
        outDir: resolve(import.meta.dirname, 'theme/assets/flux'),
        emptyOutDir: true,
        target: 'es2022',
        rollupOptions: {
            input: resolve(import.meta.dirname, 'src/flux.js'),
            output: {
                entryFileNames: 'flux.js',
                chunkFileNames: 'stukken/[name]-[hash].js',
                assetFileNames: 'stukken/[name]-[hash][extname]',
            },
        },
        chunkSizeWarningLimit: 3000,
    },
});
