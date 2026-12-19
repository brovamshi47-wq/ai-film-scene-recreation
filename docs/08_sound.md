# 08 Sound: cinema grade

Astra can listen to audio natively, so it can design and check the sound itself.

1. Find real recordings with commercial-use licences (CC0 libraries, free game-audio bundles, real vehicle recordings).
   Log every file and its licence in `assets/sound/LICENSES.md`.
2. Watch the final cut frame by frame and give every action its sound: steps, cloth, armour, weapons, wind, vehicles,
   impacts, the creature, breaths, crowd. (Mine: about 100 recordings, 4,627 placements.)
3. Build a timeline (`sound_timeline.csv`: time, cue, file, gain), render stems (ambience, foley, vehicles, weapons and
   explosions, creature, whooshes, music) and the mix.
4. Listen back. Typical fixes: breathing too loud, ambience too thin. Add an environment pass: the space itself
   (wind direction, distance, the size of the desert).
5. Master around -16 LUFS for a film clip, true peak below -1 dBTP. Keep the stems for your editor.
