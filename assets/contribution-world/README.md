# Contribution activity preview

The checked-in calendar is a real GitHub GraphQL snapshot for gdfaler. All four SVGs (desktop and mobile, dark and light) are generated from the same saved calendar; no demonstration data is used here.

The layout follows the profile showcase identity scene: the same slate/violet palette, grid, frame and typography, the same 900 px (desktop) and 420 px (mobile) widths, so type renders at the same size as in the header. On the left, the contribution total, a one-line subtitle and four facts computed only from the daily counts: active days, best day, longest streak, contributions in the last 30 days. On the right, one bar per calendar week, linear in that week's total (any activity stays visible, zero weeks are a flat tick), month labels under the baseline and the peak week called out. Bars grow in on a 16-second loop and stay fully visible for most of it; reduced motion shows the final state.

Reproduce without network access:

```sh
python3 scripts/contribution_world.py --input assets/contribution-world/calendar.json --output-dir assets/contribution-world
python3 scripts/profile_showcase.py --sync-only   # refresh README ?v= hashes
python3 -m unittest discover -s tests -v
```

To refresh from GitHub, set GH_TOKEN or GITHUB_TOKEN in your environment and omit `--input`.

This preview references the local snapshot so the existing image branch and default branch stay untouched. It does not update on a schedule. After the generator is merged into the default branch the workflow publishes the same four SVGs and `calendar.json` to the `contribution-world` branch (daily, and when the generator or workflow changes on `main`). Then switch the README image references to `https://raw.githubusercontent.com/gdfaler/gdfaler/contribution-world/world-{dark,light}{,-mobile}.svg` and remove this folder.
