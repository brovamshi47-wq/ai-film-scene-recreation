# 03 Characters: ultra-realistic people

AI builders are great at props and worlds, weak at photoreal humans. Don't let them invent faces.

## Use MetaHuman
- Make the character in Unreal Engine (MetaHuman). It is built for games, but you can export it and use it in Blender.
  Check the current MetaHuman licence for your use (it allowed commercial use when I made this).
- Modify as much as you like: face shape, eyes (I went blue so they pop on camera), hair, skin.
- Export to FBX; the face shape keys come through (I had 859), so captured face motion can drive them.

## Fix the "plastic" look (it is optimized for a game engine, so in Blender it looks fake)
- Full-resolution colour map, roughness breakup, active wrinkle maps that follow expressions.
- Dirt and dust in skin creases, a little sweat. The world he lives in should be on his face.
- Light the face like the reference shot; add small face-only lights if the face goes too dark in a dusty scene.

## Costumes
- The builders model costumes on the body from the reference stills: layers, padding, straps, wraps.
- Then make them dirty: sand caked in folds, worn edges, stains. Clean costumes read as CG.
- Cloth that moves (cloaks, wraps, flags) gets a cloth sim.

Checkpoint: one sheet of stills (front, side, close-up) next to the reference frames.
