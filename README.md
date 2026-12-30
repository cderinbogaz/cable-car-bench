# Cable Car Bench

## Fine-tuning GLM-5.3 Flash on Blender code

We trained three LoRA adapters on Fireworks and replayed the cable-car prompt. The latest run used 24 examples from six Astra projects. The prompt and Astra’s solution were in the training set, so this measures reproduction on a familiar task.

[**Watch the four-way comparison**](https://github.com/cderinbogaz/cable-car-bench/releases/download/flash-v3/All.mp4) · [Training method and results](flash/README.md) · [Dataset](flash/training/v3/astra.jsonl) · [All seven films and editable scenes](https://github.com/cderinbogaz/cable-car-bench/releases/tag/flash-v3)

[![Astra, vanilla Flash, pilot 2 and pilot 3 at frame 229](flash/media/frame-229.jpg)](flash/media/comparison.mp4)

## Original benchmark with full GLM-5.3

Can two coding agents build a convincing San Francisco street from one text prompt? We asked **GPT-6.3 Astra Medium in Codex** and **GLM-5.3 in OpenCode** to write Blender Python from scratch. Each built its own buildings, trees, vehicles, materials and lighting. We fixed the camera and tram paths so you can compare the same view at every frame.

[**Watch the side-by-side video**](https://github.com/cderinbogaz/cable-car-bench/raw/refs/heads/main/media/comparison.mp4) · [Astra](media/astra.mp4) · [GLM](media/glm.mp4) · [Exact prompt](prompts/cable-car.txt) · [RunnerHut walkthrough](RUNNERHUT.md)

[![At 7.6 seconds, Astra on the left and GLM on the right](media/frame-229.png)](media/comparison.mp4)

*Frame 229 of 307, 7.6 seconds into the flight. Each panel is 1280 × 720. The heading sits outside the renders. The full shot lasts 10.23 seconds at 30 fps.*

## What we found

- **Geometry still matters at 256 samples.** Look at the tree crowns and fire escapes above. Astra produced finer foliage, more facade relief and clearer street markings. GLM used visibly faceted tree crowns and a wall of towers behind the street. Both scenes repeat parked cars and lack much of the street activity you would see in live footage. Neither looks fully photographic.
- **Both saved scenes followed the flight path.** Over 307 frames the maximum measured vertical field-of-view error was under 0.000004° for both. Camera and tram root positions matched the prescribed coordinates within Blender's recorded precision. That controls framing while leaving asset quality and lighting up to each model.
- **The retry matters.** The first OpenCode production run spent over 90 minutes testing lighting without building the street. The video shows a fresh retry with the same initial prompt. Its final inspection was interrupted by our request cap. These are observations about two workflows on one scene. We cannot infer general model rankings or first-attempt reliability.
- **Remote completion cost $1.16.** We kept 207 local M4 frames and used RunnerHut for the remaining 407 plus two overlap checks. The bill covers six GPU jobs, excluding model inference and local compute. See [job-level measurements](results/runnerhut.csv).

## How the experiment worked

1. We sent the [same 3,280-character task](prompts/cable-car.txt) to independent sessions in separate working directories on one Mac. We compared the initial user messages recorded by each harness and checked their SHA-256 digest. [Run metadata](prompts/run.json) records the digest, model identifiers and OpenCode's automatic continuation after context compaction.
2. Each agent had to construct its own editable scene. We supplied no reusable models, image textures, reference frames or other agent's files. The shot is a fictional interpretation of a [San Francisco drone opening](https://www.youtube.com/watch?v=fg-XKLM5IIE). The builders use procedural geometry. The saved projects had zero linked libraries and zero external images.
3. Codex used medium reasoning. OpenCode used Fireworks with a 2,048-token reasoning budget per request. The harnesses differed in tools, image inspection, context and retry history. We excluded setup attempts with unavailable Metal access, a quoted prompt or interrupted shell permissions. Some GLM lighting diagnostics used CPU or reduced settings. No diagnostic image appears in the films.
4. The agents built scenes and inspected previews. A separate evaluator rendered the animation. We checked the camera position, view direction, vertical field of view and TramRoot position at each integer frame. See the original [Astra audit](results/astra.json) and [GLM retry audit](results/glm.json). The local evaluator disabled compositing and sequencing for both.
5. We encoded the silent H.264 videos and compared every panel with the corresponding standalone frame. The two agents did no training or fine-tuning during this experiment.

### Rendering conditions

| Setting | Value |
|---|---|
| Blender | 5.3.1 locally, Cycles |
| Adaptive sampling | 256 maximum, 16 minimum, 0.01 threshold |
| Light paths | 12 maximum bounces |
| Denoising and motion blur | OpenImageDenoise, half-frame shutter |
| Color | AgX Medium High Contrast, exposure 0, gamma 1 |
| Atmosphere | Physical multiple-scattering sky, agent-selected intensity |
| Hardware | Apple M4 Metal locally, NVIDIA RTX 4090 and L40S remotely |

**Protocol change.** The prompt specified Metal only. After the local run was paused, we switched to NVIDIA GPUs to finish the videos. We uploaded the same saved scenes, explicitly set 100% resolution and 256 samples, and checked frame 229 on both backends. RunnerHut did not expose a full per-frame Blender settings audit. The remote frames are identified in the [rendering notes](RUNNERHUT.md).

## Reproduce or inspect

The repository includes the two original scene builders, [Astra](scenes/astra/build.py) and [GLM](scenes/glm/build.py). They target macOS with Metal and Blender 5.3.1. The generated projects stay local. Run the following from the repository root with Blender in Applications, Python 3 and FFmpeg including FFprobe installed.

```bash
# Verify the published prompt, render coverage, costs and video streams.
python3 scripts/verify.py

# Generate both editable scenes and validate the paths. No cloud jobs.
bash scripts/build.sh
```

Open `scenes/astra/scene.blend` or `scenes/glm/scene.blend` in Blender. The build command overwrites generated scenes. Use a fresh checkout or save edits separately. To render one local frame after building, run

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec \
  scenes/astra/scene.blend --python-exit-code 1 -P scripts/metal.py -- astra 229
```

Replace both occurrences of `astra` with `glm` for the other scene. In Bash, replace `229` with `{1..307}` for the whole animation. The script skips existing numbered PNGs, so start with empty output directories when changing the scene. For remote rendering, follow [RUNNERHUT.md](RUNNERHUT.md). With all 307 PNGs in each output directory, run `bash scripts/encode.sh`. It writes three videos to `output/videos/`.

Rebuilding a scene or switching GPUs can change individual pixels. The published films are the recorded run. [MIT license](LICENSE).
