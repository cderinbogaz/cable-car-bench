# Blender SFT • Astra collection 03

This collection uses the final Blender Python files from two other GPT-6.3 Astra Codex sessions plus four examples retained from the Astra cable-car session. It is supervised code training. The video files, images, full conversations, system instructions, private reasoning and credentials are excluded. The 20 new task descriptions were written from the actual code and its role in the finished scene. They are not verbatim chat transcripts. Names and the neighboring file layout reflect the original projects.

| Project | Examples | Supervised tokens |
|---|---:|---:|
| Kestrel 07 and Hidden Raven | 6 | 13,414 |
| Moon | 2 | 5,854 |
| Ignition | 4 | 16,633 |
| Night Watch | 7 | 22,235 |
| Duck Shift | 1 | 6,937 |
| Cable car | 4 | 13,015 |
| Total | 24 | 78,088 |

## Contents

- v3/astra.jsonl contains the actual 24 input examples. It is UTF-8 JSON Lines. Each example has one user and one assistant message. Five examples also have an astra_bash field. The trainer serializes it as a bash tool call on the final assistant turn. The four new shell wrappers were constructed around actual Astra code. The shared studio helper is supervised once. Dependency source in the user message provides context and receives zero loss.
- v3/stats.json gives project, source identifiers, transformation, token lengths and checksums in row order. Two rows inline a helper module in place of its exec call. The source modules are in v3/build. The cable-car subset is supplied separately in v3/cable.jsonl. File checksums in the manifest cover the code before shell wrapping for the new rows.
- v3/videos.json lists verified video metadata. v3/build-checks.txt lists local Blender 5.3.1 checks, with object, material and action counts. We skipped optional preview rendering in disposable copies and checked that the scene had objects and an active camera. Earlier source variants and non-Blender scripts were excluded. Each source module belongs to a project. Some require other files, a particular existing scene, local fonts or a backdrop. These are training examples, not standalone video production bundles.
- evaluation.jsonl contains the six pre-existing evaluation prompts. The training loop excludes them. Their placeholder answers should not be used for exact-match scoring. Some tasks share a domain with the new examples, such as marine scenes. Use genuinely new scenes for a strong transfer test.

## Reproduction

Use the Fireworks training cookbook at commit 31ac78c5da08eeeff5c67f6911cc799b8845b539 installed in a local .venv with fireworks-ai 1.2.49, transformers 5.13.0 and torch 2.16.0. The original checkout was at cookbook/ and the tokenizer was cached locally. The preparation report and saved split now include the same tool-call conversion and mask used for training. The trainer is adapted from the Fireworks cookbook serverless starter under the included Apache 2.0 license. It uses a separate holdout, a custom loss mask and free-tier-only checks.

Run from the flash/training directory in an environment with the dependencies and cached GLM-5.3 Flash tokenizer.

    PYTHONPATH=cookbook HF_HUB_OFFLINE=1 .venv/bin/python v3/test.py
    bash v3/go.sh prepare

The test serializes all examples, checks all targets for truncation, and verifies the immediate closing reasoning marker receives no loss. A generic upload of the JSONL alone does not apply these transformations. The model sees 165,796 tokens over one epoch. Longest example 16,051 tokens. Context 16,384. Fresh rank-16 adapter on vanilla GLM-5.3 Flash. Learning rate 0.000025. Batch 2. 12 steps.

For a separate launch, set RUN_ID to a fresh identifier and supply FIREWORKS_API_KEY through the process environment. Training requires an eligible account. No inference deployment is created by this script.
