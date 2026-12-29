from pathlib import Path
from argparse import ArgumentParser
from portals.rom import build

if __name__ == "__main__":
    p = ArgumentParser(description="Build E1M1 sectors from the supplied shareware WAD")
    p.add_argument("wad", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--lights", action="store_true", help="Build the alternate Hangar lighting edition")
    a = p.parse_args()
    build(a.out, a.wad, lights=a.lights)
