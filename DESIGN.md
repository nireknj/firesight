# FireSight Design System

## Mode & Physical Scene
- **Mode:** Operate (high-trust operational command interface).
- **Physical Scene:** Dehradun Forest Fire Control Room during peak pre-monsoon fire season. Operators work across long shifts under low-glare ambient lighting, needing immediate spatial situational awareness, zero-ambiguity severity states, and crisp tabular legibility.

## Color Tokens
- **Canvas Ground:** `#0E1315` (Deep Alpine Slate)
- **Elevated Surface:** `#151C1F` (Slate Panel)
- **Interactive / Inset Surface:** `#1C2529` (Control Well)
- **Hairline Border:** `#263238` (Subtle Slate Rule)
- **Primary Text:** `#F1F5F6`
- **Secondary Text:** `#9AAAB2`
- **Muted / Metadata Text:** `#687982`
- **Signal Ember (Primary Action / Active Fire):** `#E85D26` (Hover: `#F26D38`)
- **Critical / Crown Fire:** `#E5484D`
- **Elevated / Warning:** `#F5A623`
- **Nominal / Contained:** `#2EB872`
- **Atmospheric / Wind:** `#38BDF8`

## Typography
- **UI & Headings:** `Public Sans` (400, 500, 600, 700), tight fixed rem scale, no fluid clamp headings, no display-font decoration.
- **Telemetry & Coordinates:** `JetBrains Mono` (400, 500, 600) with `font-variant-numeric: tabular-nums zero` strictly for coordinates, timestamps, metrics, and equations.

## Layout & Component Discipline
- **Shell:** Fixed 232px left navigation rail (collapses to top bar on mobile) + full-height main workspace.
- **Elevation:** 1px hairline borders (`#263238`) without heavy drop shadows; modals/overlays use `#151C1F` with `1px solid #33434A` and soft offset shadow.
- **No AI-Slop Patterns:** No stacked 3-bar headers, no repetitive 4-card icon+number grids, no eyebrow/kicker labels above headings, no emoji icons in maps, no gradient text, and no unmotivated motion.
