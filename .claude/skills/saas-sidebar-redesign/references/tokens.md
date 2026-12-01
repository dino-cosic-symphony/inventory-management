# Design tokens

Paste at the top of the global (unscoped) `<style>` block in `client/src/App.vue`. Values come from the palette the app already uses, so nothing changes hue - it only gets names and a scale.

```css
:root {
  /* Spacing: 4px base scale. Use these for every padding, margin and gap. */
  --space-1: 0.25rem; /* 4px */
  --space-2: 0.5rem; /* 8px */
  --space-3: 0.75rem; /* 12px */
  --space-4: 1rem; /* 16px */
  --space-5: 1.25rem; /* 20px */
  --space-6: 1.5rem; /* 24px */
  --space-8: 2rem; /* 32px */
  --space-10: 2.5rem; /* 40px */

  /* Surfaces and text (existing slate palette) */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-hover: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-body: #334155;
  --color-text-muted: #64748b;
  --color-text-subtle: #94a3b8;

  /* Brand / interaction */
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
  --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.25);

  /* Status (text on soft background pairs already used by .badge) */
  --color-success: #059669;
  --color-warning: #ea580c;
  --color-danger: #dc2626;
  --color-info: #2563eb;

  /* Shape and depth */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --topbar-height: 56px;
  --content-max-width: 1440px;
  --transition-fast: 150ms ease;
  --transition-base: 200ms ease;

  /* Typography */
  --font-size-xs: 0.75rem;
  --font-size-sm: 0.8125rem;
  --font-size-base: 0.875rem;
  --font-size-md: 0.9375rem;
  --font-size-lg: 1.125rem;
  --font-size-xl: 1.5rem;
}
```

## Mapping old values to tokens

When converting existing global styles, round to the nearest step:

| Old                    | Token                     |
| ---------------------- | ------------------------- |
| `0.313rem`, `0.375rem` | `--space-1` / `--space-2` |
| `0.5rem`, `0.625rem`   | `--space-2`               |
| `0.75rem`, `0.875rem`  | `--space-3`               |
| `1rem`                 | `--space-4`               |
| `1.25rem`              | `--space-5`               |
| `1.5rem`               | `--space-6`               |
| `2rem`                 | `--space-8`               |
| `#e2e8f0`              | `--color-border`          |
| `#64748b`              | `--color-text-muted`      |
| `#0f172a`              | `--color-text`            |
| `border-radius: 10px`  | `--radius-lg`             |
