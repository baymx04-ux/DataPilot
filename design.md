# DataPilot — Product UI & UX Design Specification

**Document:** `design.md`  
**Product:** DataPilot  
**Tagline:** Upload your data. Ask questions. Get verified insights.  
**Status:** MVP design specification  
**Frontend:** React + Vite + TypeScript + Tailwind CSS  
**Primary visualization library:** Plotly.js

---

## 1. Product design objective

DataPilot is a practical data-analysis workspace for people who have CSV files but do not want to write Python or SQL. The interface should make it easy to understand a dataset, ask a question, inspect the result, and see whether important numbers were independently verified.

The product must feel like a thoughtfully designed analytics tool—not a generic AI chatbot, AI landing-page template, or experimental developer demo.

### Design principles

1. **Data first:** datasets, tables, charts and findings receive more visual space than the conversation.
2. **Quiet confidence:** restrained colours, clear typography, precise spacing and minimal decoration.
3. **Explain the work:** show what DataPilot analysed and how it reached a result without overwhelming the user.
4. **Trust is visible:** verification status, assumptions, data limitations and execution errors must be understandable.
5. **Useful density:** show enough information to support analysis, but avoid cramped dashboards.
6. **Progressive disclosure:** advanced details are available when needed; they do not dominate the default view.
7. **Real product behaviour:** every visible button, menu, tab and filter must work or be clearly disabled.
8. **Responsive by design:** the application must remain usable on laptop, tablet and mobile widths.

---

## 2. Visual direction

### Overall feel

Use a light-first, editorial analytics interface with the restraint of professional business software. The visual language should be closer to a carefully crafted reporting/workspace product than a promotional AI website.

- Warm, very light neutral page background.
- White content surfaces.
- Charcoal primary text.
- Muted grey secondary text.
- One restrained teal/blue accent for primary actions and selected states.
- Thin neutral borders instead of heavy shadows.
- Small, consistent corner radii.
- Compact navigation and clear page hierarchy.
- Charts and data tables should look like first-class product features.

### Avoid these patterns

Do not use:
- Purple-to-pink gradients or neon AI gradients.
- Glowing blobs, floating orbs, abstract AI brains or robot illustrations.
- Glassmorphism as the main visual treatment.
- Excessive blur, glow, shadows or decorative background shapes.
- Huge rounded cards for every piece of content.
- Oversized hero sections inside the authenticated application.
- Random emoji as icons.
- Excessive pill badges.
- Fake terminal/code windows as decoration.
- Chat bubbles that make the interface look like a messaging clone.
- Fake metrics, fake customer logos, fake testimonials or fabricated activity.
- Large empty spaces that push useful data below the fold.

Use illustration only when it serves a real empty state or onboarding explanation. Prefer simple line icons and meaningful product UI.

---

## 3. Design tokens

Create tokens as CSS variables and map them to Tailwind utilities. Do not scatter arbitrary colour values throughout components.

The values below are the initial visual direction. Keep them centralized so they can be tuned after the first implementation.

### Colour palette

| Token | Value | Usage |
|---|---|---|
| `--color-canvas` | `#F6F7F8` | Main application background |
| `--color-surface` | `#FFFFFF` | Cards, panels, menus |
| `--color-surface-muted` | `#F1F3F4` | Secondary surfaces, table header |
| `--color-border` | `#E3E7E9` | Standard borders and dividers |
| `--color-border-strong` | `#D1D8DC` | Focused or emphasized boundaries |
| `--color-text` | `#172126` | Primary text |
| `--color-text-secondary` | `#59666D` | Secondary text |
| `--color-text-muted` | `#7B878D` | Hints, timestamps, metadata |
| `--color-primary` | `#167D78` | Primary action, selected navigation |
| `--color-primary-hover` | `#116A66` | Primary hover |
| `--color-primary-soft` | `#E7F3F1` | Selected and subtle accent backgrounds |
| `--color-success` | `#237A52` | Verified/success states |
| `--color-success-soft` | `#EAF5EE` | Success background |
| `--color-warning` | `#A66A16` | Warnings and assumptions |
| `--color-warning-soft` | `#FBF2E3` | Warning background |
| `--color-danger` | `#B54747` | Errors and destructive actions |
| `--color-danger-soft` | `#FBECEC` | Error background |
| `--color-info` | `#356D9A` | Informational status |
| `--color-info-soft` | `#EAF2F8` | Informational background |

Do not communicate status using colour alone. Include a label and, where useful, an icon.

### Typography

Use a clean sans-serif family such as **Inter** or **Geist Sans** for interface text. Use **Geist Mono** or a system monospace stack for numeric identifiers, code snippets and technical metadata.

Suggested scale:
- Page title: 24–28px, semibold.
- Section heading: 16–18px, semibold.
- Panel heading: 14–16px, semibold.
- Body: 14px, regular.
- Supporting text: 12–13px.
- Table data: 13px.
- Numeric data: tabular numerals enabled.
- Avoid using very light font weights for important text.

Use sentence case for headings and buttons. Avoid unnecessary all-caps labels.

### Spacing and shape

Use a consistent 4px spacing base:
- 4px: tight icon/text gap.
- 8px: compact controls.
- 12px: small component spacing.
- 16px: standard component padding.
- 20–24px: panel spacing.
- 28–32px: section separation.

Suggested radii:
- Small controls: 6px.
- Inputs and standard panels: 8px.
- Larger modal/dialog: 10–12px.
- Avoid very rounded 24–32px cards.

Borders should define structure. Use shadows sparingly, mainly for menus, popovers and dialogs.

### Iconography

Use Lucide icons consistently. Use 16px icons in controls and 18–20px icons in navigation. Icons must be paired with labels where the meaning is not obvious. Do not mix icon libraries.

---

## 4. Application layout

### Desktop shell

Use a compact left sidebar, a top header and a scrollable main workspace.

**Sidebar**
- Width: approximately 232px when expanded.
- Optional collapsed width: approximately 64px.
- Product wordmark: DataPilot, with a simple geometric mark if needed.
- Main navigation:
  - Overview
  - Datasets
  - Analysis history
- Bottom navigation:
  - Settings
  - Help / documentation
  - User account menu
- Clearly show the active navigation item.
- Do not add navigation items for features that are not implemented.

**Top header**
- Breadcrumb or current page title.
- Contextual actions such as `Upload CSV` or `New analysis`.
- User menu.
- Keep the header visually quiet and compact.
- Do not add a fake global AI search box.

**Main content**
- Maximum comfortable content width: approximately 1440px.
- Use a consistent horizontal gutter (24–32px desktop).
- Keep related content in a clear grid.
- Avoid placing every section inside a separate card.

### Responsive behaviour

- At tablet widths, collapse the sidebar to an icon rail or drawer.
- At mobile widths, use a compact top bar and a navigation drawer.
- Stack dashboard columns vertically.
- Make tables horizontally scrollable or provide a deliberate compact alternative.
- Keep upload, ask-question and primary actions easy to reach.
- Never let the analysis panel become too narrow to read.

---

## 5. Main screens

### 5.1 Overview dashboard

**Purpose:** Give users a useful starting point and quick access to datasets and recent work.

Suggested structure:

1. Page heading: `Overview`
2. Short supporting line: `Your datasets and recent analysis in one place.`
3. Primary action: `Upload CSV`
4. A compact summary row:
   - Datasets
   - Analyses run
   - Recent activity
5. Recent datasets table/list:
   - Dataset name
   - Rows
   - Columns
   - Uploaded date
   - Last analysed
   - Row action menu
6. Recent analysis list:
   - Question or analysis title
   - Dataset
   - Date
   - Status
7. Helpful empty state for a new account.

Do not create vanity metrics or pretend to show live usage statistics. If a value is not available from the backend, omit it or show a truthful empty state.

**New-user empty state**
- Clear heading: `Start with a CSV file`
- One sentence explaining the next step.
- Primary button: `Upload a CSV`
- Optional small note with supported format and file-size limit, sourced from backend configuration.
- No cartoon robot or decorative AI illustration.

### 5.2 Dataset upload

Support drag-and-drop and a standard file picker.

Include:
- Drop zone with clear border and upload icon.
- Accepted format: CSV only for MVP.
- Maximum file size from backend configuration.
- Browse button.
- Upload progress.
- Validation state.
- Clear error messages for invalid file, unsupported encoding, oversized file, malformed CSV or server failure.

After successful upload, route the user to the dataset detail page.

Do not claim an upload succeeded until the backend confirms it.

### 5.3 Dataset detail and profile

**Purpose:** Help users understand what is in their CSV before asking questions.

Header:
- Dataset name.
- File metadata (upload date, size, row and column count).
- Actions: `Ask a question`, `Rename` if supported, `Delete`.

Content sections or tabs:
- **Overview:** row count, column count, missing values, duplicate rows, detected data types.
- **Data preview:** bounded, paginated table of rows.
- **Columns:** column name, inferred type, missing count, unique count and sample values where available.

Important:
- Clearly distinguish inferred types from confirmed types.
- Do not label a column as a date unless parsing checks support it.
- Escape displayed cell content. Never render HTML from CSV cells.
- Do not load the entire dataset into the browser.
- Long values should truncate with a way to inspect the full value.
- Provide loading, empty and error states.

### 5.4 Analysis workspace

This is the signature screen of DataPilot. It should feel like a data workspace with a conversation attached—not a chatbot with a chart pasted below it.

**Recommended desktop composition**
- Main area: results, tables and charts.
- Secondary area: conversation and question composer.
- Dataset context visible near the top.
- A collapsible details section for assumptions, execution and verification.

Possible layout:
- Header row: dataset name, dataset switcher if supported, `New analysis`.
- Main results canvas: latest answer, key findings, table and chart.
- Side panel: conversation thread and question composer.
- On narrower screens, stack the conversation below the result or make it a toggleable panel.

**Question composer**
- Multi-line input.
- Placeholder: `Ask a question about this dataset...`
- Send button.
- Keyboard shortcut hint only if implemented.
- Disable send while a request is being submitted.
- Preserve the user's draft if a request fails.

**Conversation**
- Use restrained message styling.
- User questions should be easy to distinguish.
- Assistant responses should read like concise analytical reports, not overly chatty messages.
- Do not use a large avatar on every message.
- Keep previous questions and answers readable.
- Show timestamps subtly.

**Answer structure**
Where applicable, an answer can contain:
1. Direct answer or short finding.
2. Important result values.
3. Table or chart.
4. Short explanation of method.
5. Assumptions or limitations.
6. Verification status.

Do not force all six sections into every answer. Only show sections supported by the actual analysis.

### 5.5 Analysis execution states

The agent has controlled stages. Present progress in human language rather than exposing internal implementation jargon.

Suggested progress labels:
- Understanding your question
- Checking the dataset
- Preparing the analysis
- Running the calculation
- Checking the result
- Preparing your answer

Use a compact stepper or inline progress panel. Avoid a fake animated terminal, endless typing indicator or fabricated percentage.

When the analysis fails:
- State what failed in plain language.
- Preserve the original question.
- Offer a retry only when retry is safe and supported.
- Do not display stack traces to ordinary users.
- Provide technical details in a collapsible diagnostic area for development builds only.

### 5.6 Results and visualizations

Charts should be readable and useful, not decorative.

- Use Plotly.js.
- Give charts descriptive titles and axis labels.
- Use consistent number formatting.
- Use a restrained categorical palette with sufficient contrast.
- Avoid 3D charts, unnecessary gradients and excessive animation.
- Include hover tooltips where they add value.
- Provide a table alongside or below charts when the underlying values matter.
- Handle long category labels and large datasets gracefully.
- Make charts responsive to container width.
- Do not generate a chart when the result is unsuitable for visualization.

Supported MVP chart types may include bar, line, scatter and pie charts when appropriate. Do not show a chart-type selector unless it is implemented.

### 5.7 Verification and method details

Verification is a core trust feature and must be visible without overwhelming the result.

Use these statuses exactly as applicable:
- **Verified:** an independent calculation was performed and matched within the defined tolerance.
- **Mismatch:** the independent calculation did not match.
- **Unverified:** no independent verification was completed.
- **Not applicable:** the result is not eligible for the available verification method.
- **Verification error:** the verification process itself failed.

Never show a green verified state simply because code executed successfully.

A compact verification summary can show:
- Status label and icon.
- What was checked.
- Whether the independent result matched.
- A short explanation.

Provide a `How this was calculated` or `View method` disclosure for:
- Analysis steps.
- Assumptions.
- Columns used.
- Filters applied.
- Verification details.
- Limitations.

Do not expose raw generated code to ordinary users by default. If a technical/code view is added, make it an explicit advanced disclosure and sanitize all content.

### 5.8 Analysis history

Show past analysis runs with:
- Question or title.
- Dataset.
- Date/time.
- Status.
- Open action.

Provide useful empty, loading and error states. Search or filters are optional and should only appear if implemented.

### 5.9 Settings

Keep MVP settings minimal:
- Profile/account details.
- Sign out.
- Any implemented preferences.
- Help and privacy information.

Do not add billing, team management, API key management or integrations unless those features are approved and implemented.

---

## 6. Reusable component inventory

Build reusable components rather than styling every page independently.

Suggested components:
- `AppShell`
- `Sidebar`
- `MobileNavigation`
- `TopBar`
- `PageHeader`
- `Button`
- `IconButton`
- `TextInput`
- `Textarea`
- `Select`
- `DropdownMenu`
- `Dialog`
- `Tooltip`
- `Tabs`
- `DataTable`
- `Pagination`
- `StatusBadge`
- `EmptyState`
- `ErrorState`
- `Skeleton`
- `FileDropzone`
- `DatasetSummary`
- `ColumnProfileTable`
- `ConversationThread`
- `QuestionComposer`
- `AnalysisProgress`
- `AnalysisAnswer`
- `ResultTable`
- `ChartPanel`
- `VerificationSummary`
- `MethodDetails`

Use semantic HTML and accessible primitives. If a component library is adopted, follow its conventions instead of recreating every primitive.

---

## 7. Interaction and motion

Motion should communicate state changes, not decorate the product.

- Use short transitions, generally 120–180ms.
- Use subtle hover and focus states.
- Animate drawers, menus and dialogs only where useful.
- Respect `prefers-reduced-motion`.
- Do not animate chart values unnecessarily.
- Do not make the interface continuously pulse or glow.
- Ensure loading states do not cause large layout shifts.

Every interactive element needs:
- Default state.
- Hover state.
- Keyboard focus state.
- Disabled state where relevant.
- Loading state where relevant.
- Error or success feedback where appropriate.

Use keyboard-accessible controls and visible focus indicators. Aim for WCAG 2.2 AA contrast and accessible form labels. Interactive targets should be comfortable to use, especially on touch screens.

---

## 8. Data presentation rules

DataPilot is a data product, so information design matters as much as visual styling.

- Align numeric columns consistently.
- Use tabular numerals for metrics.
- Right-align numeric values where appropriate.
- Format dates and large numbers consistently.
- Do not silently round values that could change interpretation.
- Show units and currency where known.
- Distinguish zero, missing, null and unavailable values.
- Use `—` only for genuinely unavailable values, not to hide errors.
- Make sorting and pagination state clear.
- Preserve column names from the source dataset unless the user-facing display needs a safe label.
- Never invent row counts, metrics, chart data or verification results.

---

## 9. Frontend implementation constraints

Approved frontend direction:
- React
- Vite
- TypeScript
- Tailwind CSS
- React Router
- Plotly.js
- Lucide icons

Implementation rules:
1. Keep design tokens centralized in CSS variables and Tailwind theme configuration.
2. Use TypeScript types for API responses and component props.
3. Keep API calls in service modules, not scattered through components.
4. Build shared layout and primitive components before duplicating page markup.
5. Keep page components focused on composition.
6. Use realistic fixtures only in development/demo mode and label them as sample data.
7. Do not hard-code fake backend success states.
8. Include loading, empty, error and success states for data-driven screens.
9. Keep table rendering bounded and performant.
10. Use the existing backend API contract; do not invent endpoints.
11. Do not add a new UI framework or component library without checking the existing project and asking if the change is significant.
12. Do not add charts that are not backed by actual result data.

---

## 10. Responsive acceptance criteria

Test at minimum:
- 1440px desktop.
- 1280px laptop.
- 1024px tablet landscape.
- 768px tablet portrait.
- 375px mobile.

Acceptance criteria:
- No horizontal page overflow.
- Sidebar transforms appropriately.
- Main actions remain reachable.
- Tables remain usable.
- Charts resize correctly.
- Dialogs fit within the viewport.
- Text does not overlap controls.
- The question composer remains usable on mobile.
- Keyboard navigation remains functional.

---

## 11. Accessibility checklist

- Semantic landmarks and heading hierarchy.
- Labels for all form controls.
- Keyboard-accessible navigation, menus, dialogs and tabs.
- Visible focus indicators.
- Sufficient colour contrast.
- Status is not communicated by colour alone.
- Meaningful accessible names for icon-only buttons.
- Error messages associated with their inputs.
- Focus management for dialogs and drawers.
- Reduced-motion support.
- Tables use appropriate header semantics.
- Charts have a text summary or accessible data alternative.

---

## 12. Definition of done for the UI

A screen is not complete just because it looks good in one screenshot.

Before marking a screen complete:
- Check the actual running application.
- Verify all controls and navigation.
- Test loading, empty, error and populated states.
- Test responsive breakpoints.
- Check keyboard interaction.
- Check text and chart readability.
- Confirm displayed values come from API data or clearly labelled fixtures.
- Remove placeholder buttons and fake content.
- Check browser console for errors.
- Ensure the design remains consistent with this document.

---

## 13. Instructions for coding agents

Before implementing frontend work:

1. Read `AGENTS.md`, `IMPLEMENTATION_PLAN.md` and this `design.md`.
2. Inspect the existing frontend and identify its current state.
3. Do not replace working project structure without a reason.
4. Implement one coherent screen or interaction at a time.
5. Use the design tokens and reusable components.
6. Prioritize the dataset workflow and analysis workspace over marketing pages.
7. Do not add unapproved features.
8. Do not use generic AI-dashboard templates or decorative AI imagery.
9. Use real API contracts; if the backend is not ready, use clearly labelled fixtures behind a development-only data layer.
10. Run the frontend checks and test the screen at desktop and mobile widths.
11. Report what was actually implemented and tested.

### Suggested implementation order

1. App shell, sidebar, top bar and design tokens.
2. Overview dashboard and upload entry point.
3. CSV upload flow and its states.
4. Dataset detail, profile and paginated preview.
5. Analysis workspace layout.
6. Question composer and conversation history.
7. Analysis progress and error states.
8. Results table and Plotly chart panel.
9. Verification summary and method disclosure.
10. Analysis history and minimal settings.
11. Responsive and accessibility pass.

### Final design test

Ask this before shipping each screen:

> Does this look and behave like a credible data-analysis product that a small-business owner or researcher could use every day, or does it look like a generic AI-generated SaaS template?

If it looks generic, simplify it, remove decorative elements, improve hierarchy and give the actual data more space.
