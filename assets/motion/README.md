# Profile demos

The [profile](../../README.md) shows three Mac apps sharing a desktop. This is an animated illustration with sample readings. The film leader is original artwork. The desktop loop lasts 12 seconds. The compact version moves the sensor panel over the player to keep the text readable.

- [DynamicIsland](https://github.com/gdfaler/DynamicIsland/tree/cc9a9af93051c3e4142445df3709b1c6e211d416/assets) supplies the two embedded screenshots, `expanded-clock.png` and `expanded-timer.png`. The animation clips the images to the notch.
- [TorrentPlayer](https://github.com/gdfaler/TorrentPlayer/blob/a2fb90aff65547387cb52789538785cf2dd2b5d1/app/Sources/GlassControls.swift) supplies the control order. The gray segments show buffered video.
- [HWMonitor](https://github.com/gdfaler/HWMonitor/blob/70b3d257b3c1fc12b20b3da71f4fb99e7a5bafb7/Sources/App.swift#L166) supplies the menu layout, sensor labels and units.

Each expandable example links to the test that defines its behavior. The planner uses an English rendering of the test prompt. In the payment example the winning request is arbitrary. The cache example uses the small test model and its 32-token sequence. These animations run locally in the viewer without calling the apps or sending requests to the services.

The SVGs contain their own styles and artwork. Edit the corresponding variants together. For the desktop, keep both PNGs intact and adjust the surrounding SVG groups. For the examples, keep the light and dark versions in sync. The resting frame should make sense with reduced motion enabled.

From the repository root, refresh the image references and run the offline tests after an edit.

```sh
python3 scripts/profile_showcase.py --sync-only
python3 -m unittest discover -s tests
```
