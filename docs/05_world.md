# 05 World: props, terrain, creatures, crowds

- Builders model props from code: vehicles, weapons, armour, banners, buildings, creatures. Real-world scale always.
- What they can't make well (big realistic mountains, rock formations), buy or download as models with a clear licence and
  hand them over. Write every asset into `notes/credits.md`.
- Terrain at real size (mine was almost 12 km wide), with close-up sand detail only where the camera goes.
- Run several builders at once on different areas (characters / terrain / creatures / vehicles), each in its own folder,
  sharing one GPU through a lock file. Four at once on a 12 GB card worked.
- Expect rounds: build -> sheet -> notes -> fix. Big scenes need many manual iterations; that is normal.

Real bugs I hit, so you look for them:
- One second of fire took 18 minutes to render: fake far fire, simulate only what the camera sees up close.
- Dark blotches in the sand turned out to be an old footprint baked into the ground.
- A creature that read as "a pile of rocks" or "a snake" from far away: check the silhouette at the real shot distance.
- Shiny "gold statue" riders: everything in a desert is dusty and matte.

Checkpoint per asset: a look-test sheet next to the reference frames.
