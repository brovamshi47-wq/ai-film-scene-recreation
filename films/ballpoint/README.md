# Checkpoint 03 · How a ballpoint pen writes

[Download the film](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/download/ballpoint-v3.0/Film.mp4) · [Editable project](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/download/ballpoint-v3.0/Studio.blend) · [Benchmark](BENCHMARK.md) · [All downloads](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/tag/ballpoint-v3.0)

An original English lesson with six camera beats, 15 seconds of animation, a stock synthetic narrator, synchronized paper and metal sounds, score, and highlighted words. The movie is H.264/AAC at 720 × 1280 and 24 fps. The 360 × 640 preview uses the same timeline.

![Matching camera views with the original and macro shaders](Comparison.jpg)

## On Android

Open [AI Film Studio](https://github.com/brovamshi47-wq/ai-film-scene-recreation/actions/workflows/ai-film-studio.yml) as the owner. Use Desktop site if necessary. Choose **Run workflow**, **main**, **short**, text **ballpoint**, **en**, **15** seconds and **24** fps. Select **360** for preview or **720** for final. Keep voice and reference fields empty. The person and outfit settings have no effect on this lesson. Test runs discard results. Choose **publish** to make your own public release. [Hosted preview test](https://github.com/brovamshi47-wq/ai-film-scene-recreation/actions/runs/50952644880).

Use only public inputs in Actions. Never submit private clips, recordings, tokens or signed links. This workflow uses the standard public Linux runner, with no paid runner, artifact storage, GPU service, hosted synthesis or external AI API. Confirm current [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) before changing runner or visibility. Earlier lessons and workflows are still available.

## What to edit

Studio.blend was built and reopened in Blender 5.0.1. Scene 01 contains three collections, mesh materials, six animated cameras, a removable housing, an animated writing ball, markers and a stroke with shape keys. Scene 02 holds editable text and the packed mix. Blender's native Cycles render can differ from the released MP4. The final render evaluates Blender geometry through the software shader in studio2/optics.py. Its metal reflections, ink effects, depth blur and animated caption highlights require the production scripts. Capsule geometry and ink traces are schematic. The cutaway is a teaching device.

The full source is available as the release source ZIP. The preset is authored for an English 15-second lesson. No private reference footage is required. The other [studio modes](../../studio2/README.md) retain their prior capabilities and limitations.

## Rebuild and recover

Use the existing studio2 environment or its documented dependencies. Set BLENDER_PYTHON to a Python environment with bpy and ModernGL if they are installed separately. Run from the repository root.

```sh
python studio2/produce.py --mode short --text ballpoint --duration 15 --fps 24 --resolution 720 --out build/my-pen
```

Reissue the same command after an interruption. Keep the output directory including checkpoint.json, beats.json, voice.wav, the intermediate Gravity.blend (a shared internal filename), numbered JPEG folders, runs.jsonl and log.jsonl. Good frames are reused, missing or unreadable frames render again, and the master is checked again. For changed scripts or inputs choose a new directory. New TTS runs can differ slightly. The standalone Blender file contains the delivered animation and soundtrack. GitHub-hosted jobs are ephemeral and cannot resume local frame folders.

To inspect a privately held short clip on the local CPU, run the following with a fresh private output folder. Keep that folder out of version control. For silent material append `--silent`. Input is limited to 2400 frames.

```sh
python studio2/benchmark.py path/to/local.mp4 build/private-study
```

Run `python studio2/compare_pen.py build/my-pen/Studio.blend` in the Blender Python environment to compare shader passes and check the ball's rotation. Use a writable working copy. Comparison files go beside the project.

## Verification

The full preview rendered first. Two issues caught in early proofs were a premature ink stroke and a blocked final reveal. They were corrected in Blender. The feed caption was then moved above the mechanism and the preview rechecked before the full-size pass. The master decoded all 360 frames without black frames or identical consecutive downsampled pairs. The AAC reconstruction has zero measured sample lag against the mix and no detected clipping. Both streams end at 15.000 s. There are 11 SRT cues and 40 highlighted words. Seven word timings use interpolation. Maximum placement rounding is 20.542 ms. This measures placement against planned timings. Actual speech onsets are estimates.

| Local pass | Render | Peak render RSS | Encode and checks |
|---|---:|---:|---:|
| 360 × 640 | 10.23 s | 464.8 MiB | 3.98 s |
| 720 × 1280 | 24.71 s | 404.0 MiB | 10.61 s |

The renderer uses Mesa llvmpipe on CPU. Measurements exclude planning, proof iterations and packaging. Verification.json, Comparison.json, Benchmark.json, Research.json and Performance.json contain the underlying checks. To check local downloads, keep the original filenames together and run `sha256sum --check SHA256SUMS`.
