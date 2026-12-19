# 06 Film look: what makes it read as a movie

## Light first
Match the reference per shot: sun direction, how hard the shadows are, haze depth, colour of the light. Fix light before grade.

## Shared film grade (one reusable compositor node group for every shot)
Measure the reference frames (not by eye):
- white balance per scene, palette (mine: warm, desaturated sand; storm scenes nearly monochrome beige)
- contrast curve: low contrast, lifted blacks, soft highlight roll-off
- gentle softness / halation, fine film grain
Per-shot controls for exposure and white balance. The grade must never hide modelling problems.

## What the film has on top
Wind, dust banks rolling over the ground, sand in the air, particles crossing frame, dust kicked up by feet, haze between
camera and subject. Animated volumes are cheaper than full simulations for wide shots.

## Clean renders (zero glitches)
- Enough samples that the denoiser has little to clean (adaptive threshold ~0.01), denoiser with albedo + normal passes.
- Animated seed, indirect clamp, fine volume steps, motion blur on, lossless frames, encode last.
- Test the hardest close-up for 2 seconds and check frame to frame for flicker before any big render.
- The only grain and flicker allowed is the one you add on purpose at the end.

## Resolution
Render clean at 1920x800 (2.4:1), then a plain Lanczos resize to 2560 wide at assembly, then grain. No AI upscaler needed.

Checkpoint: graded stills sheet: reference | before | after.
