// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import path from 'node:path';
import vue from '@vitejs/plugin-vue';
import { defineConfig } from 'vite';

export default defineConfig(async () => {
	const { default: frappeui } = await import('frappe-ui/vite');
	return {
		plugins: [
			frappeui({
				frappeProxy: { port: 8080, source: '^/(app|login|api|assets|files|private)' },
				jinjaBootData: true,
				lucideIcons: true,
				buildConfig: {
					indexHtmlPath: '../routewise/www/routewise.html',
					emptyOutDir: true,
					sourcemap: false,
				},
			}),
			vue(),
		],
		build: {
			chunkSizeWarningLimit: 2000,
			outDir: '../routewise/public/frontend',
			emptyOutDir: true,
			target: 'es2020',
		},
		resolve: {
			alias: {
				'@': path.resolve(__dirname, 'src'),
				'tailwind.config.js': path.resolve(__dirname, 'tailwind.config.js'),
			},
		},
		server: { allowedHosts: true },
	};
});
