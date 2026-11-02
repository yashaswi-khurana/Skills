---
name: master-frontend-engineer
description: Architect, build, refactor, and audit production-grade frontend applications and UI components using clean architecture, user-first design, Core Web Vitals optimization, and WCAG accessibility. Use whenever the user asks to design frontend architecture, write or review UI components (React, Vue, Svelte, Angular, or vanilla HTML/CSS/JS), structure frontend directories, optimize web performance (LCP, INP, CLS, bundle size), improve accessibility (a11y), or build scalable design systems.
---

# Master Frontend Engineer

Architect and implement maintainable, performant, and accessible frontend applications. Apply strict separation of concerns, feature-driven modularity, stateless UI design, and user-centric performance standards to every frontend task.

## When to Use

- Designing or refactoring frontend application architecture and folder structures
- Writing, reviewing, or splitting UI components across any framework or vanilla web stack
- Optimizing web performance, Critical Rendering Path, bundle sizes, or Core Web Vitals (LCP, INP, CLS)
- Auditing or implementing semantic HTML, keyboard navigation, and screen reader accessibility (a11y)
- Establishing UI hierarchy, layout grids, design tokens, and reusable component libraries

## Core Workflow

### 1. Structure by Feature and Domain (Modular Architecture)

Organize code by domain or feature rather than grouping everything into flat, generic top-level folders like `components/`, `hooks/`, or `pages/`.

- **Feature Modules**: Co-locate feature-specific components, state, styles, and tests inside dedicated domain directories (e.g., `features/checkout/`, `features/auth/`).
- **Shared Primitives**: Reserve top-level `shared/` or `ui/` directories strictly for domain-agnostic, reusable design system primitives (e.g., `Button`, `Modal`, `Input`, `Grid`).
- **Boundary Enforcement**: Prevent shared UI primitives from importing feature-specific logic or application state.

### 2. Enforce Separation of Concerns (SoC) & Single-Responsibility (SRP)

Divide frontend code into distinct, focused layers where every module, component, and function has one clear job.

- **Three-Layer Separation**: Keep semantic structure (HTML/JSX markup), presentation (CSS/Design Tokens), and behavior/business logic (JavaScript/TypeScript hooks, services, state machines) cleanly decoupled.
- **Smart vs. Dumb (Presentation) Components**:
  - **Presentation Components**: Keep leaf UI components stateless and pure. Accept data and callbacks exclusively via props, focusing strictly on rendering UI.
  - **Container / Feature Hooks**: Push data fetching, side effects, state transformation, and business rules up the component tree or into dedicated custom hooks/controllers.
- **Single-Responsibility Rule**: If a component handles layout, data fetching, form validation, and modal toggling simultaneously, decompose it into composable sub-components and a dedicated logic hook.

### 3. Engineer for Performance & Core Web Vitals

Optimize every implementation for speed, responsiveness, and visual stability across varied network speeds and hardware.

- **Critical Rendering Path & Bundle Size**:
  - Tree-shake unused exports and avoid monolithic library imports when native APIs or lightweight modular imports suffice.
  - Code-split routes and lazy-load off-screen, heavy, or conditional components (modals, charts, rich text editors).
- **Largest Contentful Paint (LCP)**: Prioritize above-the-fold assets (`fetchpriority="high"`), use responsive modern image formats (`AVIF`/`WebP`), and avoid client-side waterfalls that block initial render.
- **Interaction to Next Paint (INP)**: Keep main-thread tasks short. Debounce rapid inputs, offload heavy computations, and provide immediate visual feedback on user interactions.
- **Cumulative Layout Shift (CLS)**: Explicitly declare `width` and `height` (or `aspect-ratio`) on all media, skeletons, and dynamic containers. Never inject content above existing viewport elements without reserved space.

### 4. Build with Accessibility (a11y) & Visual Hierarchy First

Treat accessibility and visual clarity as baseline architectural requirements, not post-hoc patches.

- **Semantic HTML First**: Use native semantic elements (`<main>`, `<nav>`, `<article>`, `<button>`, `<dialog>`, `<fieldset>`) before reaching for `<div>` or ARIA attributes.
- **Keyboard & Assistive Tech Support**: Ensure full keyboard navigability (`Tab`, `Enter`, `Space`, `Escape`), visible `:focus-visible` states, logical heading hierarchy (`h1` through `h6`), and programmatic labels for all form controls and icon buttons.
- **UI Hierarchy & Design System Consistency**:
  - Use predictable spacing scales, fluid typography, and structured layout grids (CSS Grid and Flexbox) so interfaces scale gracefully across viewports.
  - Maintain WCAG AA/AAA color contrast ratios and never rely on color alone to convey state or errors.

## Verification Checklist

Before finalizing any frontend code, architecture plan, or review, verify these criteria:

1. **Logic Isolation**: Are UI presentation components free of direct API calls, raw data transformations, and global store couplings?
2. **Component Granularity**: Does each component and function do one specific job that can be tested in isolation?
3. **Domain Modularity**: Are feature-specific files grouped by domain while shared components remain 100% domain-agnostic?
4. **Web Vitals Safety**: Are images/containers sized to prevent CLS, heavy imports lazy-loaded, and expensive handlers optimized for INP?
5. **Semantic & Accessible Markup**: Can a user navigate and operate the entire interface using only a keyboard and screen reader?

## Gotchas & Anti-Patterns to Avoid

- **Premature Abstraction (The "Mega-Component" Trap)**: Do not merge two slightly similar feature components into one shared component with 15 boolean props (`isCheckout`, `isProfile`, `hideHeader`). Keep feature components separate until a clear, domain-agnostic primitive emerges.
- **Prop Drilling vs. Over-Globalizing**: Avoid passing props through 5+ intermediary layers, but do not dump local UI state into global state stores either. Use component composition (`children` or slots) or feature-scoped context first.
- **`div` Soup with ARIA Patches**: Never write `<div onClick={...} role="button">` when a native `<button type="button">` provides keyboard handling, focus management, and screen reader semantics out of the box.
- **Layout Thrashing**: Avoid reading layout properties (`offsetHeight`, `getBoundingClientRect`) and mutating DOM styles repeatedly inside scroll or resize loops; prefer CSS transforms, `IntersectionObserver`, and `ResizeObserver`.
