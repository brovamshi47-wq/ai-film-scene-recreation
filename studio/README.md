# Film Studio · CPU edition

Build a narrated vertical film in Blender, with no external inference, cloud rendering or paid API. The included production is **Why do astronauts float in orbit?** A common misconception is that there is no gravity in orbit. The astronaut, station and loose tool accelerate together in Earth's gravitational field, so they feel weightless. Distances, trajectories and speeds in the 10-second diagram are illustrative.

## Run the demo

From the repository root on the prepared machine, run the following commands.

```bash
. /workspace/.film-bin/activate
python studio/film.py
```

The default output is `build/astronaut/`. Open `film.mp4` for the mastered Short. Open `studio.blend` with Blender 5.3.1 for the editable project. The GitHub Release calls these files `Astronaut.mp4` and `Astronaut.blend`.

- **01 | Animation** contains the shot cameras, animated astronaut armature, orbit model, procedural star field, textured Earth, tool and lights. Select the Pilot armature and use Pose Mode to adjust the limbs. Camera markers cut at frames 1, 71 and 160.
- **02 | Caption and sound edit** contains the 3D scene strip, editable text strips and packed mix. Change the scene selector and switch to Video Editing. The Python master uses its own caption typesetting, shadow gradient, noise filter and reference exposure adjustments. Rendering the Blender edit alone will look slightly different.
- `film.blend` is the working animation checkpoint. Edit a copy outside the build folder. The exported mix, subtitles, shot plan, storyboard, preview, quality report and per-frame timings are beside it. Source frames are PNGs.
- The default master is 360 × 640, H.264/AAC, 24 fps. This is a preview preset. The compact scene uses a five-sample Cycles CPU render, direct lighting and no external denoiser.

On another Linux machine use a local Blender 5.3.1 executable on PATH, Python 3.11, FFmpeg with libflite, AAC and libx264, ffprobe, and DejaVu Sans Bold in the standard Debian font location. Install Python dependencies in an isolated environment using `python -m pip install -r studio/requirements.txt`. The current cloud machine already has these tools. The additional NASA texture comes with basemap-data. No network calls are needed during film creation.

## Modes and creative scope

All four modes use the same local pipeline. Text is spoken in English. Use original or licensed inputs and keep private reference files outside Git. Use a different output directory for each film.

```bash
python studio/film.py --mode short --out build/lesson
python studio/film.py --mode story --text 'We landed on the Moon. Earth came into view. Our wrench drifted away.' --out build/moon
python studio/film.py --mode video --reference build/lesson/film.mp4 --text 'The astronaut orbits Earth. Gravity acts on the spacecraft. They fall together.' --out build/motion
python studio/film.py --mode image --reference build/lesson/frames/f0120.png --text 'Light reveals the details.' --out build/relief
```

| Mode | How it works |
| --- | --- |
| short | With no text, uses the frame-accurate lesson in `astronaut.json`. Custom text uses the automatic shot planner. |
| story | Splits supplied narration into short lines, measures synthesized speech, and selects shots by keyword and position. The reusable visual library covers an EVA portrait, orbital diagram, rocky surface and drifting object. It does not invent new assets or research facts. |
| video | Detects cuts, estimates camera movement with optical flow, samples pose landmarks and applies visible upper arm angles to the suit. Source timing expands when speech needs more time. Uses newly rendered shots. This is approximate motion transfer, without identity reconstruction or full body retargeting. |
| image | Maps image luminance to a textured, solidified 3D relief with a moving camera. It preserves image aspect ratio. Hidden geometry and metric depth cannot be inferred from brightness. |

For references, use one short sentence per shot. The planner cycles through source measurements for additional lines and supplies placeholder narration for missing ones. Pose detection can fail with occlusion, spacesuits or stylized proportions. Missing poses use authored animation. Inspect `analysis.json`.

## Preview, revise and recover

Append `--stage board` for a storyboard or `--stage preview` for a rendered middle frame per shot. The default `--stage film` continues to video. In reference modes the preview pairs reference and render. The compositor measures luminance, iterates toward the reference with bounded gain and logs residual brightness and edge-centroid differences in `comparison.json`. A gap may remain when the limit protects highlights. Check framing manually.

For a targeted revision, save JSON like the following and add `--corrections changes.json` on subsequent runs. Shot numbers begin at 1. Keep revised speech inside the original shot duration. Zoom is a multiplier and arm and tilt values use degrees. Use small changes.

```json
{"1":{"arms":25,"zoom":0.95},"3":{"type":"drift","tilt":-6,"text":"They fall together and feel weightless."}}
```

Rerun the same command after interruption. The studio locks each output directory, checks project and input hashes, decodes existing frames, retries a failed render once and writes complete frames atomically. A changed visual plan moves the old frame folder aside and rebuilds the animation. Keep disk space available for old frames. A changed narration with identical visual timing can reuse the render. Check `blender.log`, `checkpoint.json`, `frames.jsonl` and `metrics.jsonl` for recovery and timings. Linux process peak RSS is in KiB. CPU seconds sum worker time and can exceed wall time.

```bash
python studio/test_studio.py -v
blender -b build/astronaut/studio.blend --python-exit-code 1 -P studio/check_project.py
```

The second check opens packed assets, tests the camera cuts and renders a frame of the editing sequence. The MP4 check decodes every frame, measures luma and frame change above the subtitles, checks audio peaks and integrated loudness, and rejects unexpected dimensions, rates and durations.

## Optional GitHub Actions controls

`.github/workflows/studio.yml` is a manual workflow with mode, stage, narration and local reference inputs. GitHub requires this file on the default branch before dispatch. It checks out a pinned action with read-only access and targets only an existing self-hosted Linux runner labeled `film-cpu`. It never provisions runners, starts a hosted job, uploads private references or publishes a release. Use a dedicated isolated runner you control, with no sensitive data or credentials. Do not connect a personal machine to untrusted public workflows. The workflow only accepts owner dispatch on main. Reference files are under `$HOME/film-input`, and results stay in `$HOME/film-output/$GITHUB_RUN_ID`. On a zero budget, stick to the local CLI unless a free, isolated runner is already available.

## Credits

The base Earth image is [NASA Blue Marble Next Generation](https://visibleearth.nasa.gov/collection/1484/blue-marble) via basemap-data's `bmng.jpg`. Clouds, star field, character, spacecraft, animation and synthesized score are generated locally. NASA does not endorse this project. Speech is generated with FFmpeg's Flite filter and the SLT voice. Captions use DejaVu Sans Bold. No third-party film clips or character assets are included.
