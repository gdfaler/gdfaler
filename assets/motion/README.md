# Motion gallery

The six SVG posters are the editable artwork for the [profile](../../README.md). Each shows one feature as an illustration. The example appointment, model output and receipt are fictional. The receipt cannot initiate a payment.

The links live in the profile Markdown. Each poster has its own CSS loop, so all six can play independently. At 400 pixels per poster, pairs wrap into a single column on narrow screens. The header and activity chart each have a separate mobile composition.

To edit a poster, change the SVG directly. Keep the resting frame readable with animation disabled. Each file includes a title, a description and a reduced motion rule. There are no scripts, external fonts or remote image dependencies.

## Activity snapshot

The chart uses the [saved GitHub calendar](https://github.com/gdfaler/gdfaler/blob/f9cd10f58d829afa36102045f1f3c4606deeb865/calendar.json) for December 31, 2025 through December 30, 2026. Each bar stores its weekly contribution count in `data-total`. The two sizes share the same 53 weeks, including the partial weeks at each end. This preview keeps the chart fixed so the daily workflow can continue publishing the original profile.

## Check an edit

Run these commands from the repository root to refresh image version strings and check the links, artwork and weekly totals.

```sh
python3 scripts/profile_showcase.py --sync-only
python3 -m unittest discover -s tests
```
