# Overview

Home Assistant custom integration for MHI air-to-water heat pumps with an RC-HY40 controller (a rebadged NIBE SMO 40)
and a MODBUS40M accessory. Read-only (phase 1). Raw registers arrive over MQTT (from an external poller) or Modbus TCP.

# Critical rules

- **Never commit secrets** or anything from a real installation (IPs, hostnames, MQTT topics, broker names, serials).
  Examples use `heatpump/modbus` and `192.0.2.x`.
- **Never write a register** to the heat pump: not from the integration, tools, scripts or tests.
- Do not commit the vendor parameter list PDF.
- Prove that each change is valid by testing it
- When deciding to add comment - be brief

# Layout

- `custom_components/mhi_heatpump/api/`: no Home Assistant imports (register map, decoder, block plan, transports).
- `card/`: TypeScript + Lit card, built into `custom_components/mhi_heatpump/www/` (bundle is committed).
- `bridges/routeros/`: reference MQTT poller for RouterOS; `tools/probe_blocks.py`: block discovery (read-only).

# Other conventions

## Markdown Formatting & Line Wrapping

- **Target Line Length:** Write fuller, longer lines aiming for up to ~140 characters before wrapping. Avoid premature line breaks around 80 characters. This 140-character target is a soft guideline, not a strict hard limit.
- **Semantic Line Breaks:** When wrapping prose, place newlines after punctuation marks (`.`, `,`, `;`, `:`, `—`) or natural clause boundaries rather than breaking mid-phrase.
- **Unbroken Elements:** Allow lines containing long URLs, inline code, file paths, or markdown tables to exceed 140 characters rather than breaking their syntax.
