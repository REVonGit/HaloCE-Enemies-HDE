Halo 3's Scarab sounds, out of the Master Chief Collection's halo3/fmod/pc/sfx.fsb (an FSB5 bank whose samples carry
their names; Vorbis, rebuilt as Ogg with HearthSim's python-fsb5). Each file is the bank's sample of that name.
generator/scarab_hw.py H3_SOUNDS tells which the pack uses (the cores, the shield's death and the alarm are here unused).

The Scarab's damage figures in hce_scarab.zsc are read from halo3/maps/040_voi.map's damage tags
(objects/giants/scarab/damage_effects/...; generator/lib/h3_map.py finds a tag by name).
