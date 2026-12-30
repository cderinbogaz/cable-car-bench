# Can GLM-5.3 Flash learn to build a Blender street?

[Watch the four-way comparison](https://github.com/cderinbogaz/cable-car-bench/releases/download/flash-v3/All.mp4) · [All videos and Blender files](https://github.com/cderinbogaz/cable-car-bench/releases/tag/flash-v3) · [Training data](training/v3/astra.jsonl) · [Original prompt](../prompts/cable-car.txt)

[![Frame 229 showing Astra and vanilla Flash above v2 and v3](media/frame-229.jpg)](media/comparison.mp4)

**This is a replay of a training example.** The cable-car prompt and Astra's solution are in the training data. We wanted to see how much detail Flash could reproduce when it had to write its own Python and build every asset in a fresh workspace. A convincing result here would still need testing on unseen projects.

## How we trained Flash

We collected Python from three GPT-6.3 Astra Codex sessions covering six Blender projects. The source videos served as references for choosing projects. Training used text and code. No source frames or Blender assets were supplied to the agents at inference time.

1. **Check the source.** We matched the projects to seven finished videos. We ran 13 build and revision checks in Blender 5.3.1 with optional preview rendering skipped. We excluded unrelated game integration, audio production, deployment and account logs.
2. **Build examples.** We retained four cable-car examples including the complete 528-line reference builder. We wrote task descriptions for 20 more examples using code from the spacecraft, Moon, Ignition, Night Watch and Duck Shift projects. Some targets are modules that rely on earlier project code. We included shared helpers as context and inlined two dependencies. See the [row manifest](training/v3/stats.json).
3. **Check training weights.** In pilot 1 the first supervised token was the reasoning-close marker in every example. We masked that token in pilots 2 and 3. We also added supervised tool calls and lowered the learning rate. We changed several things at once, so we cannot isolate the effect of the mask. The [renderer](training/v3/loss.py) converts five custom shell fields to tool calls. Uploading bare JSONL without that conversion loses those targets.
4. **Train on Fireworks.** We started each pilot from vanilla GLM-5.3 Flash with a new LoRA adapter. Pilot 3 used supervised fine-tuning, rank 16, alpha 32, one epoch, batch 2 and a learning rate of 0.000025. It processed 165,796 tokens, including 78,088 supervised tokens. All 24 examples fit within 16,384 tokens. Fireworks reported $0 for the 12 training steps on the free tier. Availability and pricing can change.
5. **Replay in OpenCode.** The Flash runs used the same user prompt, an empty working directory per model, OpenCode 1.18.20, 10 tools, a 65,536-token output ceiling and a 150-request local cap. A loopback relay supplied authentication and set reasoning_effort to xhigh on every outgoing request. We used paid Fireworks serverless chat inference, including the specialized model endpoint for adapters. Astra used Codex at medium effort.

## What happened

| Run | Training rows | Requests | Estimated inference | Result |
|---|---:|---:|---:|---|
| Vanilla | 0 | 101 | $0.34 | Saved an animation |
| Pilot 1 | 16 | 150 | $0.30 | Repeated file operations and produced a gray test frame |
| Pilot 2 | 20 | 113 | $0.34 | Saved an animation |
| Pilot 3 | 24 | 150 | $0.51 | Saved an animation before reaching the cap |

The first adapter also used reasoning on short direct questions. Its poor OpenCode run does not prove a universal reasoning failure. [Recorded counts](results/runs.json) are per run. Estimates exclude probes, previous experiments and rendering.

At frame 229, compare the rows of windows, the vehicle silhouettes and the tram roof. Pilot 3 adds substantial façade relief compared with vanilla, but repeats vehicle shapes and has hard-edged trees. Astra has more varied detailing. The close-up film compares vanilla and v2 only. Those views expose missing bodywork, gaps in glazing and simplified wheel geometry. These judgments come from one recorded scene per completed run.

**The cutoff matters.** Pilot 3 reached the local request cap. We rendered the last file it saved. The corresponding [builder](scenes/v3/build.py) was recovered by reversing five later edits. Rebuilding it gave a mean absolute difference of 0.031 per channel on a 0–255 scale at frame 229. The [later script](scenes/v3/post-save.py) received a separate local preview and is excluded from the film.

## Render and edit

All completed scenes passed independent camera position, direction, vertical FOV and tram path checks across all 307 frames. The Flash saves contained no linked libraries or file textures. Some previews used lower settings than the prompt requested. The final shots used 1280 × 720 per panel, 30 fps, 256 maximum Cycles samples, adaptive threshold 0.01, minimum 16, 12 bounces, OpenImageDenoise, AgX Medium High Contrast and a half-frame shutter. Local audit scripts disable compositing and sequencing in memory. The original saved files went to RunnerHut for NVIDIA OptiX rendering in place of the requested local Metal hardware. Astra's earlier footage combined M4 and cloud frames.

| RunnerHut output | Frames | Cost |
|---|---:|---:|
| Vanilla | 307 | $0.295 |
| Pilot 2 | 307 | $0.300 |
| Pilot 3 | 307 | $0.405 |
| Two close-up sequences | 614 | $0.653 |

The films are silent. The training introduction occupies 405 frames. The next 307 frames play continuously with credits outside the image area. Each movie is 23.73 seconds. The six downloadable scenes have neutral output paths and disabled compositing and sequencing. This removes local path metadata and keeps the scene geometry and animation intact.

## Reproduce

- [Dataset, token checks and Fireworks training](training/v3/README.md). Run from flash/training. Install the [Fireworks cookbook](https://github.com/fw-ai-external/cookbook/tree/31ac78c5da08eeeff5c67f6911cc799b8845b539) in editable mode alongside the documented dependencies. Use your own account and check current terms. After preparing, a deliberate training launch uses `RUN_ID=my-blender-run bash v3/go.sh launch` with the key supplied by your environment. The included trainer requests the free tier only. Six evaluation prompts are held out. Placeholder answers are unsuitable for exact-match scoring.
- [OpenCode template](scripts/opencode.template.json) and [replay launcher](scripts/replay.py). Use a disposable isolated macOS workspace with OpenCode, Blender, no unrelated credentials, and your own served model ID. The launcher starts an autonomous agent with shell tools. Inspect its permissions first. Set FIREWORKS_API_KEY in the process environment. Inference incurs charges. No account access or trained weights are bundled.
- [Blender files](https://github.com/cderinbogaz/cable-car-bench/releases/download/flash-v3/blender-scenes.zip) and [builders](scenes). The release includes Astra, vanilla, v2 and v3 plus the vanilla and v2 close-up cameras. The two close-up files follow the same six new paths, so they should not be evaluated against the original drone path.
- [RunnerHut details](../RUNNERHUT.md). The commands below run from the repo root. Each is a separate optional stage. The last command uploads a scene and runs paid rendering.

```bash
python3 flash/scripts/replay.py "$FIREWORKS_MODEL" output/fresh-run
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" -b --factory-startup --disable-autoexec v3.blend --python-exit-code 1 -P scripts/metal.py -- v3
runnerhut render v3.blend --frames 1-307 --max-usd 3 --samples 256 --resolution 100 --blender-version 5.3.1 --max-parallelism 2 --independent --output output/v3
```

For the four-way edit, place each 0001.png through 0307.png series under output/astra, output/vanilla, output/v2 and output/v3. Use macOS with Arial and Menlo, Python with Pillow, FFmpeg and ffprobe. The masters script builds silent videos. The publish script adds the introduction and provider credits.

```bash
python3 flash/scripts/masters.py
cp media/astra.mp4 output/masters/astra.mp4
cp output/masters/v3.mp4 output/masters/raw-v3.mp4
python3 flash/scripts/publish.py output/masters output/release All vanilla-vs-v3 astra-vs-v3 v2-vs-v3 v3
```

## Licensing

Original benchmark code and curated examples are offered under the [repository license](../LICENSE). Fireworks cookbook portions of the trainer retain the [Apache 2.0 license](training/v3/Fireworks-LICENSE). The [Fireworks](https://fireworks.ai/) wordmark comes from the official site and identifies the service used. Trademarks remain with their owners. No sponsorship is implied. The repository license does not grant rights to third-party branding, underlying model weights or hosted services.
