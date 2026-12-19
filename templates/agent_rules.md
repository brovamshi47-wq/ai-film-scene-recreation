# Rules for every builder agent on this project (several run at the same time)

Read notes/plan.md and notes/shot_list.md before you start. Reference frames: reference/shots/frames/.

## Quality bar
Quality and realism first. Real-world scale, physically plausible materials, high-res textures, micro-detail, weathering,
dirt, wear on edges. Nothing plastic. Designs are our own, inspired by the reference. Check your renders against the
reference and iterate before you report.

## Where things go
- Your Blender files: blender/<your area>/ ; scripts: blender/scripts/<your area>/ ; renders: renders/<your area>/
- Downloaded assets: assets/<type>/<name>/, free or properly licensed only; append each to notes/credits.md.
- Never edit other agents' files. Reading them is fine.
- Keep scenes cloud-ready: packed or project-relative paths, headless build scripts.

## Shared GPU / RAM lock
Before any GPU job (render, bake, mocap) or any job over ~6 GB RAM: create logs/gpu.lock exclusively (fail if it exists),
write your area + time. If it exists, wait 20 s and retry; older than 20 minutes = stale, take it. Delete it when done,
also on failure. Never hold it while you think or edit.

## Logging
One line per render / bake / mocap run / encode in logs/render_log.csv:
when,step,what,engine,resolution,samples,frames,seconds,where,notes
Count your Blender launches and report the total.

## Review renders
Cycles ~32 samples + denoise, 1920x800 (2.4:1) unless the prompt says otherwise. Always include a frame that matches a
reference frame, plus a sheet: reference | ours.

## Clean renders
No denoiser blotches or waxy skin, no flicker on faces/hair, no fireflies, no shimmering volumes. Fix the cause, never hide it.

## Reply with
What you built (and how), assets + licences, file locations, render time, Blender launches, honest weak spots, next fixes.
