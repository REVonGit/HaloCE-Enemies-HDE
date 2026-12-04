The Gorgon, as the Leader Overhaul Mod v1.7.1 for Halo Wars: Definitive Edition has it (ModData/art/covenant/vehicle/gorgon_01).
Halo Wars itself ships only the cut Gorgon's leftover visual definition (gorgon_01.vis.xmb in root.era): no model, no
animations. This one is the mod team's own.

  gorgon_01.ugx, gorgon_head_01.ugx     the body and the needle pod (skinned; generator/lib/hw_ugx.py reads them)
  idle_01, walk_01, jog_01, attack_01, death_01, death_02 .uax     its animations
  gorgon_01.vis                         the mod's visual definition (which model hangs on which bone)
  *_df.png, *_xf.png                    its colour maps and its team-colour mask, from the mod's 2048x2048 .ddx at 1024

Not yet converted for the pack: the two models decode, but they are not yet put together right (the pod is not on
its bone and the walk comes out garbled).
