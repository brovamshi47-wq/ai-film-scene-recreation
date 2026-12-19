# 07 Checks and the final render

## Checks before spending money
1. **Stills** of every shot (3 frames each) after every big step.
2. **Clay render** of the whole cut (grey, low res): timing, motion, cameras. Run 2-3 Blender processes at once if RAM
   allows. Cut it against the reference.
3. **One still per second** (or every 2 s) at final look, next to the reference frame. This is where you see what is still off.
4. Fix, re-check only what changed.

## Final render on rented cloud GPUs
A scene this heavy would take weeks on one home GPU. Rent several cloud GPUs instead.
- Pack every shot: textures 8-bit where possible, duplicates merged, everything packed or project-relative.
  (Mine went from 27 GB to under 21 GB.)
- Turn off emission sampling on hazy/glowing scenes, or each frame spends seconds building lights.
- Do a tiny test first (48 frames cost me 4 cents) and check it for flicker.
- Split shots across several jobs; pick GPUs close to you for the upload. Cheap helper GPUs drop out; plan for it.
- My final render: 1,092 frames, about 13 dollars, about five and a half hours.

## Assembly
- Edit list (`edit/EDL.csv`): shot, source file, in/out frames.
- Concatenate, resize, add grain. Then scan every frame for black or broken frames (mean brightness per frame). I found one
  black frame out of 1,092 on the last check and swapped that shot for a clean copy.
