import { ref, watchEffect } from 'vue';

const KEY = 'rw_theme';
const saved = (() => {
	try {
		return localStorage.getItem(KEY);
	} catch (e) {
		return null;
	}
})();

export const dark = ref(saved ? saved === 'dark' : window.matchMedia?.('(prefers-color-scheme: dark)').matches);

watchEffect(() => {
	document.documentElement.dataset.theme = dark.value ? 'dark' : 'light';
	try {
		localStorage.setItem(KEY, dark.value ? 'dark' : 'light');
	} catch (e) {
		/* storage can be blocked: the theme just won't be remembered */
	}
});

export const toggleTheme = () => (dark.value = !dark.value);
