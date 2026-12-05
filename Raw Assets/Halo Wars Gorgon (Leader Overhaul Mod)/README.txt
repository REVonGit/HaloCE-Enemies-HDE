The Gorgon, as the Leader Overhaul Mod v1.7.1 for Halo Wars: Definitive Edition has it (ModData/art/covenant/vehicle/gorgon_01).
Halo Wars itself ships only the cut Gorgon's leftover visual definition (gorgon_01.vis.xmb in root.era): no model, no
animations. This one is the mod team's own. generator/gorgon_hw.py converts it for the Covenant pack.

  gorgon_01.ugx                         the whole walker, skinned (the mod's .vis uses this model alone)
  idle_01, walk_01, jog_01, attack_01, death_01, death_02 .uax     its animations
  gorgon_01.vis                         the mod's visual definition (its animations, and the sounds it names)
  gorgon_01_df.png, gorgon_01_xf.png    its colour map (grey) and its team-colour mask, the mod's 2176 x 1024 .ddx as lossless .png
  play_cov_spectre_heavy_needler_0, play_death_med_lowpass_0 (.wem, .ogg)
                                        Halo Wars' own sounds the .vis names (the game's Sounds.pck; hcs64's ww2ogg's decode)
