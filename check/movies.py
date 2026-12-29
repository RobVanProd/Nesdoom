"""Package ready-to-play ROMs and FCEUX text movies for personal testing."""

import argparse
import sys
from pathlib import Path
from hashlib import sha256
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verify"))
from fm2 import export


def write(folder, rom, name, source, keys):
    dest = folder / (name + ".nes")
    copyfile(rom, dest)
    for path, label in keys:
        export(
            dest,
            folder / (name + "-" + label + ".fm2"),
            name,
            (source / (path + ".pad")).read_bytes(),
            label,
        )


def build(arc, folder, hangar=None, lights=None):
    folder.mkdir(exist_ok=True, parents=True)
    inputs = ROOT / "check/inputs"
    for kind, name in [
        ("vault", "ArcFault-Vault"),
        ("meter", "ArcFault-Meter"),
        ("lit30", "ArcFault-30-Lit"),
        ("lit25", "ArcFault-25-Lit"),
        ("lit20", "ArcFault-20-Lit"),
    ]:
        tour = kind if kind in ("lit25", "lit20") else "lit30"
        movies = [(tour, "Endurance")]
        if tour == "lit30":
            movies.extend([("light", "Lamps"), ("dark", "Dark")])
        write(folder, arc / (kind + ".nes"), name, inputs / "arc", movies)
    hangar_routes = [
        ("demo", "Exit"),
        ("sweep", "All-29"),
        ("overlook", "Overlook"),
        ("corridor", "Corridor"),
    ]
    if hangar:
        write(
            folder,
            hangar,
            "Nesdoom-Hangar",
            inputs,
            hangar_routes,
        )
    if lights:
        write(
            folder,
            lights / "Nesdoom.nes",
            "Hangar-Lights",
            inputs,
            hangar_routes,
        )
        for name in ("control", "off", "tap", "pacifist"):
            copyfile(lights / "gallery" / (name + ".fm2"), folder / ("Hangar-Lights-" + name + ".fm2"))
    files = sorted(p for p in folder.iterdir() if p.suffix in (".nes", ".fm2"))
    (folder / "SHA256SUMS").write_text(
        "".join(f"{sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in files)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arc", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--hangar", type=Path)
    p.add_argument("--lights", type=Path, help="Hangar Lights folder after running check/gallery.py")
    build(**vars(p.parse_args()))
