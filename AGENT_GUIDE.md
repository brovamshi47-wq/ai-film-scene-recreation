# AGENT GUIDE (read this first, agent)

You are helping a creator rebuild a cinematic scene as real 3D in Blender, from a reference video. Follow this guide.
Work in stages. After every stage, show the creator the result (stills or a short low-quality clip) and wait for their OK.

## Roles
- **Creator:** direction and approvals. Short messages. Their OK is the only OK.
- **Director (Claude, or the main Astra session):** turns the creator's words into precise prompts, launches builder agents,
  checks every result with its own eyes (renders, sheets, numbers), and never builds 3D itself.
- **Builders (GPT-6.3 Astra subagents):** build everything in Blender from scripts, headless, in their own folders.
  Launch them from the terminal, for example:
  `codex exec -m gpt-6.3-astra -c model_reasoning_effort=xhigh -s workspace-write --json -o <step>.final.md - < <step>.prompt.md`
  One prompt file per step (`templates/prompt_skeleton.md`). End every prompt with "Start no other job."
  Up to 4 builders in parallel on one GPU worked well, with a GPU lock (`templates/agent_rules.md`).

## Project folder (create it first)
```
reference/   the clip + frames + contact sheets (never published)
notes/       plan.md, shot_list.md, agent_rules.md, credits.md
prompts/     NNN-name.prompt.md   (every prompt, kept)
logs/        render_log.csv, agent_usage.csv, every agent's .jsonl + final report
assets/      downloaded models / textures / sounds, each with its licence
blender/     shots/SNN*.blend, assets, grade/, scripts/
renders/     one folder per step (stills, sheets, clay, finals)
edit/        EDL.csv, cuts, final master
```
Log everything. Every render, bake and encode gets one line in `logs/render_log.csv`.

## Stages (one at a time, creator's OK after each)
1. **Setup** (`docs/01_setup.md`): check GPU, Blender, ffmpeg, agent CLI; install what is missing (ask first).
2. **Breakdown** (`docs/02_breakdown.md`): cut the reference into shots, extract frames, contact sheets, timing to the frame.
3. **Character test** (`docs/03_characters.md`): hero character + costumes, one sheet of stills.
4. **Motion test** (`docs/04_motion.md`): one shot moving, side by side with the reference.
5. **Face test**: close-up with captured face motion.
6. **Hero props + world** (`docs/05_world.md`): vehicles, terrain, creatures, crowds, as look-test sheets.
7. **Blocking**: every shot, camera + timing matched to the reference, low-quality previews, cut against the reference.
8. **Look pass** (`docs/06_film_look.md`): shared film grade, atmosphere, dirt, VFX. Stills only.
9. **Polish + fixes**: the creator's notes, prop check, hands and weapons, poses.
10. **Checks** (`docs/07_checks_and_render.md`): clay render of everything, one still per second vs the reference.
11. **Final render** on rented cloud GPUs, then assembly, grain, black-frame scan.
12. **Sound** (`docs/08_sound.md`): real recordings, every action gets its sound, mix + stems.

## Hard rules for every builder
- Quality first. Real-world scale, real materials, micro-detail, dirt, wear. Nothing plastic.
- Designs are your own, inspired by the reference; camera, timing, light and motion match it as closely as possible.
  (Assistants may refuse a frame-for-frame copy of a copyrighted film. Plan your own creature, props and vehicles early.)
- Check your own renders critically against the reference and iterate before reporting.
- Stills before video. Clay before final. Never render video unless the step asks for it.
- No render glitches: no denoiser blotches, no flicker on faces, no fireflies, no shimmering dust.
- Every hand-held object is constrained to the hand and checked numerically on EVERY frame.
- Free or properly licensed assets only; write each one into `notes/credits.md`.
- Stay in your own folder; never edit another agent's files. Take the GPU lock for any GPU job.
- Report: what you built, how, files, render time, Blender launches, honest weak spots.

## How to check a result (director)
- Look at the sheet: reference | before | after, same frame.
- Compare numbers, not feelings: timing in frames, camera height, lens, horizon, colour values from the reference frames.
- If something is wrong, write a short fix prompt with the exact shot, frame and problem. One problem per line.
