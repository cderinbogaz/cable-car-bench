# Finishing a Blender animation on RunnerHut

We stopped the local renders, kept the finished PNGs and submitted only the missing ranges. A single overlap frame per model let us check the change in GPU backend before spending money on a batch.

## Prepare a scene

We used the RunnerHut CLI 0.2.1 with rendering enabled, billing configured and a two-job concurrency limit. Run `runnerhut login` locally if needed. Keep credentials in the CLI's login store. The render command uploads the scene and can pick up nearby asset folders. We staged one self-contained Blender file per job. Our helper creates a fresh directory so unrelated project files stay local.

Build the scenes with `bash scripts/build.sh`. From the repository root, preview the command without uploading anything.

```bash
bash scripts/runnerhut.sh astra 229 1
```

Adding `--submit` starts a **paid** job. The last number is the per-job US dollar cap. These two tests each have a $1 cap.

```bash
bash scripts/runnerhut.sh astra 229 1 --submit
bash scripts/runnerhut.sh glm 229 1 --submit
```

The underlying CLI command for the first check is

```bash
runnerhut render output/runnerhut/astra-229/astra.blend \
  --frames 229 --max-usd 1 --resolution 100 --samples 256 \
  --output output/runnerhut/astra-229/frames
```

The wrapper already runs that command when submitted. Avoid submitting it twice. The CLI prints a job ID, waits for completion and downloads numbered PNGs. If disconnected, check status before retrying. Use the ID from your own run.

```bash
runnerhut render status
runnerhut render status JOB_ID
runnerhut render cancel JOB_ID
```

## Check the overlap

We compared the two decoded 8-bit RGB images at frame 229 for each scene. The metric is the mean absolute channel difference over all pixels, on a 0–255 scale. It measures agreement between renderers on that frame. It cannot measure realism.

| Scene | M4 elapsed | RTX 4090 reported | Ratio | Mean difference |
|---|---:|---:|---:|---:|
| Astra | 29.35 s | 4.75 s | 6.2× | 0.36 |
| GLM | 152.72 s | 10.96 s | 13.9× | 0.37 |

The M4 timings came from the first saved frame in each Blender log. RunnerHut reported seconds per frame separately from upload, queueing and GPU startup. GLM shared the local machine with other work. Treat these as observed timings, not controlled hardware speedups. The actual bill includes GPU startup. The two validation frames cost $0.085299 together. We retained the local versions in the videos.

## Resume only missing frames

The local run had Astra frames 1–189, 229 and 307, plus GLM frames 1–14, 229 and 307. We split around 229 to avoid overwriting it. These were our production ranges and caps. The examples below print commands only. Add `--submit` individually to incur charges.

```bash
bash scripts/runnerhut.sh glm   15-228  2.50
bash scripts/runnerhut.sh astra 190-228 1
bash scripts/runnerhut.sh astra 230-306 1
bash scripts/runnerhut.sh glm   230-306 1.50
```

| Scene | Frames | GPU | Seconds/frame | Billed USD |
|---|---|---|---:|---:|
| GLM | 15–228 | RTX 4090 | 5.52 | 0.532731 |
| Astra | 190–228 | L40S | 3.68 | 0.079510 |
| Astra | 230–306 | RTX 4090 | 4.67 | 0.204557 |
| GLM | 230–306 | RTX 4090 | 5.39 | 0.254746 |

Production cost $1.071544. Including validation, the six jobs cost **$1.156843**. See [the ledger](results/runnerhut.csv) for rates and caps. Your cost will vary with device, scene and startup time.

If starting from scratch, choose a complete range such as `1-307` per model and a cap appropriate for your account. The four ranges above only complete our partial local run.

## Assemble the videos

Copy numbered PNGs into `output/astra/` and `output/glm/`. For example, after checking the downloaded Astra batch, use

```bash
mkdir -p output/astra
cp -n output/runnerhut/astra-190-228/frames/*.png output/astra/
```

Repeat for each applicable batch. Keep results from different revisions separate. Inspect frames on either side of each backend change for exposure jumps and missing geometry. Our checks covered transitions into frames 15 or 190, 229, 230 and 307. Then run `bash scripts/encode.sh`. The encoder requires 0001.png through 0307.png for both models and adds the heading above the comparison panels.
