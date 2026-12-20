# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Impelsa's own team only: technicians, project and support staff who install and
look after Casambi lighting networks for clients in Guatemala. Clients never use
the interface; what reaches them is the exported Excel report.

## Product Purpose
CASAMBI reads a client's Casambi lighting network from the cloud, shows it in a
tabbed interface, lets the team note what the cloud does not expose (button
programming, sensor modes, schedules, scene levels, floor plans), and exports a
client-ready Excel report. The home page summarises all networks at once and
doubles as a monitoring screen. Success means two things in equal measure: the
team can check a network's health and produce a correct report quickly, and the
monitoring screen surfaces real problems at a glance without crying wolf.

## Positioning
It combines Casambi's cloud data with Impelsa's own field annotations and a
locally kept history (temperature, power, light, occupancy) the cloud does not
retain, and it is deliberately careful about false alarms: units behind a dead
gateway, sleeping battery switches and phone gateways are not reported as faults.

## Operating Context
- One codebase, two deliveries: a macOS desktop app (Flask inside a WKWebView,
  minimum window 900×600) and a web version behind Cloudflare Access used by the
  team, including on iPad and phone.
- The home page may be left open as a monitoring screen; it refreshes itself
  every minute and marks what changed since the last reading.
- Work happens around client sites: reviewing networks, filling in annotations,
  placing units on floor plans, generating the Excel to hand over.
- Times are always Guatemala time.

## Capabilities and Constraints
- Interface, copy and sheet names are in Spanish (`lang="es"`).
- Strict CSP: no inline scripts or styles, no external scripts; charts are
  hand-drawn SVG. Static files are linked with `estatico()`.
- Two responsive breakpoints: 900 px (sidebar folds behind a menu, also reached by
  the desktop app at its minimum size) and 600 px (tables become stacked cards).
- Network page has 9 fixed tabs plus one per recorded measure (Temperatura,
  Potencia, Luz) and Ocupación where data exists.
- Only 8 of 46 networks are visible from the cloud at a time; most "offline" is a
  missing gateway, not a fault. Wording must reflect that.
- The Excel report's palette is centralised in `report.py` (`COLOR_*`).

## Brand Commitments
- The interface wears the Impelsa look (user decision, 2026-12-19, replacing
  the dark Casambi look of 2026-12-07): light and unloaded, drawn from
  impelsa.com and Impelsa's own Casambi catalogue (impelsa-casambi.netlify.app):
  warm off-white ground, Impelsa navy ink, sky blue accent, white rounded
  panels, Lexend Deca. Only the Impelsa logo appears; no Casambi logo or
  gradient in the interface.
- Voice: plain, precise Spanish; states uncertainty honestly ("Sin lectura",
  "Gateway o energía") rather than guessing a cause.

## Evidence on Hand
Real data from live client networks (46 networks, ~1,550 units). Reports and
annotations in `reportes/` and `data/` are client material and must never leave
the machine or appear in published examples.

## Product Principles
1. Never accuse healthy equipment: show what is known, label what is unknown.
2. Every reading carries its time; an old value must not look current.
3. The home screen and the Conectividad tab must never disagree.
4. Dense information stays scannable on a laptop, an iPad and a wall screen.
5. What the team types is as important as what the cloud sends, and both end up in the report.
