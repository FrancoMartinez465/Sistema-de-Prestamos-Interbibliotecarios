import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En desarrollo, Vite redirige /api a Flask: el navegador ve un solo origen
// y la cookie de sesión funciona sin configurar CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:5000',
    },
  },
})
