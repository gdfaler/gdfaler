# Profile showcase

Original SVG artwork for this profile. The composition takes inspiration from [guilyx's profile](https://github.com/guilyx): an identity screen followed by engineering scenes, with a compact navigation row. No artwork, animation frames, source code or biographical copy from that profile is reused.

## Seven scenes

| Start | Scene | What the animation shows |
| ---: | --- | --- |
| 0 s | Egor | The identity card introduces native apps, systems, backend services and AI. |
| 6 s | [Burmalstu](https://github.com/akkne/dobrobmstu/pull/49) | A C4 container diagram follows a library query from the API Gateway through AI Call and AI Context to Elasticsearch. A purple magnifier follows the request. The index scan sends a green record back along the same route. Only the catalog route is shown. |
| 14 s | [HWMonitor](https://github.com/gdfaler/HWMonitor) | Each of the four signals draws its own waveform. The chip responds after the last trace reaches it. The shapes are illustrative. |
| 19 s | [TorrentPlayer](https://github.com/gdfaler/TorrentPlayer) | Pieces arrive out of order. Playback starts when the missing piece closes the gap, and the buffer keeps filling while the playhead moves. |
| 24 s | [DynamicIsland](https://github.com/gdfaler/DynamicIsland) | Playback starts, a countdown finishes and headphones connect inside the expanding notch. Each mode uses the same 4.1-second sequence. |
| 36.8 s | [GDF AI](https://github.com/gdfaler/gdf_ai) | Each row shows the tokens visible to one prediction in a causal transformer. Each predicted token moves to the end of the next row as the visible prefix grows. |
| 43.8 s | GitHub activity | One bar per calendar week, with the peak week and summary statistics computed from the saved contribution counts. |

The 49.8-second loop uses a shared timeline in [profile_showcase.py](../../scripts/profile_showcase.py). Each project uses keyframes in seconds relative to the start of its scene. The reduced-motion layout shows the complete identity screen immediately.

The diagrams illustrate capabilities without publishing live telemetry. See [app icon sources](../apps/README.md) for the artwork used in the identity card.

## Local build

Rebuild all variants with Python's standard library from the repository root.

```sh
python3 scripts/profile_showcase.py
python3 -m unittest discover -s tests -v
```

Desktop and mobile each have light and dark variants. Every header is self-contained and includes an accessible description. The project links also appear below the image.

[contribution_world.py](../../scripts/contribution_world.py) fetches and validates the calendar. The renderer accepts a saved file through `--calendar` and defaults to `assets/contribution-world/calendar.json`.

## Preview and publication

This branch embeds its own four `assets/showcase/showcase-*.svg` files in [the README](../../README.md) so that reviewers can see the new animation without changing the live profile. The chart uses the [saved calendar](../contribution-world/calendar.json) and shows its date range.

The live profile on `main` embeds the four headers from `contribution-world`. To promote this preview while keeping the daily refresh, restore the five header URLs from the live README before merging. Keep the new alternative text and the project links. The existing workflow renders the new generator on a push to `main`.

The generator updates content hashes in local image URLs to avoid stale GitHub previews. Run `python3 scripts/profile_showcase.py --sync-only` to refresh just those hashes. Tests verify both the files and their versioned references.
