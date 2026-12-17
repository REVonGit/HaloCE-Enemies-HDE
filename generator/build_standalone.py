#!/usr/bin/env python3
"""Standalone Halo CE enemy packs: no HaloDoom Evolved, no separate enemy-API pk3.

Takes the regular pack source trees (factions/<core|covenant|flood|sentinels|marines>, addons/digsite) and the
enemy API, and writes standalone/out/<pack>/ trees + HaloCE_Standalone_<Pack>.pk3:

  * the enemy API (HaloDoom_EnemyBase -> HCES_EnemyBase) and hces_lib.zsc go into the standalone core
  * every HDE class the enemies used is swapped for its HCES_ counterpart (projectiles, grenades, shields,
    explosions); weapon drops become Doom ammo (other mods' ammo replacements pick these up)
  * HDE's sounds, sprites and models those classes need are copied in under unique names
    (sounds HCES/..., sprites HZ**, models/hces/...), so nothing collides with HDE or other mods

    HCE_HDE_PK3=/path/to/HDE_LocalDEV.pk3 python3 build_standalone.py    # after split_factions.py and build_digsite.py

Reads factions/<pack> and addons/digsite (HCE_FACTIONS, HCE_DIG_PACK), the enemy API source (HCE_API or
api/enemies_base.zsc), standalone/hces_{lib,loot,skulls}.zsc and HDE's pk3 (or an unpacked folder of it); writes
standalone/out/<pack>/ (HCE_SA_OUT) and HaloCE_Standalone_<Pack>.pk3 beside this script (HCE_SA_PK3).
To map another HDE class, add it to CLASS_MAP (and give hces_lib.zsc the HCES_ class); a new HDE sprite or model the
ported code needs goes in SPRITES / MODELS.
"""
import os, re, shutil, sys, zipfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
HDE = os.environ.get('HCE_HDE_PK3', os.path.join(HERE, 'HDE_LocalDEV.pk3'))   # HaloDoom Evolved Local_DEV: its pk3 or unpacked folder


# The localdev mirror may be incomplete in a fresh checkout. An API that
# includes the squad mixin needs both files from the same revision.
def default_api():
    for folder in (os.path.join(HERE, 'api'),
                   os.path.join(HERE, 'addons', 'localdev', 'ZScript', 'BaseAI'),
                   os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant', 'ZScript', 'BaseAI')):
        source = os.path.join(folder, 'enemies_base.zsc')
        if not os.path.isfile(source):
            continue
        if os.path.isfile(os.path.join(folder, 'hce_squad.zsc')):
            return source
        # Older, single-file API versions have no dependency on a mixin.
        with open(source, encoding='utf-8') as stream:
            if 'ZScript/BaseAI/hce_squad.zsc' not in stream.read():
                return source
    return None


API = os.environ.get('HCE_API') or default_api()
FACTIONS = os.environ.get('HCE_FACTIONS', os.path.join(HERE, 'factions'))
DIGSITE = os.environ.get('HCE_DIG_PACK', os.path.join(HERE, 'addons', 'digsite'))
OUTDIR = os.environ.get('HCE_SA_OUT', os.path.join(HERE, 'standalone', 'out'))
PK3DIR = os.environ.get('HCE_SA_PK3', HERE)
LIB = os.path.join(HERE, 'standalone', 'hces_lib.zsc')
LOOT = os.path.join(HERE, 'standalone', 'hces_loot.zsc')
SKULLS = os.path.join(HERE, 'standalone', 'hces_skulls.zsc')
VERSION = 'version "4.15.1"\n'
# source tree key (under FACTIONS, or DIGSITE) -> the name in its pk3, HaloCE_Standalone_<name>.pk3
PACKS = {'core': 'Core', 'covenant': 'Covenant', 'flood': 'Flood', 'sentinels': 'Sentinels', 'marines': 'Marines',
         'digsite': 'Enemies_Digsite'}

# HDE class -> standalone class (word-boundary replace in every ZScript / text lump)
# Every HDE class the generated code names must be here (or inherit from a standalone class already defined in
# hces_lib.zsc), or the standalone pack fails to load for the missing class.
CLASS_MAP = {
    'HaloDoom_EnemyBase': 'HCES_EnemyBase', 'LastDamageInfo': 'HCES_LastDamageInfo', 'HaloMath': 'HCES_Math',
    'BulletCasing': 'Actor', 'ShieldProcessor': 'HCES_ShieldProcessor',
    'PlasmaGrenade_Proj': 'HCES_PlasmaGrenade', 'FragGrenade_Proj': 'HCES_FragGrenade', 'HaloGrenade_Proj': 'HCES_Grenade',
    'HaloProjectile': 'HCES_Projectile', 'HaloSlowProjectile': 'HCES_SlowProjectile',
    'HaloShotgun_Bullet': 'HCES_ShotgunPellet', 'HaloMAB_Bullet': 'HCES_ARBullet', 'HaloSidekick_Bullet': 'HCES_PistolBullet',
    'HaloSniper_Bullet': 'HCES_SniperBullet', 'HaloPlasma_Proj': 'HCES_PlasmaPistolBolt',
    'HaloChargedPlasma_Proj': 'HCES_ChargedPlasma', 'HaloPlasmaRifle_Proj': 'HCES_PlasmaRifleBolt',
    'HaloNeedler_Proj': 'HCES_Needle', 'FuelrodPlasma': 'HCES_FuelRod', 'HaloRocketProj': 'HCES_Rocket',
    'HaloFlames': 'HCES_Flame', 'PlasmaCasterProj': 'HCES_PlasmaCasterProj',
    'PlasmaCasterClusterProj': 'HCES_PlasmaCasterCluster', 'HaloCarbine_Bullet': 'HCES_CarbineBullet',
    'HaloPulseCarbine_Proj': 'HCES_PulseCarbineProj', 'HaloSpiker_Bullet': 'HCES_SpikerSpike', 'HaloNeedlerJavelin_Proj': 'HCES_Needle',
    'GravityHammerExplosion': 'HCES_HammerBlast', 'HaloNeedleProjectile': 'HCES_Needle',
    # the Marine arsenal's HDE rounds (build_pack.py MARINE_ARSENAL)
    'HaloRifle_Bullet': 'HCES_ARBullet', 'HaloCommando_Bullet': 'HCES_ARBullet', 'HaloBattleRifle_Bullet': 'HCES_ARBullet',
    'HaloDMR_Bullet': 'HCES_SniperBullet', 'HaloSMG_Bullet': 'HCES_ARBullet', 'HaloGPMG_Bullet': 'HCES_ARBullet',
    'HaloBulldog_Bullet': 'HCES_ShotgunPellet', 'HaloDBLShotgun_Bullet': 'HCES_ShotgunPellet', 'HydraMissile': 'HCES_Rocket',
    'Halo_40MM_Proj': 'HCES_FragGrenade', 'HaloStickyDetProj': 'HCES_PlasmaGrenade',
    # the regular core's nerfable explosive subclasses (hce_explosives.zsc) -> the standalone classes, which
    # already scale their blasts by DamageMultiply
    'HCE_NeedleScaled': 'HCES_Needle', 'HCE_FuelRodScaled': 'HCES_FuelRod', 'HCE_RocketScaled': 'HCES_Rocket',
    'HCE_PlasmaCasterScaled': 'HCES_PlasmaCasterProj', 'HCE_PlasmaCasterClusterScaled': 'HCES_PlasmaCasterCluster',
    'HCE_PlasmaCasterMiniScaled': 'HCES_PlasmaCasterMini', 'HCE_FragGrenade': 'HCES_FragGrenade',
    'HCE_PlasmaGrenade': 'HCES_PlasmaGrenade',
    # the Sentinel Knights' hard-light bolts (build_pack.HARDLIGHT_CODE: HDE's Scattershot bolt) -> hces_lib's own
    'HCE_HardlightBlue': 'HCES_HardlightBlue', 'HCE_HardlightGreen': 'HCES_HardlightGreen',
    'HCE_HardlightCyan': 'HCES_HardlightCyan', 'HCE_HardlightViolet': 'HCES_HardlightViolet',
}
# HDE weapon / grenade pickups: nothing in the standalone packs -- hces_loot.zsc hands out weapons, ammo,
# health and armor by what the player needs instead (the old one-to-one map is kept for reference)
DROP_TO_NONE = True
DROP_MAP = {
    'Halo_PlasmaPistol': 'Cell', 'Halo_PlasmaRifle': 'Cell', 'Halo_Needler': 'Cell', 'Halo_Carbine': 'Cell',
    'Halo_PulseCarbine': 'Cell', 'Halo_BeamRifle': 'Cell', 'Halo_Flamethrower': 'Cell', 'Halo_FuelRod': 'RocketAmmo',
    'Halo_RocketLauncher': 'RocketAmmo', 'Halo_PlasmaCaster': 'RocketAmmo', 'Halo_MA5B': 'Clip', 'Halo_Magnum': 'Clip', 'Halo_SniperRifle': 'Clip',
    'Halo_Spiker': 'Clip', 'Halo_Shotgun': 'Shell', 'Halo_GravityHammer': 'None', 'Halo_EnergySword': 'None',
    'PlasmaGrenades': 'None', 'FragGrenades': 'None',
    'Halo_LightRifle': 'Cell', 'Halo_ScatterShot': 'Shell', 'Halo_BinaryRifle': 'Cell',
}
# sprites copied from HDE, renamed to unique HZ** names
# HDE sprite prefix -> ours; hces_lib.zsc's states use the new names, so a renamed prefix needs the lib changed too
SPRITES = {'SX04': 'HZX4', 'FSH1': 'HZF1', 'IPF2': 'HZIP', 'SMOK': 'HZSM', 'L2NB': 'HZL2', 'FRAG': 'HZFG', 'PLGN': 'HZPG',
           'XTH1': 'HZT1', 'XTH2': 'HZT2', 'FSP2': 'HZFP', 'FX58': 'HZ58', 'CNFT': 'HCNF'}
# HDE model files copied into the core's models/hces/ (by basename); MODEL_OF names them per class
MODELS = ['Models/Weapons/tracer.md3', 'Models/Weapons/tracer1.tga', 'Models/Weapons/plasma.md3',
          'Models/Weapons/plasma_core.md3', 'Models/Weapons/laser.png', 'Models/Weapons/needle_crystal.MD3',
          'Models/Weapons/needle_crystal.png', 'Models/Weapons/rocket.MD3', 'Models/Weapons/rocket.png',
          'Models/Weapons/spike_shard.MD3', 'Models/Weapons/spike_shard.png', 'Models/Title/sky_sphere.md3',
          'Models/Lasers/lazer.png', 'Models/Lasers/beam_simple.md3', 'Models/Lasers/BEAM_detailed.png']
# model per standalone class (subclasses in the packs get the same entry: MODELDEF is per class)
# class -> (model file, skin file, 'x y z' scale, extra MODELDEF lines); a class derived from one of these keys gets
# the same MODELDEF block (model_and_light_defs)
MODEL_OF = {
    'HCES_Bullet': ('tracer.md3', 'tracer1.tga', '3.0 3.0 1.5', 'PITCHFROMMOMENTUM'),
    'HCES_ShotgunPellet': ('tracer.md3', 'tracer1.tga', '3.0 1.5 1.5', 'PITCHFROMMOMENTUM'),
    'HCES_SniperBullet': ('tracer.md3', 'tracer1.tga', '3.0 1.5 1.5', 'PITCHFROMMOMENTUM'),
    'HCES_PlasmaBolt': ('plasma.md3', 'laser.png', '5.0 10.0 10.0', 'USEACTORPITCH\n\tUSEACTORROLL\n\tCORRECTPIXELSTRETCH'),
    'HCES_PlasmaCore': ('plasma_core.md3', 'laser.png', '5.0 10.0 10.0', 'USEACTORPITCH\n\tUSEACTORROLL\n\tCORRECTPIXELSTRETCH'),
    'HCES_Needle': ('needle_crystal.MD3', 'needle_crystal.png', '4.0 4.0 2.5', 'PITCHFROMMOMENTUM\n\tAngleOffset 90'),
    'HCES_Rocket': ('rocket.MD3', 'rocket.png', '10.0 10.0 10.0', 'AngleOffset 90\n\tUSEACTORPITCH'),
    'HCES_SpikerSpike': ('spike_shard.MD3', 'spike_shard.png', '4.0 4.0 2.5', 'AngleOffset 90\n\tUSEACTORPITCH'),
    'HCES_Shockwave': ('sky_sphere.md3', 'lazer.png', '50.0 50.0 50.0', 'DONTCULLBACKFACES'),
    'HCE_EnemyLaser': ('beam_simple.md3', 'BEAM_detailed.png', '1.0 1.0 1.0', 'USEACTORPITCH'),   # enemy laser tracers
}
# class -> the dynamic light (LIGHT_DEFS) attached to it and its subclasses, on the frames LIGHT_FRAMES names (HCEM,
# the model frame, when unlisted)
LIGHT_OF = {'HCES_PlasmaPistolBolt': 'HCES_GreenLight', 'HCES_ChargedPlasma': 'HCES_GreenLightBig',
            'HCES_PlasmaRifleBolt': 'HCES_BlueLight', 'HCES_PulseCarbineProj': 'HCES_BlueLight',
            'HCES_Needle': 'HCES_PinkLight', 'HCES_Bullet': 'HCES_YellowLight', 'HCES_CarbineBullet': 'HCES_GreenLight',
            'HCES_FuelRod': 'HCES_GreenLightBig', 'HCES_Rocket': 'HCES_OrangeLight', 'HCES_Flame': 'HCES_OrangeLight',
            'HCES_PlasmaGrenade': 'HCES_BlueLight', 'HCES_SpikerSpike': 'HCES_OrangeLight'}
LIGHT_DEFS = '''pointlight HCES_GreenLight { color 0.1 1.0 0.3 size 40 }
pointlight HCES_GreenLightBig { color 0.1 1.0 0.3 size 72 }
pointlight HCES_BlueLight { color 0.2 0.5 1.0 size 40 }
pointlight HCES_PinkLight { color 0.9 0.2 1.0 size 24 }
pointlight HCES_YellowLight { color 1.0 0.85 0.3 size 16 }
pointlight HCES_OrangeLight { color 1.0 0.55 0.15 size 48 }
'''
LIGHT_FRAMES = {'HCES_FuelRod': 'HZFP', 'HCES_Flame': ('HZT1', 'HZT2'), 'HCES_PlasmaGrenade': 'HZPG'}


CREDITS = """Halo CE enemy packs, standalone build
=====================================
These packs run without HaloDoom Evolved. The projectile, grenade, explosion and shield code in
ZScript/HaloCE/hces_lib.zsc is ported from HaloDoom Evolved (Local_DEV branch), and the sounds (sounds/hces),
sprites (sprites/hces, renamed HZ**) and projectile models (models/hces) are copied from it. All credit for
those assets and the original code goes to the HaloDoom Evolved team. HDE was made under Microsoft's Game
Content Usage Rules; Halo is a trademark of Microsoft. Not for sale.
"""


class DirZip:
    """an unpacked HDE folder read like its pk3"""
    def __init__(self, root):
        """root: the unpacked folder; lists every file under it with '/' separators, as a zip would"""
        self.root = root
        self.files = [os.path.relpath(os.path.join(r, f), root).replace(os.sep, '/') for r, _, fs in os.walk(root) for f in fs]
    def namelist(self): return self.files
    def read(self, n): return open(os.path.join(self.root, n), 'rb').read()


def wordmap(text, mapping):
    """replace every whole-word key of mapping in text by its value (longest keys first)"""
    pat = re.compile(r'\b(' + '|'.join(sorted(map(re.escape, mapping), key=len, reverse=True)) + r')\b')
    return pat.sub(lambda m: mapping[m.group(1)], text)


def api_text():
    """the API source with its #include lines (hce_squad.zsc, beside it) pasted in: one file for hces_api.zsc"""
    t = open(API, encoding="utf-8").read()
    return re.sub(r'^#include "ZScript/BaseAI/(\w+\.zsc)"\n', lambda m: open(os.path.join(os.path.dirname(API), m.group(1)), encoding="utf-8").read(), t, flags=re.M)


def convert_text(t):
    """a ZScript or text lump from the regular packs made standalone: HDE-only mixins and the HDE-based hard-light
    classes cut out, CLASS_MAP applied, physical drops disabled (DROP_TO_NONE) or mapped (DROP_MAP), HDE sound names
    prefixed HCES/"""
    t = re.sub(r'\tmixin HCE_(Dig)?NerfMixin;\n', '', t)     # HDE-only hook; HCES projectiles keep their fire-time damage
    t = re.sub(r'\tmixin HCE_(Dig)?Lite(Plasma|PlasmaSmoke|Arcs);\n', '', t)   # HDE's plasma effects thinned out; HCES bolts are light already
    t = re.sub(r'(?s)\t\tHaloBullet\.PostBeginPlay\(\);[^\n]*\n.*?SetShade\(col\);\n', '\t\tsuper.PostBeginPlay();\n', t)
    t = re.sub(r'(?s)// the core.s HCE_LitePlasma / HCE_LitePlasmaSmoke, repeated here.*?(?=// Pulse Carbine bolts for the Elites)', '', t)
    t = re.sub(r'(?s)// the core.s HCE_NerfMixin, repeated here.*?\nmixin class HCE_DigNerfMixin\n\{.*?\n\}\n', '', t)
    # the regular core's hard-light bolt classes are built on HDE's Scattershot bolt: dropped here (hces_lib has its own)
    t = re.sub(r'(?s)\n// Forerunner hard light \(the Sentinel Knights.*?\nclass HCE_HardlightViolet : HCE_Hardlight\n\{.*?\n\}\n', '\n', t)
    t = wordmap(t, CLASS_MAP)
    if DROP_TO_NONE:
        # HCE_Drops also records the weapon an NPC is holding. Keep that
        # name for targeting, gun limits, Flood hosts, kit and squad roles.
        # Standalone supplies Doom items via HCES_LootHandler. Remove only
        # physical pickups, never quoted names used in tactical comparisons.
        t = t.replace('const HCE_WEAPON_PICKUPS = 1;', 'const HCE_WEAPON_PICKUPS = 0;')
        t = re.sub(r'(\.HCE_Drops\s+"[^"]+"\s*,\s*)"[^"]+"', r'\1"None"', t)
        t = re.sub(r'(\.HCE_ArmWeapon\s+|HCE_LimbReplacement\(int limb\)[^\n"]*return )"[^"]+"',
                   r'\1"None"', t)
    else:
        t = re.sub(r'"(' + '|'.join(DROP_MAP) + r')"', lambda m: f'"{DROP_MAP[m.group(1)]}"', t)
    t = re.sub(r'(?<!HCES/)\b(Halo|Shield)/', r'HCES/\1/', t)          # HDE sound names -> our copies
    return t


def standalone_api(text):
    """The raw build and the script-only refresh share the same API conversion."""
    text = convert_text(text)
    # Standalone fires beams in the bolts themselves. Keep the welder optional.
    text = re.sub(r'\t\t// \(the beams: the Light Rifle.*?\n\t\t\}\n(?=\t\tstatic const Name HDE\[\])',
                  "\t\t// (the beams: the Standalone's Light Rifle and Binary Rifle bolts draw their own, hces_mpfx.zsc)\n",
                  text, flags=re.S)
    if 'LSR_BinaryRifle(' in text:
        raise ValueError("Check standalone beam handling")
    return text.replace('let em = Spawn("WeldingParticleEmitter",',
                        "Name wn = 'WeldingParticleEmitter'; class<Actor> wc = wn; let em = !wc ? null : Spawn(wc,")


def standalone_effects():
    """Reuse the standalone edition's own particle library and textures when present."""
    sibling = Path(HERE).parents[1] / 'HaloCE-Enemies-Standalone/packs/HaloCE_Standalone_Covenant'
    source = os.environ.get('HCE_SA_CORE')
    core = Path(source) if source else sibling
    if not source and not (core / 'ZScript/HaloCE/hces_mpfx.zsc').is_file():
        return None
    for name in ('ZScript/HaloCE/hces_mpfx.zsc', 'ZScript/HaloCE/hces_lib.zsc',
                 'ZScript/HaloCE/hce_projectiles.zsc', 'sprites/H4SPA0.png'):
        if not (core / name).is_file():
            raise FileNotFoundError(core / name)
    if not any((core / 'graphics/hcesmp').glob('*.png')):
        raise FileNotFoundError(core / 'graphics/hcesmp')
    return core


def copy_effects(core, dst):
    dst = Path(dst)
    for name in ('ZScript/HaloCE/hces_mpfx.zsc', 'sprites/H4SPA0.png'):
        (dst / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(core / name, dst / name)
    out = dst / 'graphics/hcesmp'
    out.mkdir(parents=True, exist_ok=True)
    for source in sorted((core / 'graphics/hcesmp').glob('*.png')):
        shutil.copyfile(source, out / source.name)


def standalone_script(name, source, effects=None):
    """Retain common AI, including walker ranks, around standalone-only shots."""
    text = convert_text(source)
    if name == 'hce_flood_crawl.zsc':
        return re.sub(r'^\t\tHCES_SlowProjectile\.Speed_MPS 104;[^\n]*\n', '', text, flags=re.M)
    templates = Path(HERE) / 'standalone'
    if name == 'hce_projectiles.zsc':
        if 'class HCE_BallistaNeedle :' in text:
            start = text.index('class HCE_BallistaNeedle :')
            end = text.index('\n}', text.index('class HCE_Needle :', start)) + 2
            shots = (templates / 'ballista.zs').read_text(encoding='utf-8')
            text = text[:start] + shots.rstrip() + text[end:]
        # The two HDE beam actors need LSR_BinaryRifle. In standalone the
        # bolts use the local particle library or ordinary hard-light shots.
        text = re.sub(r"\n// the Binary Rifle's beam for an enemy.*?\nclass HCE_MPBinaryCore :[^\n]*\n\{.*?\n\}\n",
                      '', text, flags=re.S)
        if 'LSR_BinaryRifle' in text:
            raise ValueError('Check the HDE-only projectile classes')
        if effects:
            local = (effects / 'ZScript/HaloCE/hce_projectiles.zsc').read_text(encoding='utf-8')
            for bolt in ('HCE_BinaryRifleBolt', 'HCE_LightRifleBolt'):
                marker = 'class ' + bolt + ' :'
                if marker not in text:
                    continue
                end = text.index('\n}', text.index(marker))
                start = local.index(marker)
                body = local[start:local.index('\n}', start)]
                tick = re.search(r'\n(?:\t//[^\n]*\n)*\toverride void Tick\(\)\n\t\{.*?\n\t\}', body, re.S)
                tick = tick.group(0) if tick else ''
                if 'HCES_MP.Beam(' not in tick or 'override void Tick()' not in tick:
                    raise ValueError('Check the standalone beam implementation for ' + bolt)
                text = text[:end] + tick + text[end:]
    elif name in ('hce_gorgon.zsc', 'hce_locust.zsc'):
        walker, last = ('Gorgon', 'GorgonSplinter') if name == 'hce_gorgon.zsc' else ('Locust', 'LocustShrapnel')
        start = text.index('\n}', text.index('class HCE_' + walker + 'Ultra :')) + 2
        end = text.index('\n}', text.index('class HCE_' + last + ' :', start)) + 2
        shots = (templates / (walker.lower() + '_shots.zs')).read_text(encoding='utf-8')
        if not effects:
            # The minimal standalone library predates the particle effects.
            shots = re.sub(r'^\t\tHCES_PlasmaBolt\.(?:Head|Smoke) .*\n', '', shots, flags=re.M)
        text = text[:start] + '\n\n' + shots.rstrip() + text[end:]
    return text


def class_tree(texts):
    """class -> parent over all given ZScript sources"""
    par = {}
    for t in texts:
        for m in re.finditer(r'^\s*class\s+(\w+)\s*(?::\s*(\w+))?', t, re.M):
            par[m.group(1)] = m.group(2)
    return par


def ancestor_in(cls, par, keys):
    """the first class up cls's parent chain (par: class -> parent) that is in keys, or None"""
    seen = 0
    while cls and seen < 50:
        if cls in keys: return cls
        cls = par.get(cls); seen += 1
    return None


# ---------------------------------------------------------------- HDE sound resolution
class Sounds:
    """HDE's SNDINFO read from its pk3 (z: a ZipFile or DirZip): every logical name's definition (a file, a $random
    set or an $alias) and its $volume / $limit / ... extras, so a wanted sound can be followed down to the files to
    copy (emit)"""
    def __init__(self, z):
        """parse sndinfo.txt in z into self.defs {name: ('file' | 'random' | 'alias', refs)} and self.extra"""
        self.z = z
        self.names = {n.lower(): n for n in z.namelist()}
        self.base, self.ambiguous = {}, set()
        for n in z.namelist():
            b = os.path.splitext(n.split('/')[-1])[0].lower()
            if n.lower().startswith('sounds/') and self.base.setdefault(b, n) != n:
                self.ambiguous.add(b)
        self.defs, self.extra = {}, {}
        src = z.read(next(n for n in z.namelist() if n.lower() == 'sndinfo.txt')).decode('utf-8', 'replace')
        src = re.sub(r'/\*.*?\*/', '', src, flags=re.S)
        for line in src.split('\n'):
            line = line.split('//')[0].strip()
            if not line: continue
            m = re.match(r'\$random\s+(\S+)\s*\{([^}]*)\}', line, re.I)
            if m: self.defs[m.group(1).lower()] = ('random', m.group(2).split()); continue
            m = re.match(r'\$alias\s+(\S+)\s+(\S+)', line, re.I)
            if m: self.defs[m.group(1).lower()] = ('alias', [m.group(2)]); continue
            m = re.match(r'\$(volume|limit|attenuation|rolloff|pitchshift|singular)\s+(\S+)(.*)', line, re.I)
            if m: self.extra.setdefault(m.group(2).lower(), []).append((m.group(1), m.group(3).strip())); continue
            if line.startswith('$'): continue
            m = re.match(r'(\S+)\s+"?([^"]+?)"?\s*$', line)
            if m: self.defs[m.group(1).lower()] = ('file', [m.group(2)])

    def lump(self, ref):
        """the zip entry an SNDINFO file reference names (full path, or by bare name under sounds/), or None"""
        r = ref.replace('\\', '/').lower()
        if r in self.names: return self.names[r]
        return self.base.get(os.path.splitext(r.split('/')[-1])[0])

    def emit(self, wanted, sound_dir):
        """wanted: HDE logical names -> (sndinfo lines with HCES/ names, files to copy {zip name: pack path})"""
        lines, files, done, missing = [], {}, set(), []
        def walk(name):
            """emit the HDE sound name and, recursively, what its $random / $alias refers to; appends to lines, files
            and missing; returns whether anything usable was found for it"""
            k = name.lower()
            if k in done: return True
            d = self.defs.get(k)
            # A random group may name a bare sound with no alias, e.g.
            # MA5B_LOW4. Only resolve an exact, unambiguous file stem.
            if not d and k in self.base and k not in self.ambiguous:
                d = ('file', [self.base[k]])
            if not d: missing.append(name); return False
            done.add(k)
            kind, refs = d
            if kind == 'file':
                src = self.lump(refs[0])
                if not src: missing.append(f'{name} ({refs[0]})'); return False
                dst = f'{sound_dir}/' + src.split('/', 1)[1].lower() if '/' in src else f'{sound_dir}/{src.lower()}'
                files[src] = dst
                lines.append(f'HCES/{name} "{dst}"')
            else:
                ok = [r for r in refs if walk(r)]
                if not ok: return False
                lines.append(f'$random HCES/{name} {{ {" ".join("HCES/" + r for r in ok)} }}' if kind == 'random'
                             else f'$alias HCES/{name} HCES/{ok[0]}')
            for cmd, rest in self.extra.get(k, []):
                lines.append(f'${cmd} HCES/{name} {rest}')
            return True
        for w in wanted: walk(w)
        return lines, files, missing


# Halo's skulls, enemy side (hces_skulls.zsc; HaloDoom Evolved has its own): CVar suffix, menu name, what it does
# (each row becomes a 'server bool hces_skull_<suffix>' CVar and an Options > Halo CE Skulls line; the behaviour
# itself is in hces_skulls.zsc, keyed by the same suffix)
SKULL_LIST = [('gruntbirthdayparty', 'Grunt Birthday Party', 'Headshot kills burst into confetti.'),
              ('gruntfuneral', 'Grunt Funeral', 'Grunts explode when they die.'),
              ('zombiefuneral', 'Zombie Funeral', 'The Flood and zombies explode when they die.'),
              ('mythic', 'Mythic', 'Enemies have twice the health and shields.'),
              ('thunderstorm', 'Thunderstorm', 'Enemies come one rank up.'),
              ('anger', 'Anger', 'Enemies fire faster and pause less.'),
              ('catch', 'Catch', 'Enemies throw grenades twice as often.'),
              ('toughluck', 'Tough Luck', 'Enemies always dodge.'),
              ('ghost', 'Ghost', 'Enemies never flinch.'),
              ('assassins', 'Assassins', 'Every enemy wears active camo.'),
              ('famine', 'Famine', 'Enemies leave half the loot.'),
              ('bandana', 'Bandana', 'Infinite ammo.')]


# ---------------------------------------------------------------- build
def standalone_defaults(t):
    """a plain Doom player has no energy shield: a slightly stronger default projectile nerf"""
    return re.sub(r'(server float hce_nerf_projectiles = )[\d.]+;', r'\g<1>0.3;', t)


def standalone_menu(text):
    """Keep shared AI, gore and performance settings, with Doom's loot controls."""
    text = re.sub(HDE_ONLY_MENU, '', text)
    text = re.sub(r'\tSlider "[^"]+", "hce_humanweapons",[^\n]*\n(?:\tStaticText [^\n]*\n){2}', '', text)
    return text.replace('\tOption "Drop weapons", "hce_dropweapons", "OnOff"',
                        '\tSlider "Loot amount", "hces_loot", 0, 2, 0.1, 1\n'
                        '\tOption "Drop Doom weapons", "hces_loot_weapons", "OnOff"')


def copytree_text(src, dst, effects=None):
    """copy a pack source tree and convert its text lumps in place (ZScript, the def lumps, cvarinfo with the
    standalone defaults, menudef minus the HDE-only options)"""
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('.loudened.json'))
    for root, _, fs in os.walk(dst):
        for f in fs:
            p = os.path.join(root, f)
            low = f.lower()
            if low.endswith(('.zsc', '.txt')) or low.split('.')[0] in ('modeldef', 'gldefs', 'sndinfo', 'mapinfo', 'cvarinfo'):
                value = Path(p).read_text(encoding='utf-8', errors='replace')
                t = standalone_script(low, value, effects) if low.endswith('.zsc') else convert_text(value)
                if low.startswith('cvarinfo'): t = standalone_defaults(t)
                Path(p).write_text(t, encoding='utf-8')
            elif low.startswith('menudef'):                 # HaloDoom Evolved's options mean nothing without HDE
                t = Path(p).read_text(encoding='utf-8')
                Path(p).write_text(standalone_menu(t), encoding='utf-8')


# menu lines for options that only work with HaloDoom Evolved (its weapon presets)
HDE_ONLY_MENU = r'\tOption "Follow HDE\'s weapon preset".*\n\tStaticText "Enemies only carry guns the HaloDoom game type spawns.", 1\n'


def model_and_light_defs(pack_texts, lib_par):
    """MODELDEF / GLDEFS entries for every class in these sources that derives from a modelled HCES class"""
    par = dict(lib_par); par.update(class_tree(pack_texts))
    mine = list(class_tree(pack_texts))
    md, gl = [], []
    for cls in mine:
        a = ancestor_in(cls, par, MODEL_OF)
        if a:
            mdl, skin, sc, extra = MODEL_OF[a]
            md.append(f'Model {cls}\n{{\n\tPath "models/hces"\n\tModel 0 "{mdl}"\n\tSkin 0 "{skin}"\n\tScale {sc}\n\t{extra}\n'
                      f'\tFrameIndex HCEM A 0 0\n}}\n')
        l = ancestor_in(cls, par, LIGHT_OF)
        if l:
            fr = LIGHT_FRAMES.get(l, 'HCEM')
            fr = fr if isinstance(fr, tuple) else (fr,)
            gl.append(f'object {cls}\n{{\n' + ''.join(f'\tframe {f} {{ light {LIGHT_OF[l]} }}\n' for f in fr) + '}\n')
    return md, gl


def build():
    """build every standalone tree and pk3 (OUTDIR wiped first): each source pack copied and converted, the core
    given the API, the lib, loot and skulls, HDE's models and sprites and the skull options; every pack its MODELDEF /
    GLDEFS entries; then the HDE sounds the code and lumps name are resolved and copied into the core; then zipped"""
    effects = standalone_effects()
    if effects and (effects.resolve() == Path(OUTDIR).resolve() or Path(OUTDIR).resolve() in effects.resolve().parents):
        raise ValueError('Standalone effects source must be outside the build output')
    if os.path.exists(OUTDIR): shutil.rmtree(OUTDIR)
    os.makedirs(OUTDIR)
    z = DirZip(HDE) if os.path.isdir(HDE) else zipfile.ZipFile(HDE)
    library = effects / 'ZScript/HaloCE/hces_lib.zsc' if effects else Path(LIB)
    lib = library.read_text(encoding='utf-8')
    lib_par = class_tree([lib])
    sources = {k: os.path.join(FACTIONS, k) for k in ('core', 'covenant', 'flood', 'sentinels', 'marines')}
    sources['digsite'] = DIGSITE
    sounds_used = set()
    for key, src in sources.items():
        if not os.path.isdir(src): print('skip (not built):', src); continue
        dst = os.path.join(OUTDIR, key)
        copytree_text(src, dst, effects)
        zs_dir = os.path.join(dst, 'ZScript', 'HaloCE')
        texts = [(Path(r) / f).read_text(encoding='utf-8') for r, _, fs in os.walk(dst) for f in fs if f.endswith('.zsc')]
        if key == 'core':
            api = standalone_api(api_text())
            (Path(zs_dir) / 'hces_api.zsc').write_text(api, encoding='utf-8')
            shutil.copy(library, os.path.join(zs_dir, 'hces_lib.zsc'))
            if effects:
                copy_effects(effects, dst)
            shutil.copy(LOOT, os.path.join(zs_dir, 'hces_loot.zsc'))
            shutil.copy(SKULLS, os.path.join(zs_dir, 'hces_skulls.zsc'))
            mi = open(os.path.join(dst, 'mapinfo.txt')).read()
            mi = mi.replace('AddEventHandlers = "HCE_ReplaceHandler"', 'AddEventHandlers = "HCE_ReplaceHandler", "HCES_LootHandler", "HCES_SkullHandler"')
            open(os.path.join(dst, 'mapinfo.txt'), 'w').write(mi)
            with open(os.path.join(dst, 'cvarinfo.txt'), 'a') as cf:
                cf.write('server float hces_loot = 1.0;           // standalone loot: 0 = enemies drop nothing, 1 = balanced, 2 = generous\n'
                         'server bool hces_loot_weapons = true;    // standalone loot: enemies can drop Doom weapons the player is missing\n'
                         + ''.join(f'server bool hces_skull_{k} = false;    // skull: {d}\n' for k, _, d in SKULL_LIST))
            with open(os.path.join(dst, 'menudef.hce'), 'a') as mf:      # Options > Halo CE Skulls
                mf.write('\nAddOptionMenu "OptionsMenu"\n{\n\tSubmenu "Halo CE Skulls", "HCES_Skulls"\n}\n\nOptionMenu "HCES_Skulls"\n{\n\tTitle "Halo CE Skulls"\n'
                         + ''.join(f'\tOption "{t}", "hces_skull_{k}", "OnOff"\n\tStaticText "{d}", 1\n' for k, t, d in SKULL_LIST) + '}\n')
            zt = open(os.path.join(dst, 'zscript.txt')).read()
            zt = zt.replace('// Needs HaloDoom_EnemyBase from HCE_EnemyAPI_LocalDEV.pk3 (loaded before this file); add any faction packs after it.',
                            '// Standalone: carries the enemy API and the HDE-derived projectiles/effects; needs no other pk3.')
            zt = zt.replace('// Needs HCES_EnemyBase from HCE_EnemyAPI_LocalDEV.pk3 (loaded before this file); add any faction packs after it.',
                            '// Standalone: carries the enemy API and the HDE-derived projectiles/effects; needs no other pk3.')
            zt = zt.replace('#include "ZScript/HaloCE/hce_explosives.zsc"\n', '')   # HDE-only; hces_lib has its own
            zt = zt.replace('#include "ZScript/HaloCE/hce_hde.zsc"\n', '')          # HDE-only: reads HDE's dropped guns
            for lf in ('modeldef.hce_lasers', 'modeldef.hce_needles'):   # HDE's paths: the standalone entries come from MODEL_OF
                lm = os.path.join(dst, lf)
                if os.path.exists(lm): os.remove(lm)
            ex = os.path.join(zs_dir, 'hce_explosives.zsc')
            if os.path.exists(ex): os.remove(ex)
            hx = os.path.join(zs_dir, 'hce_hde.zsc')
            if os.path.exists(hx): os.remove(hx)
            zt = re.sub(r'(#include "ZScript/HaloCE/hce_projectiles.zsc")',
                        '#include "ZScript/HaloCE/hces_api.zsc"\n#include "ZScript/HaloCE/hces_lib.zsc"\n#include "ZScript/HaloCE/hces_loot.zsc"\n#include "ZScript/HaloCE/hces_skulls.zsc"\n\\1', zt)
            if effects:
                include = '#include "ZScript/HaloCE/hces_lib.zsc"'
                zt = zt.replace(include, include + '\n#include "ZScript/HaloCE/hces_mpfx.zsc"')
            open(os.path.join(dst, 'zscript.txt'), 'w').write(zt)
            texts += [api, lib, open(SKULLS).read()]
            # assets: models, sprites
            md_dir = os.path.join(dst, 'models', 'hces'); os.makedirs(md_dir, exist_ok=True)
            for m in MODELS:
                real = next(n for n in z.namelist() if n.lower() == m.lower())
                open(os.path.join(md_dir, os.path.basename(m)), 'wb').write(z.read(real))
            sp_dir = os.path.join(dst, 'sprites', 'hces'); os.makedirs(sp_dir, exist_ok=True)
            n_spr = 0
            for n in z.namelist():
                b = n.split('/')[-1]
                if not n.lower().startswith('sprites/') or len(b) < 6 or b[:4].upper() not in SPRITES: continue
                new = SPRITES[b[:4].upper()] + b[4:]
                open(os.path.join(sp_dir, new), 'wb').write(z.read(n)); n_spr += 1
            open(os.path.join(dst, 'gldefs.hces_lights'), 'w').write('// standalone projectile lights\n' + LIGHT_DEFS)
            open(os.path.join(dst, 'CREDITS_STANDALONE.txt'), 'w').write(CREDITS)
            print('core: models', len(MODELS), 'sprites', n_spr)
        # per-pack model / light entries for HCES-derived classes
        own = [(Path(r) / f).read_text(encoding='utf-8') for r, _, fs in os.walk(zs_dir) for f in fs if f.endswith('.zsc')]
        md, gl = model_and_light_defs(own, lib_par)
        if md: open(os.path.join(dst, f'modeldef.hces_{key}'), 'w').write(f'// standalone: projectile models ({key})\n' + '\n'.join(md))
        if gl: open(os.path.join(dst, f'gldefs.hces_{key}'), 'w').write(f'// standalone: projectile lights ({key})\n' + '\n'.join(gl))
        for t in texts:
            sounds_used.update(re.findall(r'"HCES/((?:Halo|Shield|Needler|Ricochet)/[^"]+)"', t))
        for r, _, fs in os.walk(dst):
            for f in fs:
                if f.lower().startswith('sndinfo'):
                    for line in open(os.path.join(r, f)):
                        sounds_used.update(re.findall(r'HCES/((?:Halo|Shield)/\S+)', line))
    # HDE sounds -> core
    lib_snd = re.findall(r'"HCES/([^"]+)"', lib)
    sounds_used.update(lib_snd)
    snd = Sounds(z)
    lines, files, missing = snd.emit(sorted(sounds_used), 'sounds/hces')
    core = os.path.join(OUTDIR, 'core')
    for src, dstp in files.items():
        p = os.path.join(core, dstp); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(z.read(src))
    open(os.path.join(core, 'sndinfo.hces_hde'), 'w').write(
        '// HaloDoom Evolved sounds used by the enemies and their projectiles (copied, renamed HCES/...)\n' + '\n'.join(lines) + '\n')
    print('sounds', len(sounds_used), 'files', len(files), 'missing', missing)
    # pk3s
    for key, name in PACKS.items():
        d = os.path.join(OUTDIR, key)
        if not os.path.isdir(d): continue
        out = os.path.join(PK3DIR, f'HaloCE_Standalone_{name.replace("Enemies_", "")}.pk3')
        if os.path.exists(out): os.remove(out)
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for r, _, fs in os.walk(d):
                for f in sorted(fs):
                    p = os.path.join(r, f); zf.write(p, os.path.relpath(p, d))
        print(f'{os.path.basename(out)}: {os.path.getsize(out) / 1e6:.1f} MB')


if __name__ == '__main__':
    build()
