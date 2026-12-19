# 04 Motion: the hybrid

Real motion from video + hand fixes by the builders. Neither alone is good enough.

1. **Video-to-motion tool** on the reference shots where people are visible enough: body tracks per person, exported as
   BVH/FBX, retargeted to your characters. It also gave me camera solves and face tracking.
2. **Face:** track the face in the close-ups, map it to the MetaHuman shape keys. If tracking fails (dust, masks, blur), crop
   the face from the 4K frames and track again; I rescued a shot that first gave 0 usable frames.
3. **Builder fixes:** the agent writes its own small scripts to combine everything: clean foot sliding and popping, key
   what the camera hides, blend between tracks.
4. **Crowds:** a few walk/run cycles with variations, offsets and instancing. Thousands of soldiers, cheap to render.
5. **Hands and weapons:** constrain every weapon to the hand bone, pose the fingers around the grip, then check every frame
   numerically (hand-to-handle distance, intersections). Floating swords were my most repeated bug.

Checkpoint: one shot moving, side by side with the reference, low quality.
