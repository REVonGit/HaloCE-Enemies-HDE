"""Check or update the shared AI scripts in the sibling standalone checkout.

Run python -B devtools/sync_standalone_ai.py to check, then use --write to
refresh these files. Review any local edits to them before regenerating.
The standalone projectile library, loot, skulls, assets and handlers stay local.
"""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "generator"))
import build_standalone


def source(path):
    return path.read_text(encoding="utf-8")


def shared_scripts(base=ROOT):
    """Adapt the shipped AI, including the squad mixin, without raw assets."""
    src = base / "packs"
    api = src / "HaloCE_Covenant/ZScript/BaseAI"
    text = source(api / "enemies_base.zsc")
    include = '#include "ZScript/BaseAI/hce_squad.zsc"\n'
    if text.count(include) != 1:
        raise ValueError("Expected a single squad include")
    text = text.replace(include, source(api / "hce_squad.zsc"))
    text = build_standalone.standalone_api(text)
    yield "Covenant", "hces_api.zsc", text

    if 'const HCE_WEAPON_PICKUPS = 0;' not in text:
        raise ValueError("Standalone must use its own loot director")

    # These scripts use pack-specific projectiles and native HDE pickups.
    # Check the adapted shots separately without overwriting local code.
    local = {"hce_gorgon.zsc", "hce_locust.zsc", "hce_projectiles.zsc",
             "hce_hde.zsc", "hce_explosives.zsc"}
    for faction in ("Covenant", "Flood", "Marines", "Sentinels"):
        folder = src / ("HaloCE_" + faction) / "ZScript/HaloCE"
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        for path in sorted(folder.glob("*.zsc")):
            if path.name in local:
                continue
            text = build_standalone.standalone_script(path.name, source(path))
            yield faction, path.name, text


def check_projectiles(standalone):
    """Verify the walker AI and the generator's standalone projectile templates."""
    core = standalone / "packs/HaloCE_Standalone_Covenant"
    for name in ("hce_gorgon.zsc", "hce_locust.zsc", "hce_projectiles.zsc"):
        shared = ROOT / "packs/HaloCE_Covenant/ZScript/HaloCE" / name
        adapted = core / "ZScript/HaloCE" / name
        generated = build_standalone.standalone_script(name, source(shared), core)
        if generated != source(adapted):
            raise ValueError(f"Review {adapted} against the generator and its standalone shot templates")


def check_options(standalone):
    """Check the shared server defaults and controls without touching local skulls."""
    base = ROOT / "packs/HaloCE_Covenant"
    core = standalone / "packs/HaloCE_Standalone_Covenant"
    expected = build_standalone.standalone_defaults(source(base / "cvarinfo.txt"))
    actual = source(core / "cvarinfo.txt")

    def defaults(text):
        return dict(re.findall(r'(?m)^\s*server\s+(?:\w+\s+)*(hces?_\w+)\s*=\s*([^;]+);', text))

    baseline = defaults(expected)
    shipped = defaults(actual)
    mismatches = [name for name, value in baseline.items() if shipped.get(name) != value]
    if mismatches or not baseline:
        raise ValueError(f"Review standalone server defaults in {core} for {mismatches}")

    def settings(text):
        return set(re.findall(r'(?:Option|Slider)\s+"[^"]+",\s*"(hces?_\w+)"', text))

    required = settings(build_standalone.standalone_menu(source(base / "menudef.hce")))
    provided = settings(source(core / "menudef.hce"))
    missing = (required - provided) | (provided - shipped.keys())
    if missing or not required:
        raise ValueError(f"Review standalone options in {core} for {sorted(missing)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", type=Path, default=ROOT.parent / "HaloCE-Enemies-Standalone")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check only (default)")
    mode.add_argument("--write", action="store_true", help="refresh all shared scripts")
    args = parser.parse_args()
    check_options(args.standalone)
    check_projectiles(args.standalone)
    pending = []
    for faction, name, text in shared_scripts():
        f = args.standalone / "packs" / ("HaloCE_Standalone_" + faction) / "ZScript/HaloCE" / name
        if source(f) != text:
            pending.append((f, text))
    for f, text in pending:
        print(("Updating " if args.write else "Out of sync ") + str(f))
        if args.write:
            newline = "\r\n" if b"\r\n" in f.read_bytes() else "\n"
            f.write_bytes(text.replace("\n", newline).encode("utf-8"))
    if not pending or args.write:
        print("Standalone AI is up to date.")
    return int(bool(pending) and not args.write)


if __name__ == "__main__":
    sys.exit(main())
