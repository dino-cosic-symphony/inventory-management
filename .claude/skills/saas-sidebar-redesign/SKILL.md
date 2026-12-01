---
name: saas-sidebar-redesign
description: Redesign this inventory-management Vue 3 client into a modern SaaS-style interface - replace the top nav bar with a grouped, collapsible left sidebar (inline SVG icons, mobile drawer), add a slim sticky top bar, introduce design tokens for consistent spacing, and polish cards, tables and page headers app-wide while keeping the existing slate palette. Use this skill whenever the user wants to move navigation to a sidebar, make the app look more like a SaaS product / dashboard (Linear, Stripe, Vercel style), says the top nav is crowded, asks to "modernize", "polish", "clean up the layout", fix inconsistent spacing, or make the UI look more professional - even if they never say the word "sidebar".
---

# SaaS Sidebar Redesign (inventory-management client)

This skill turns the current top-nav layout of `client/` into a SaaS app shell:

```
+------------+-------------------------------------------+
|  Brand     |  Page title            Lang  Profile      |  <- sticky top bar (56px)
|            +-------------------------------------------+
|  OPERATIONS|  FilterBar (sticky under top bar)         |
|  Overview  +-------------------------------------------+
|  Inventory |                                           |
|  Orders    |  <router-view />                          |
|  Restocking|  (max-width content, token spacing)       |
|  INSIGHTS  |                                           |
|  Finance   |                                           |
|  Demand    |                                           |
|  Reports   |                                           |
|            |                                           |
|  [<<]      |                                           |
+------------+-------------------------------------------+
```

The goal is a calm, professional interface: same colors the team already uses, but with real structure (a token scale instead of ad-hoc rem values), a navigation pattern that scales past seven items, and consistent rhythm across every page.

Scope is **shell + global polish**: rebuild the frame and the shared styles; give views light touch-ups only. Don't rewrite view layouts, charts or business logic - those carry behavior that the user didn't ask to change, and big diffs in 1000-line views are where regressions hide.

## Who does the editing

The repo's CLAUDE.md says any significant `.vue` work goes to the `vue-expert` subagent. If you are the main agent and have the Agent tool, do the planning yourself, then delegate the edits to `vue-expert` and pass it the path to this SKILL.md plus `references/` so it works from the same spec. If you are already `vue-expert`, or a subagent without delegation, do the edits directly.

## What exists today (read before changing)

| File                                  | What matters                                                                                                                                                                                                                                                                                                        |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `client/src/App.vue`                  | `<header class="top-nav">` with logo (`nav.companyName`, `nav.subtitle`), 7 `router-link`s, `LanguageSwitcher`, `ProfileMenu`. Unscoped `<style>` holds ALL global styles (`.page-header`, `.card`, `.stat-card`, tables, `.badge`, `.loading`, `.error`). Modals and task logic live here too - keep them working. |
| `client/src/main.js`                  | Routes: `/`, `/inventory`, `/orders`, `/demand`, `/restocking`, `/spending`, `/reports`. `Backlog.vue` exists but is not routed - leave it out of the nav.                                                                                                                                                          |
| `client/src/components/FilterBar.vue` | `position: sticky; top: 70px` and `max-width: 1600px; padding: 0 2rem` - both coupled to the old header. Must follow the new top bar height and content width.                                                                                                                                                      |
| `client/src/locales/en.js`, `ja.js`   | `nav.*` keys. There is **no** `nav.reports` key - "Reports" is hardcoded in App.vue. Every new label needs an entry in both files.                                                                                                                                                                                  |
| `client/src/composables/useI18n.js`   | `const { t } = useI18n()` - use this for all labels.                                                                                                                                                                                                                                                                |

Project rules that still apply: Composition API in the `export default { setup() {} }` style the codebase uses, no emojis in UI, no new npm dependencies, unique `:key`s in `v-for`.

## Target design

### 1. Design tokens (`:root` in App.vue)

Put a token block at the top of App.vue's global `<style>` and use it everywhere you touch. Read `references/tokens.md` for the full block; the essentials are:

- **Spacing**: 4px scale (`--space-1` 4px ... `--space-8` 32px, `--space-10` 40px). Every padding/margin/gap in shell and global styles should use these. This is what "consistent spacing" means in practice: one scale, used everywhere.
- **Colors**: the existing slate palette as named tokens (`--color-bg`, `--color-surface`, `--color-border`, `--color-text`, `--color-text-muted`, `--color-primary` #2563eb, status colors). Don't introduce new hues.
- **Layout**: `--sidebar-width: 240px`, `--sidebar-width-collapsed: 64px`, `--topbar-height: 56px`, `--content-max-width: 1440px`.
- **Radius and shadow**: `--radius-sm/md/lg`, `--shadow-sm/md`.

Converting the existing global classes to tokens is part of the job, so the views inherit consistent spacing without editing each one.

### 2. Shell layout

App.vue becomes:

```html
<div
  class="app-shell"
  :class="{ 'is-collapsed': collapsed, 'is-mobile-open': mobileOpen }"
>
  <AppSidebar ... />
  <div class="app-main">
    <header class="app-topbar">
      mobile menu button | page title | LanguageSwitcher | ProfileMenu
    </header>
    <FilterBar />
    <main class="main-content"><router-view /></main>
  </div>
  <!-- existing modals unchanged -->
</div>
```

- Use CSS grid on `.app-shell` (`grid-template-columns: var(--sidebar-width) 1fr`), switching to the collapsed width via the `is-collapsed` class. Animate `grid-template-columns` / width with a short transition (~200ms).
- The sidebar is `position: sticky; top: 0; height: 100vh` with its own scroll, so long pages don't drag the nav away.
- The top bar is sticky at `top: 0` inside `.app-main`, height `var(--topbar-height)`, white surface, bottom border. It shows the **current page title**, derived from the route via the same nav config the sidebar uses (one source of truth - don't duplicate the label list).
- FilterBar becomes sticky at `top: var(--topbar-height)` and its inner container uses `--content-max-width` and token padding so its left edge lines up with the page content.
- `.main-content`: `max-width: var(--content-max-width)`, `padding: var(--space-6) var(--space-8)`, centered within `.app-main`.
- Delete the old `.top-nav`, `.nav-container`, `.nav-tabs`, `.logo` CSS. Dead CSS confuses the next person.

### 3. `AppSidebar.vue` (new component)

- **Nav config** as a single array (in a small `client/src/navigation.js` or inside the component and exported), grouped:
  - `nav.groups.operations`: Overview `/`, Inventory `/inventory`, Orders `/orders`, Restocking `/restocking`
  - `nav.groups.insights`: Finance `/spending`, Demand Forecast `/demand`, Reports `/reports`

  Each item: `{ to, labelKey, icon }`. Keyed by `to` in `v-for`.

- **Brand block** at top: `nav.companyName` as the title, `nav.subtitle` in small muted text below. In collapsed mode, show a compact monogram (first letter in a rounded square) instead.
- **Icons**: inline SVG, one per item, from `references/icons.md`. 20px, `stroke="currentColor"`, so they pick up active/hover color for free. No icon library.
- **Active state**: exact match for `/`, prefix match for the others. Active item gets `--color-primary` text, a light primary background (`#eff6ff`) and a 3px left indicator bar. Set `aria-current="page"` on the active link (router-link does this when using `exact-active-class`/`active-class` correctly; verify).
- **Group labels**: small uppercase muted text (`0.6875rem`, letter-spacing `0.06em`). Hidden in collapsed mode, replaced by a thin divider so groups stay visually separated.
- **Collapse toggle** at the bottom of the sidebar (double-chevron icon, rotates 180deg when collapsed). In collapsed mode, labels are hidden, icons centered, and each link gets `:title` with its label so hover still tells you where it goes. The button needs an `aria-label` (`nav.collapse` / `nav.expand`) and `aria-expanded`.

### 4. State: `useSidebar` composable

Create `client/src/composables/useSidebar.js` with module-level refs (same pattern as `useFilters.js`) so App.vue, the sidebar and the top bar share state:

- `collapsed` - persisted to `localStorage` under `sidebar-collapsed`. Wrap reads and writes in try/catch: storage can throw in private mode, and the app must still render.
- `mobileOpen` - not persisted.
- `toggleCollapsed()`, `openMobile()`, `closeMobile()`.

### 5. Mobile drawer (< 1024px)

- At `max-width: 1023px`, the grid becomes a single column; the sidebar becomes `position: fixed`, full height, `width: var(--sidebar-width)` (always expanded on mobile, whatever `collapsed` says), translated off-canvas, and slides in when `is-mobile-open` is set.
- A semi-transparent overlay (`rgba(15, 23, 42, 0.4)`) behind the drawer closes it on click.
- The top bar shows a hamburger button (`aria-label` = `nav.openMenu`) only on mobile; the collapse toggle is hidden on mobile.
- Close the drawer on route change (`watch(() => route.path, closeMobile)`) and on `Escape`.
- FilterBar's filters should wrap instead of overflowing horizontally on narrow screens.

### 6. i18n

Add to `nav` in **both** `en.js` and `ja.js`:

| key                 | en               | ja                     |
| ------------------- | ---------------- | ---------------------- |
| `reports`           | Reports          | レポート               |
| `groups.operations` | Operations       | オペレーション         |
| `groups.insights`   | Insights         | インサイト             |
| `collapse`          | Collapse sidebar | サイドバーを折りたたむ |
| `expand`            | Expand sidebar   | サイドバーを展開       |
| `openMenu`          | Open menu        | メニューを開く         |
| `closeMenu`         | Close menu       | メニューを閉じる       |

Then replace the hardcoded "Reports" string.

### 7. Global polish (light touch)

Using the tokens, tighten the shared classes in App.vue so every view benefits:

- `.page-header`: h2 at `1.5rem`, weight 600-700, muted description below, `margin-bottom: var(--space-6)`. The top bar shows the page title too, so the in-page header stays useful but should not shout.
- `.card`, `.stat-card`: `--radius-lg`, `--color-border`, `--shadow-sm`, padding `var(--space-5)`, consistent `margin-bottom` / grid `gap: var(--space-5)`.
- Tables: header row `--color-bg`, cell padding `var(--space-3) var(--space-4)`, row hover kept.
- Badges: `--radius-sm`, consistent padding, keep the status color pairs.
- Buttons, if a shared style exists, get a visible `:focus-visible` ring (`0 0 0 3px rgba(37, 99, 235, 0.25)`). Add the same focus ring to sidebar links and toggles: keyboard users need to see where they are.

In views, change only what fights the new shell: hardcoded `max-width`/side padding that duplicates `.main-content`, sticky offsets that assumed the 70px header (`grep -rn "70px\|sticky" client/src`), and spacing values that are clearly off-scale on page-level containers. Leave chart internals, modals' internal layout and data logic alone.

## Verification

A redesign isn't done until you have seen it. Do these in order:

1. `cd client && npm run build` - must pass with no new warnings.
2. Start the app (the `start` skill/command, or backend `cd server && uv run python main.py` plus `cd client && npm run dev`) and use the Playwright MCP tools against `http://localhost:3000`:
   - Desktop 1440x900: screenshot every route. Check active state moves correctly, the page title updates, and FilterBar sits flush under the top bar while scrolling.
   - Collapse the sidebar, reload: it must stay collapsed (persistence). Hover a collapsed icon: the label shows.
   - Mobile 390x844: hamburger opens the drawer, overlay click and Escape close it, navigating closes it. No horizontal page scroll (`document.documentElement.scrollWidth <= innerWidth`).
   - Switch language to Japanese: all sidebar labels and group names translate, and nothing overflows.
   - Check `browser_console_messages` for errors.
3. Fix anything you find, then re-check that screen.

If the environment has no browser or servers, say so in the summary instead of claiming visual verification.

## Summary for the user

Finish with a short report:

- Files created / modified (one line each, what changed)
- The nav groups and items as shipped
- Verification done (build result, which screens and viewports were checked) and anything not verified
- Any view-level oddities you noticed but deliberately left alone, so the user can decide
