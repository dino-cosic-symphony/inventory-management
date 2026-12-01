# Sidebar icons

Simple 24x24 outline icons, drawn for this app. Render each one with the same wrapper so they look like one set:

```html
<svg
  class="nav-icon"
  viewBox="0 0 24 24"
  width="20"
  height="20"
  fill="none"
  stroke="currentColor"
  stroke-width="1.75"
  stroke-linecap="round"
  stroke-linejoin="round"
  aria-hidden="true"
>
  <!-- inner markup below -->
</svg>
```

Store the inner markup as strings in the nav config and render with `v-html`. That's safe here because the strings are static constants in the source, never user data. Or make a tiny `NavIcon` component with a `name` prop and a `v-if` chain.

| name       | route         | inner markup                                                                                                                                                                                               |
| ---------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| overview   | `/`           | `<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>` |
| inventory  | `/inventory`  | `<path d="M21 8l-9-5-9 5 9 5 9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>`                                                                                                                      |
| orders     | `/orders`     | `<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1"/><path d="M9 10h6M9 14h6M9 18h4"/>`                                                                                                 |
| restocking | `/restocking` | `<path d="M3 6h11v10H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>`                                                                                      |
| finance    | `/spending`   | `<circle cx="12" cy="12" r="9"/><path d="M15 9.5c0-1.4-1.3-2.5-3-2.5s-3 1-3 2.3c0 3 6 1.7 6 4.7 0 1.3-1.3 2.5-3 2.5s-3-1.1-3-2.5"/><path d="M12 5.5v13"/>`                                                 |
| demand     | `/demand`     | `<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>`                                                                                                                                                       |
| reports    | `/reports`    | `<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M2 20h20"/>`                                                                                                                        |

Utility icons:

| name     | use                                           | inner markup                                                  |
| -------- | --------------------------------------------- | ------------------------------------------------------------- |
| collapse | sidebar toggle (rotate 180deg when collapsed) | `<path d="M11 17l-5-5 5-5"/><path d="M18 17l-5-5 5-5"/>`      |
| menu     | mobile hamburger                              | `<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>` |
| close    | mobile drawer close                           | `<path d="M6 6l12 12"/><path d="M18 6L6 18"/>`                |
