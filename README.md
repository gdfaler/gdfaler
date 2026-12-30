I'm **Egor**. I study computer science at BMSTU and write apps for my Mac.

<picture>
  <source media="(max-width: 680px)" srcset="assets/motion/mac-small.svg?v=1bb8ce6e26e5">
  <img width="820" src="assets/motion/mac.svg?v=3d5dfe8faafb" alt="TorrentPlayer plays a film countdown, DynamicIsland starts a timer in the notch and HWMonitor shows the chip temperature in the menu bar.">
</picture>

- [TorrentPlayer](https://github.com/gdfaler/TorrentPlayer) plays a video while the torrent is still downloading. The player uses AppKit, mpv and libtorrent.
- [DynamicIsland](https://github.com/gdfaler/DynamicIsland) puts a timer, playback controls and Codex activity around the MacBook camera.
- [HWMonitor](https://github.com/gdfaler/HWMonitor) shows what's heating up the chip and can lower the priority of background processes.
- [ClipShot](https://github.com/gdfaler/ClipShot) copies a screenshot to the clipboard with a keyboard shortcut.

### Team projects

**[Burmalstu](https://github.com/akkne/dobrobmstu)** is our student portal. I built the assistant's backend and deployed its language model on our server. Students can ask when their next class starts, [look up a book](https://github.com/akkne/dobrobmstu/pull/49) or [add an event](https://github.com/akkne/dobrobmstu/pull/50). I also worked on [service recovery](https://github.com/akkne/dobrobmstu/pull/25) and the [news editor](https://github.com/akkne/dobrobmstu/pull/29).

<details>
<summary>Adding a workout to the calendar</summary>

<a href="https://github.com/akkne/dobrobmstu/blob/009814c8e47c20b1a2e9df24eddc41c040eb4f25/frontend/lks/tests/assistant-planning.spec.ts#L47"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/motion/planner-dark.svg?v=a8f62f341596">
  <img width="420" src="assets/motion/planner.svg?v=f34cbaa96bd9" alt="The assistant sends a workout request to Planner. The student confirms the event for tomorrow at 6 pm.">
</picture></a>

[Planner test](https://github.com/akkne/dobrobmstu/blob/009814c8e47c20b1a2e9df24eddc41c040eb4f25/frontend/lks/tests/assistant-planning.spec.ts#L47)

</details>

**[VPOTOKE](https://github.com/AndrewStrizhevskiy/vpotoke-case3-tips)** lets guests leave a tip by scanning their receipt. I wrote the [FastAPI endpoints](https://github.com/AndrewStrizhevskiy/vpotoke-case3-tips/commit/5c1ead8852817d0f6f7e4874e97eccf38c278879) and the [PostgreSQL storage layer](https://github.com/AndrewStrizhevskiy/vpotoke-case3-tips/commit/bc2c7643a71ed03347fd9ca6dc55f083a90b837c).

<details>
<summary>What happens when 12 requests hit the same QR code?</summary>

<a href="https://github.com/AndrewStrizhevskiy/vpotoke-case3-tips/blob/843a00961d5c792f95b1c58b54c281091d301133/tests/test_http.py#L327"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/motion/parallel-dark.svg?v=662c0a3df003">
  <img width="420" src="assets/motion/parallel.svg?v=3709cb61f762" alt="One request creates a payment. The other eleven get HTTP 409. The database contains one payment.">
</picture></a>

[Concurrency test](https://github.com/AndrewStrizhevskiy/vpotoke-case3-tips/blob/843a00961d5c792f95b1c58b54c281091d301133/tests/test_http.py#L327)

</details>

**[Detective Board](https://github.com/AndrewStrizhevskiy/detective-board)** maps connections between clues. I [sped up rendering](https://github.com/AndrewStrizhevskiy/detective-board/pull/30) on large boards and [tested whether it could identify the culprit](https://github.com/AndrewStrizhevskiy/detective-board/pull/34) in Sherlock Holmes stories.

### Side projects

I built [GDF AI](https://github.com/gdfaler/gdf_ai), a four-layer transformer in PyTorch, to learn how text generation works. On the tiny dialogue dataset in the repo, it mostly memorizes the answers.

<details>
<summary>Checking the KV cache against a full forward pass</summary>

<a href="https://github.com/gdfaler/gdf_ai/blob/074e3e434a7a67d323d80699421dd7a8eb10e4a8/tests/test_model.py#L26"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/motion/cache-dark.svg?v=8e5004c7d9ce">
  <img width="420" src="assets/motion/cache.svg?v=80aec0663e17" alt="A 32-token forward pass and a cached run starting with 10 tokens agree within the test tolerance.">
</picture></a>

[Model test](https://github.com/gdfaler/gdf_ai/blob/074e3e434a7a67d323d80699421dd7a8eb10e4a8/tests/test_model.py#L26)

</details>

I've also made a [voxel world in OpenGL](https://github.com/gdfaler/MineAndCraft), a [terminal-style survival game](https://github.com/gdfaler/FiveNightOnYourOwn) and a [C++ array library](https://github.com/gdfaler/arraylib).
