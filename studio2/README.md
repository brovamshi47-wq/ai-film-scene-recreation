# AI Film Studio

[Checkpoint 03 and local benchmark guide](../films/ballpoint/README.md) · For the new macro lesson use **short**, **ballpoint**, English, **15 seconds** and no voice upload.

[Open the Android controls](https://github.com/brovamshi47-wq/ai-film-scene-recreation/actions/workflows/ai-film-studio.yml) · [Download the gravity Short and project](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/tag/gravity-v2.0) · [See the tested hosted job](https://github.com/brovamshi47-wq/ai-film-scene-recreation/actions/runs/50842178188)

## Make a film on Android

1. Sign in as the repository owner in Chrome. Open **Android controls** above and tap **Run workflow**. If the button is hidden, enable **Desktop site** in the browser menu.
2. Keep the branch on **main**. Start with **short**, topic **gravity**, English, 30 seconds, 24 fps and 360. Select **720** for a larger master. A low-resolution preview is checked before the larger pass.
3. Select **publish** for downloadable results. This makes the film, project, transcript and related files **public**. The default **test** option verifies the job without publishing. Its result files disappear when the runner exits.
4. Tap **Run workflow** and follow its progress in Actions. When a publish run succeeds, open [Releases](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases). Find the matching run number and expand **Assets**. For width 360, the finished movie is called **Preview.mp4**.

**Privacy.** This repository and its Actions inputs are public. Never enter private footage, voice recordings, personal details, keys or signed URLs. Use your private cloud workspace for sensitive inputs. The settings accept public files under `films/` or direct public `https://raw.githubusercontent.com/...` links with no query string. URLs on other hosts are rejected. Local jobs also accept local files. Use only material you can share. The public workflow does not provide private mobile upload storage.

### Modes

| Mode | Input | What it can currently make |
|---|---|---|
| short | gravity, heart, water or ballpoint | Original English lessons from curated text. The 30-second gravity lesson has custom motion and graphics. A numerical check uses Astropy constants. Other topics require a reviewed script in story mode. |
| story | English spoken script | Sentences trigger reusable shot templates by keyword. Give a character a clear action in each sentence. Try “We walk through a quiet forest. In a hospital, a doctor shows us how the heart pumps blood.” with 10 seconds. |
| image | Public photo plus text or voice | An editable textured relief and camera move. Surface brightness estimates depth. The reverse side, hidden geometry and true scale are unknown. |
| video | Public video plus text or voice | Detects cuts and measures flow, edges, face candidates and visible arm poses. Applies sampled motion to original template scenes. The comparison estimates brightness and framing differences. |
| voice | Public MP3, WAV or M4A | Uses the original recording as the timebase. No voice synthesis runs. Quiet intervals guide shot boundaries. The audio is mixed, converted to mono at 48 kHz and normalized. |

The character choices use MPFB adult base shapes, procedural clothing and articulated limbs. The library includes basic action cycles, eye and mouth movement, illustrated organs, buildings, landscapes, transport, a reef and an ocean. The library is stylized. Speech-driven jaw opening follows the amplitude envelope. Gait, skin deformation, hand contacts and the anatomy diagram may need artist review. The diagram is illustrative and cannot be used for clinical guidance. Automatic comparisons adjust luminance within fixed limits. Complex actions and hidden geometry still need manual reconstruction.

### Voice and timing

Supply text close to 2–2.5 spoken words per second. Split long scripts into short sentences. Without a recording the studio uses local LJ Speech synthesis. Synthetic projects support 10, 15, 30 or 60 seconds. A supplied recording takes priority over the duration setting. The input must contain audible speech and last between 0.5 and about 60 seconds. Output length is rounded to the nearest frame. Individual inputs are capped at 100 MiB.

English recognition runs locally with Zipformer. Missed word boundaries are interpolated. Hindi and Telugu voice input use multilingual Whisper Tiny and estimated word times. These paths are experimental. Review the transcript carefully, particularly for names, numbers, script shaping and code switching. There is no Hindi or Telugu TTS in this release. SRT files use phrase groups, while the MP4 highlights individual words. Captions and the background music can be switched off independently. The subtitle toggle controls burned-in text. Text files are still exported.

### Budget

The manual workflow uses the standard Ubuntu 24.04 runner for this public repository. It checks visibility, owner and main branch, has a 75-minute timeout, and uses no Actions artifact upload, cache storage, GPU, paid inference or paid rendering service. [GitHub's billing policy](https://docs.github.com/en/billing/concepts/product-billing/github-actions) lists standard hosted compute for public repositories as free. Do not switch to larger runners or private repositories on a zero budget. The earlier **Film Studio** workflow is retained for compatibility. Use **AI Film Studio** for the hosted controls.

## Recovery and local editing

In the prepared private workspace, activate the existing environment and run from the repository root. For a separate machine use Python 3.11, a Linux Mesa software OpenGL stack, FFmpeg, ffprobe, DejaVu Sans Bold and Noto Sans, then install `studio2/requirements.txt`. The hosted workflow shows the Linux packages.

```bash
. /workspace/.film-bin/activate
python studio2/produce.py --mode short --text gravity --stage preview --out build/gravity-session
python studio2/produce.py --mode short --text gravity --resolution 720 --out build/gravity-session
```

Rerun the same command and output path after interruption. The studio locks the folder, saves the voice and plan, reopens the working scene and checks cached frames before rendering missing or unreadable ones. A failed render gets one retry. Audio peaks that exceed full scale during verification trigger a lower-gain AAC retry. Check `checkpoint.json`, `log.jsonl`, `runs.jsonl` and `check-*.json` for progress. If the input or source changed, choose a fresh folder. Preserve a copy of manual Blender edits outside the output directory. Export overwrites generated files. A new hosted runner starts clean. After an interrupted GitHub run use **Re-run failed jobs**. Hosted reruns create fresh frames. Local checkpoint reuse applies where the working directory persists.

`Studio.blend` contains an animation scene and a second scene with editable caption and audio strips. Open in Blender 5.3.1 and switch the scene selector to **02 | Sound and text** for the edit. The CPU master uses a separate software shader, graphics and word highlights. A direct Cycles render will look different. To reuse a set, append the named collection from `Library.blend`. Set origins are separated in space. The timeline samples 15 views, starting at frame 1 and spaced 48 frames apart.

### Rebuild the library

Use the following from the prepared workspace. Run a production first to prepare Earth and sky assets. On a single-environment install the Blender Python interpreter is the same Python that runs the studio.

```bash
mkdir -p build/gallery
cp build/gravity-session/earth.png build/gravity-session/sky.png build/gallery/
cp studio2/gallery.json build/gallery/beats.json
/workspace/.film5/bin/python studio2/draw.py build/gallery 360 24 preview build
/workspace/.film5/bin/python studio2/package.py build/gallery 360 --library
python studio2/test_studio2.py
python studio/test_studio.py
```

[Asset terms](https://github.com/brovamshi47-wq/ai-film-scene-recreation/blob/main/studio2/ASSETS.md) · [Checkpoint 01](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/tag/astronaut-v1.0)
