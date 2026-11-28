# Profile showcase

Original SVG artwork for this profile. The composition takes inspiration from [guilyx's profile](https://github.com/guilyx): an identity screen followed by engineering scenes, with a compact navigation row. No artwork, animation frames, source code or biographical copy from that profile is reused.

The five scenes show:

1. Egor / gdfaler, CS student at BMSTU, native apps and technical interests.
2. DynamicIsland: an original schematic of notch-based music controls and timers.
3. HWMonitor: a capability diagram for temperatures, power, processes and frequency.
4. TorrentPlayer: a schematic of BitTorrent pieces, buffering and playback, labelled as an early MVP.
5. Activity: one bar per calendar week from the saved GitHub contribution calendar (`assets/contribution-world/calendar.json`), with the total, active days, best day and streak computed only from the daily counts.

Motion is coordinated across the 34.8-second cycle (6s identity, 12.8s DynamicIsland, 5s HWMonitor, 5s TorrentPlayer, 6s Activity; scenes crossfade over 0.7s; defined by `SCENE_LENGTHS` in the generator):

- Identity: name reveal, staggered facts, traced laptop outline, full-screen glass shading and a broad clipped diagonal reflection and app icon entrances.
- DynamicIsland: equal 4.1-second slots for music, timer and alert modes. Each mode stays fully visible for 1.3 seconds, with the same reveal/fade timing; the island takes 1 second to expand and 1 second to contract. Content fades in only after expansion and fades out before contraction.
- HWMonitor: packets follow the diagram connections into the app, with polling highlights and a processor pulse.
- TorrentPlayer: incoming pieces, a shifting buffer, outgoing packets and moving schematic video frames.
- Activity: the weekly bars grow in as the scene appears, then the peak week is labelled.

The reduced-motion layout disables all active animation and shows the complete identity immediately.

The project diagrams illustrate actual project capabilities. They contain no live telemetry, fabricated GitHub statistics, temperature samples, transfer rates or media metadata. The app icons come from the applications' own sources; see [app icon sources](../apps/README.md).

Rebuild deterministically with Python's standard library:

```sh
python3 scripts/profile_showcase.py
python3 -m unittest discover -s tests -v
```

The showcase has light/dark variants, separate mobile layouts, accessible descriptions and a reduced-motion fallback showing the identity screen. The project links also appear as plain text under the image. Assets are self-contained: no JavaScript, remote fonts, third-party widgets or external SVG resources. No background refresh is needed or promised for these authored illustrations.

The Activity scene uses the showcase's own frame, palette and widths. Its data model and helpers live in `scripts/contribution_world.py`, which also fetches the calendar; the generator reads a saved calendar (`--calendar`, default `assets/contribution-world/calendar.json`). The publishing workflow renders the header from a fresh calendar and writes it to the `contribution-world` image branch; see `assets/contribution-world/README.md`.

The README embeds the four header files from the `contribution-world` branch, where the workflow refreshes them daily. The link badges are static and still embedded from this folder with content-version queries so a changed image does not reuse a previous cached copy. Running `python3 scripts/profile_showcase.py` regenerates the showcase and refreshes those queries automatically (`--sync-only` refreshes them alone); a test fails if any are stale.
