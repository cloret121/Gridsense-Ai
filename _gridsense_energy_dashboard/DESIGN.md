---
name: GridSense AI
colors:
  surface: '#f9f9ff'
  surface-dim: '#cfdaf2'
  surface-bright: '#f9f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f0f3ff'
  surface-container: '#e7eeff'
  surface-container-high: '#dee8ff'
  surface-container-highest: '#d8e3fb'
  on-surface: '#111c2d'
  on-surface-variant: '#3d4947'
  inverse-surface: '#263143'
  inverse-on-surface: '#ecf1ff'
  outline: '#6d7a77'
  outline-variant: '#bcc9c6'
  surface-tint: '#006a61'
  primary: '#00685f'
  on-primary: '#ffffff'
  primary-container: '#008378'
  on-primary-container: '#f4fffc'
  inverse-primary: '#6bd8cb'
  secondary: '#006398'
  on-secondary: '#ffffff'
  secondary-container: '#5bb8fe'
  on-secondary-container: '#00476e'
  tertiary: '#006947'
  on-tertiary: '#ffffff'
  tertiary-container: '#00855b'
  on-tertiary-container: '#f5fff6'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#89f5e7'
  primary-fixed-dim: '#6bd8cb'
  on-primary-fixed: '#00201d'
  on-primary-fixed-variant: '#005049'
  secondary-fixed: '#cce5ff'
  secondary-fixed-dim: '#93ccff'
  on-secondary-fixed: '#001d31'
  on-secondary-fixed-variant: '#004b73'
  tertiary-fixed: '#6ffbbe'
  tertiary-fixed-dim: '#4edea3'
  on-tertiary-fixed: '#002113'
  on-tertiary-fixed-variant: '#005236'
  background: '#f9f9ff'
  on-background: '#111c2d'
  surface-variant: '#d8e3fb'
typography:
  headline-xl:
    fontFamily: Inter
    fontSize: 36px
    fontWeight: '700'
    lineHeight: 44px
    letterSpacing: -0.025em
  headline-xl-mobile:
    fontFamily: Inter
    fontSize: 28px
    fontWeight: '700'
    lineHeight: 36px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 28px
    fontWeight: '600'
    lineHeight: 36px
    letterSpacing: -0.02em
  headline-lg-mobile:
    fontFamily: Inter
    fontSize: 22px
    fontWeight: '600'
    lineHeight: 30px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.015em
  headline-sm:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.01em
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  metric-display:
    fontFamily: JetBrains Mono
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  metric-unit:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
  label-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.02em
  label-sm:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: '500'
    lineHeight: 14px
    letterSpacing: 0.04em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1rem
  gutter-desktop: 1.5rem
  margin: 1rem
  margin-desktop: 2rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2rem
---

## Brand & Style

The design system embodies a high-precision, industrial-grade operational intelligence aesthetic tailored for energy engineers, facility directors, and grid operators. The visual ethos merges mission-critical reliability with modern analytical clarity. It evokes absolute operational control, predictive insight, and mathematical precision, eschewing superficial decoration in favor of high-density, legible telemetry visualization.

The design movement combines **Corporate Modern** with **Technical Industrial Minimalism**. Deep architectural slate navbars anchor the operational environment, framing an ultra-clean, high-contrast canvas engineered to display dense temporal data, live load curves, and real-time anomaly alerts without cognitive fatigue.

## Colors

The palette balances deep naval structure with sharp semantic telemetry indicators:

- **Primary (`#0D9488` / Teal):** Represents system intelligence, active optimization pathways, and baseline telemetry states. Secondary teal (`#14B8A6`) serves for interactive hover states and active toggle elements.
- **Secondary (`#0284C7` / Cobalt):** Used for grid demand telemetry, power factor tracking, and predictive forecasting baselines. Accent Sky Blue (`#38BDF8`) highlights interactive temporal scrubbers.
- **Tertiary (`#10B981` / Emerald):** Denotes renewable yield, solar generation, net carbon offset, and cost-saving metrics.
- **Warning & Critical Telemetry:** Amber (`#F59E0B`) flags peak demand thresholds, forecast deviations, and maintenance warnings. Coral Red (`#EF4444`) is reserved exclusively for critical grid anomalies, phase imbalances, and system trips.
- **Structural Navals & Dark Shell:** The sidebar and top-level navigation employ `#0B132B` (deep abyssal navy), `#1C2541` (slate navy surface), and `#1E293B` (active state container).
- **Canvas & Surfaces:** The primary app canvas uses an ultra-clean cool white (`#F8FAFC`), while cards and analytical modules utilize pure `#FFFFFF` bounded by crisp hairline structural borders (`#E2E8F0`).

## Typography

The typographic hierarchy implements a dual-family strategy:

1. **Structural Sans (Inter):** Guides page navigation, card headers, labels, and analytical narratives. It delivers maximum legibility with neutral, utilitarian precision.
2. **Telemetry Monospace (JetBrains Mono):** Mandated for all numerical data points, status codes, telemetry units (`kW`, `kWh`, `kVAR`, `PF`), error tolerances (`MAE`, `RMSE`), timestamps, and badge pills. All numeric presentation must enforce `font-feature-settings: "tnum" 1` to guarantee jitter-free live stream data re-rendering in analytical tables and chart callouts.

## Layout & Spacing

The layout operates on a 12-column fluid grid system pinned against a fixed dark slate collateral rail (collapsible between 64px icon-only and 260px expanded). 

- **Grid Adaptability:** Responsive breakpoints trigger at `640px` (sm), `1024px` (md), `1440px` (lg), and `1920px` (ultra-wide monitoring room viewports). Multi-metric cards span 3 columns on desktop, 6 on tablet, and 12 on mobile.
- **Rhythm & Density:** Standard dashboard views utilize a tight 8px base grid rhythm (`0.5rem` steps) to support dense operational overviews. Spacing around charts and high-frequency tables enforces strict vertical alignments to prevent scroll fatigue during extended shifts.

## Elevation & Depth

Visual hierarchy leverages crisp hairline boundaries complemented by restrained ambient diffusion:

- **Level 0 (App Canvas):** Flat `#F8FAFC` base surface with no elevation.
- **Level 1 (Card & Module Shells):** Pure `#FFFFFF` surface accompanied by a hairline `1px solid #E2E8F0` border and an ambient shadow: `box-shadow: 0 1px 3px 0 rgba(15, 23, 42, 0.05), 0 1px 2px -1px rgba(15, 23, 42, 0.05)`.
- **Level 2 (Hover States & Active Telemetry Panels):** Retains the border while deepening ambient projection: `box-shadow: 0 4px 6px -1px rgba(15, 23, 42, 0.07), 0 2px 4px -2px rgba(15, 23, 42, 0.05)`.
- **Level 3 (Modals, Overlays, and Diagnostics Drawers):** High-contrast border `1px solid #CBD5E1` with focused operational elevation: `box-shadow: 0 20px 25px -5px rgba(15, 23, 42, 0.1), 0 8px 10px -6px rgba(15, 23, 42, 0.08)`.
- **Level 4 (Telemetry Highlights & Real-Time Tooltips):** Surface `#0B132B` (deep dark slate) with an internal border `1px solid #334155` and zero outer blur, rendering razor-sharp chart inspection markers.

## Shapes

The design system mandates `roundedness: 1` (Soft: 0.25rem / 4px base radius) to enforce an industrial, technical visual vocabulary. Sharp, controlled corners convey stability and computational rigidity:

- **Metric Cards, Modals, Panels:** 4px radius (`0.25rem`). Larger compound data blocks never exceed 8px (`0.5rem`).
- **Interactive Controls (Buttons, Inputs, Toggles):** Strict 4px radius (`0.25rem`).
- **Status Pills and Badges:** Full-pill geometry (`9999px`) is applied strictly to categorical indicators (e.g., `SIMULATED`, `LIVE TELEMETRY`, `GRID ISLANDED`) to differentiate static state signals from interactive geometric surfaces.

## Components

### Buttons
- **Primary Action (Run Optimization, Dispatch Setpoints):** Solid `#0D9488` background, `#FFFFFF` text, 4px border-radius, weight 500. Hover state shifts to `#0F766E`. Active state: inset shadow.
- **Secondary (Export Telemetry, Time Range):** `#FFFFFF` background, `1px solid #E2E8F0` border, `#1E293B` text. Hover state: `#F1F5F9` background, `#0D9488` border.
- **Destructive (Emergency Curtailment, Disconnect):** `#EF4444` background, `#FFFFFF` text. Focus ring: `2px solid #FCA5A5`.

### Chips & Telemetry Status Badges
- **Simulated vs. Live Pills:** Pill-shaped (`9999px`), 10px uppercase `JetBrains Mono` with tracking `0.04em`.
  - *Live Telemetry:* Emerald background `#ECFDF5`, text `#065F46`, live pulsing dot (`#10B981`).
  - *Digital Twin / Simulated:* Cobalt background `#F0F9FF`, text `#0369A1`, static icon indicator.
  - *Peak Alert:* Amber background `#FFFBEB`, text `#92400E`.

### Cards & Analytical Panels
- White `#FFFFFF` core surface, hairline `#E2E8F0` border, 4px corner radius.
- Header partitions incorporate a light divider border (`#F1F5F9`) separating the panel title (Inter, 14px SemiBold) and action controls (e.g., resolution switchers) from chart viewports.
- Integrated metric callouts display big numeric figures in `JetBrains Mono` with trailing unit labels aligned to the numeric baseline.

### Data Tables
- Crisp, condensed tabular data presentation.
- Header: `#F8FAFC` background, 11px uppercase `Inter` SemiBold text, subtle bottom border `#CBD5E1`.
- Rows: 36px fixed height for high data density, alternating row highlight optional, hover row background `#F1F5F9`. All numerical columns right-aligned with `JetBrains Mono`.

### Inputs & Toggle Switches
- **Numeric & Filter Fields:** Pure white background, `1px solid #CBD5E1` border, `14px Inter` text with `12px JetBrains Mono` helper unit tags. Focus state: `1px solid #0D9488` with a 2px outer aura `#CCFBF1`.
- **Toggle Switches:** Segmented control track in `#0B132B` for dark navigation controls, or `#E2E8F0` for light cards. Active thumb transitions with crisp 150ms ease.

### Digital Twin Model Inspector
- Multi-phase energy busbars and inverter status cards featuring left-edge semantic status strips (3px solid `#10B981`, `#F59E0B`, or `#EF4444`) to provide instant peripheral identification of equipment status.