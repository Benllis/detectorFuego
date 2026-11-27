import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' para que funcione tanto dentro de la app (Capacitor) como servida por el backend en /app/
export default defineConfig({ base: './', plugins: [react()], server: { host: true, port: 5173 }, build: { sourcemap: false } });
