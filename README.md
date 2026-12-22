<p align="center"><img src="docs/img/banner.jpg" alt="AI Film Scene Recreation" width="100%"></p>

# AI Film Scene Recreation

## Checkpoint 04 · What happens when you swallow chewing gum?

[Download the 720p film](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/download/gum-v4.0/Film.mp4) · [Mobile MP4](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/download/gum-v4.0/Mobile.mp4) · [Complete production ZIP](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/download/gum-v4.0/Chewing-Gum-Studio.zip) · [All release files](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/tag/gum-v4.0)

This 30-second Short follows a piece of gum through the digestive tract. The [project guide](studio4/README.md) covers the reusable character, animation, cutaways and [verification report](films/gum/Verification.json).

[![Frames from the finished Short](films/gum/Review.jpg)](films/gum/Film.mp4)

## Checkpoint 03 · Inside a ballpoint pen

[Watch the original 15-second Short](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/download/ballpoint-v3.0/Film.mp4) · [Get the project](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/tag/ballpoint-v3.0) · [Benchmark report](films/ballpoint/BENCHMARK.md) · [Android and recovery guide](films/ballpoint/README.md)

[![Camera-matched surface comparison](films/ballpoint/Comparison.jpg)](films/ballpoint/Comparison.jpg)

## Checkpoint 02 · AI Film Studio

[Download the 30-second gravity Short](https://github.com/brovamshi47-wq/ai-film-scene-recreation/releases/tag/gravity-v2.0) · [Run from Android](https://github.com/brovamshi47-wq/ai-film-scene-recreation/actions/workflows/ai-film-studio.yml) · [Mobile guide and recovery](studio2/README.md)

The hosted workflow accepts public inputs only. It defaults to a test without publication. Select **publish** for a public download. Keep personal recordings and private reference footage in a private workspace.

[![Storyboard for the gravity thought experiment](films/gravity/Storyboard.jpg)](films/gravity/Film.mp4)

## Checkpoint 01 · Astronaut

[Run the CPU Film Studio](studio/README.md) to create an original 10-second astronaut Short with narration, subtitles and an editable Blender project.

How I rebuilt a full movie battle scene as real 3D in Blender with AI: Claude as the director, GPT-6.3 Astra agents as the
builders. 19 shots, a photoreal hero, thousands of soldiers, a desert storm, film grade, cloud render and full sound design,
in about three days.

The original guide below describes the **workflow**, including what I used, the order I did things in, the rules the agents must
follow, and the checks that made the result look like a film instead of AI slop. Give it to your own agent and it will walk
you through it.

<p align="center"><img src="docs/img/gallery.jpg" alt="Frames from the final render" width="100%"></p>

| 3 days | 13,154 soldiers | ~$13 cloud render | 0 AI video generators |
|:---:|:---:|:---:|:---:|
| start to final cut | in one shot | about 5.5 hours on rented GPUs | every frame is real 3D in Blender |

## Use it
1. Download or clone this repo.
2. Open Claude (Code tab) or Codex with Astra in the folder.
3. Say:
   > Read AGENT_GUIDE.md and help me recreate my scene. Ask me for my reference video first, then tell me what I need.

The agent reads the guide, checks your PC, tells you what to install, and then runs the stages one by one with you.

## What you need
- A Windows/Linux PC with an NVIDIA GPU (12 GB VRAM worked for everything except the final render)
- Blender 5.x
- Claude (Code tab) and/or Codex CLI with GPT-6.3 Astra
- A reference video (a film scene, your own footage, or a clip you made with any video / diffusion model)
- Optional: Unreal Engine for MetaHuman, an open-source video-to-motion tool, rented cloud GPUs for the final render

## What's inside
| File | What it is |
|---|---|
| `AGENT_GUIDE.md` | The main file your agent follows: roles, stages, checkpoints, rules |
| `docs/01_setup.md` | Tools and how to get them installed by your agent |
| `docs/02_breakdown.md` | Turning the reference into shots, frames and numbers |
| `docs/03_characters.md` | Ultra-realistic characters (MetaHuman to Blender) |
| `docs/04_motion.md` | Motion from video + hand fixes = the hybrid |
| `docs/05_world.md` | Props, terrain, crowds, running several agents at once |
| `docs/06_film_look.md` | Light, film grade, grain, atmosphere, clean renders |
| `docs/07_checks_and_render.md` | Stills, clay, 1-fps checks, cloud render, final assembly |
| `docs/08_sound.md` | Cinema sound design with real recordings |
| `templates/` | Agent rules, prompt skeleton, shot list, log formats |

## From clay to final
Every shot is checked as a grey clay render first (timing, cameras, motion), and only then rendered with the full film look.

<p align="center"><img src="docs/img/clay_vs_final.jpg" alt="Clay check vs final render" width="100%"></p>

## The one thing that matters most
**The reference.** Everything that looks good in my scene looks good because the agents had a real reference to measure
against, enough data, and rules they could not break. Shots without a reference were always the weakest.

## Credits
All images are frames from my own render. Helicopter model: Mi-24D Hind by Ashley Aslett (CC BY 4.0).

## License
MIT (see LICENSE). The studio includes original demonstrations and reusable models. See [asset credits](studio2/ASSETS.md).
