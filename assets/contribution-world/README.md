# Contribution calendar

`calendar.json` is a real GitHub GraphQL snapshot for gdfaler (trailing year, one entry per day). The Activity scene of the header reads it; nothing else in this folder is drawn from it any more, and the standalone chart images were removed.

Reproduce the header from the snapshot without network access:

```sh
python3 scripts/profile_showcase.py --calendar assets/contribution-world/calendar.json
python3 -m unittest discover -s tests -v
```

Refresh the snapshot by hand (needs `GH_TOKEN` or `GITHUB_TOKEN`):

```sh
python3 scripts/contribution_world.py
python3 scripts/profile_showcase.py
```

## Live data

`.github/workflows/contribution-world.yml` does the same on GitHub: it fetches the calendar, renders the four header SVGs (`showcase-{dark,light}{,-mobile}.svg`) and publishes them with `calendar.json` to the `contribution-world` branch. It runs daily, when the generators, the app icons or the workflow change on `main`, and manually (a manual run uses the branch it is started from, so a branch can be published before it is merged). It never commits to `main`. The live README on `main` embeds the header from that branch (`https://raw.githubusercontent.com/gdfaler/gdfaler/contribution-world/showcase-*.svg`). The copies in `assets/showcase/showcase-*.svg` are the reproducible baseline built from the committed snapshot; tests keep them in sync with the generator. The preview README uses these local copies so the live animation stays unchanged.
