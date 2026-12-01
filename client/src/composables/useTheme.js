import { ref, watch } from "vue";

const STORAGE_KEY = "app-theme";

// localStorage can throw (private mode, blocked storage); theming must still work.
const readStored = () => {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return value === "dark" || value === "light" ? value : null;
  } catch (err) {
    return null;
  }
};

// An explicit saved choice wins; otherwise follow the OS preference.
// matchMedia is missing in some test/SSR environments, so fall back to light.
const getInitialTheme = () => {
  const stored = readStored();
  if (stored) return stored;
  if (
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function"
  ) {
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }
  return "light";
};

// Module-level ref so every caller shares the same state (same pattern as useFilters)
const theme = ref(getInitialTheme());

// The CSS palette is keyed off this attribute (see :root[data-theme="dark"] in App.vue)
const applyTheme = (value) => {
  if (typeof document !== "undefined") {
    document.documentElement.setAttribute("data-theme", value);
  }
};

// Apply immediately at import time so the first paint is already themed
applyTheme(theme.value);

watch(theme, (value) => {
  applyTheme(value);
  try {
    localStorage.setItem(STORAGE_KEY, value);
  } catch (err) {
    // Ignore: the choice just won't persist across reloads
  }
});

export function useTheme() {
  const toggleTheme = () => {
    theme.value = theme.value === "dark" ? "light" : "dark";
  };

  return { theme, toggleTheme };
}
