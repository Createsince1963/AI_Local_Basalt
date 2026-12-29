# AI_Local_Basalt

A Windows GUI (PySide6/QML) for running local AI models with **Strata** or **Basalt** and using them with Claude Code.

- Pick a model: Qwen4 35B, Gemma 4 26B or Inkling 2 Mini on Basalt, Qwen4 35B compact on Strata
- Start and stop the model server, then open Claude Code against it (or against the online models)
- Check of free RAM and VRAM before a server starts, with optional unloading of ComfyUI models
- Live dashboard: model, experts, slots, hardware and security

## Screenshots and videos

The user interface is in German. Click a preview for the full recording (no sound).

### Videos

**Live dashboard during a speed test**

<a href="docs/media/video/live-dashboard.mp4"><img src="docs/media/preview/live-dashboard.gif" width="800" alt="Live dashboard during a speed test"></a>

[Full video](docs/media/video/live-dashboard.mp4)

**Red teaming: promptfoo report next to the launcher**

<a href="docs/media/video/red-team-dashboard.mp4"><img src="docs/media/preview/red-team-dashboard.gif" width="800" alt="Red teaming: promptfoo report next to the launcher"></a>

[Full video](docs/media/video/red-team-dashboard.mp4)

**Switching the model and browsing the report**

<a href="docs/media/video/model-switch.mp4"><img src="docs/media/preview/model-switch.gif" width="800" alt="Switching the model and browsing the report"></a>

[Full video](docs/media/video/model-switch.mp4)

**Red team run inside the test module**

<a href="docs/media/video/red-team-run.mp4"><img src="docs/media/preview/red-team-run.gif" width="800" alt="Red team run inside the test module"></a>

[Full video](docs/media/video/red-team-run.mp4)

**Slot and expert views**

<a href="docs/media/video/slot-views.mp4"><img src="docs/media/preview/slot-views.gif" width="800" alt="Slot and expert views"></a>

[Full video](docs/media/video/slot-views.mp4)

### Launcher and hardware monitor

<table>
<tr><td valign="top"><a href="docs/media/overview/hardware-monitor.png"><img src="docs/media/overview/hardware-monitor.png" width="420" alt="Hardware monitor"></a><br>Hardware monitor</td><td valign="top"><a href="docs/media/overview/hardware-monitor-all-models.png"><img src="docs/media/overview/hardware-monitor-all-models.png" width="420" alt="All models and hardware monitor"></a><br>All models and hardware monitor</td></tr>
<tr><td valign="top"><a href="docs/media/overview/expert-dataflow.png"><img src="docs/media/overview/expert-dataflow.png" width="420" alt="Expert data flow"></a><br>Expert data flow</td></tr>
</table>

### Starting a model

<table>
<tr><td valign="top"><a href="docs/media/model-start/1-memory-check.png"><img src="docs/media/model-start/1-memory-check.png" width="420" alt="1. Memory check"></a><br>1. Memory check</td><td valign="top"><a href="docs/media/model-start/2-loading-weights.png"><img src="docs/media/model-start/2-loading-weights.png" width="420" alt="2. Loading weights"></a><br>2. Loading weights</td></tr>
<tr><td valign="top"><a href="docs/media/model-start/3-warm-up.png"><img src="docs/media/model-start/3-warm-up.png" width="420" alt="3. Warm-up"></a><br>3. Warm-up</td></tr>
</table>

### Live views

<table>
<tr><td valign="top"><a href="docs/media/live-views/overlay-dataflow.png"><img src="docs/media/live-views/overlay-dataflow.png" width="420" alt="Data flow overlay"></a><br>Data flow overlay</td><td valign="top"><a href="docs/media/live-views/overlay-honeycomb-and-pulse.png"><img src="docs/media/live-views/overlay-honeycomb-and-pulse.png" width="420" alt="Honeycomb and throughput pulse"></a><br>Honeycomb and throughput pulse</td></tr>
<tr><td valign="top"><a href="docs/media/live-views/cockpit-next-to-tests.png"><img src="docs/media/live-views/cockpit-next-to-tests.png" width="420" alt="Cockpit next to the test module"></a><br>Cockpit next to the test module</td><td valign="top"><a href="docs/media/live-views/cockpit-peak-speed.png"><img src="docs/media/live-views/cockpit-peak-speed.png" width="420" alt="Cockpit at peak speed"></a><br>Cockpit at peak speed</td></tr>
<tr><td valign="top"><a href="docs/media/live-views/expert-flow.png"><img src="docs/media/live-views/expert-flow.png" width="420" alt="Expert flow"></a><br>Expert flow</td><td valign="top"><a href="docs/media/live-views/cockpit-and-expert-flow.png"><img src="docs/media/live-views/cockpit-and-expert-flow.png" width="420" alt="Cockpit and expert flow"></a><br>Cockpit and expert flow</td></tr>
<tr><td valign="top"><a href="docs/media/live-views/four-panels-vram.png"><img src="docs/media/live-views/four-panels-vram.png" width="420" alt="Four panels"></a><br>Four panels</td><td valign="top"><a href="docs/media/live-views/four-panels-vram-and-cpu.png"><img src="docs/media/live-views/four-panels-vram-and-cpu.png" width="420" alt="Four panels, VRAM and CPU"></a><br>Four panels, VRAM and CPU</td></tr>
</table>

### Tests: speed and quality

<table>
<tr><td valign="top"><a href="docs/media/tests/test-module-in-launcher.png"><img src="docs/media/tests/test-module-in-launcher.png" width="420" alt="Test module"></a><br>Test module</td><td valign="top"><a href="docs/media/tests/speed-overview.png"><img src="docs/media/tests/speed-overview.png" width="420" alt="Speed comparison"></a><br>Speed comparison</td></tr>
<tr><td valign="top"><a href="docs/media/tests/speed-flow-and-honeycomb.png"><img src="docs/media/tests/speed-flow-and-honeycomb.png" width="420" alt="Speed: flow and honeycomb"></a><br>Speed: flow and honeycomb</td><td valign="top"><a href="docs/media/tests/speed-test-running.png"><img src="docs/media/tests/speed-test-running.png" width="420" alt="Speed test running"></a><br>Speed test running</td></tr>
<tr><td valign="top"><a href="docs/media/tests/speed-test-with-expert-view.png"><img src="docs/media/tests/speed-test-with-expert-view.png" width="420" alt="Speed test with expert view"></a><br>Speed test with expert view</td><td valign="top"><a href="docs/media/tests/quality-check.png"><img src="docs/media/tests/quality-check.png" width="420" alt="Quality check (promptfoo)"></a><br>Quality check (promptfoo)</td></tr>
<tr><td valign="top"><a href="docs/media/tests/quality-check-medium-reasoning.png"><img src="docs/media/tests/quality-check-medium-reasoning.png" width="420" alt="Quality check, medium reasoning"></a><br>Quality check, medium reasoning</td></tr>
</table>


See [help.html](help.html) for installation and usage (download it and open it in a browser).

The engines and model files are **not** part of this repository.

## License

[MIT](LICENSE). Basalt and Strata are separate projects with their own licenses.
