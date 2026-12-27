"""Read the shareware IWAD, including the patch and texture formats used by E1M1."""

from hashlib import sha256
import struct
from zipfile import ZipFile, is_zipfile
from PIL import Image

EXPECTED_SHA256 = "1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771"


def read_data(path):
    if not path.is_file():
        raise ValueError(f"Missing {path}. Set WAD=/path/to/DOOM1.WAD or run 'make lab'.")
    if not is_zipfile(path):
        return path.read_bytes()
    with ZipFile(path) as archive:
        for entry in archive.namelist():
            if entry.replace("\\", "/").split("/")[-1].upper() == "DOOM1.WAD":
                return archive.read(entry)
    raise ValueError(f"No DOOM1.WAD in {path}")


class Wad:
    def __init__(self, path):
        self.data = read_data(path)
        self.sha256 = sha256(self.data).hexdigest()
        if len(self.data) < 12 or self.data[:4] != b"IWAD":
            raise ValueError("Expected a shareware DOOM1.WAD or a ZIP that contains it")
        count, offset = struct.unpack_from("<II", self.data, 4)
        if offset + count * 16 > len(self.data):
            raise ValueError("Incomplete IWAD directory")
        self.entries = list(struct.iter_unpack("<II8s", self.data[offset : offset + 16 * count]))
        self.names = [name.rstrip(b"\0").decode("ascii") for _, _, name in self.entries]
        if "E1M1" not in self.names:
            raise ValueError("The supplied IWAD has no E1M1")
        self.start = self.names.index("E1M1")
        self.palette = self.lump("PLAYPAL")[:768]

    def lump(self, name, level=False):
        i = (
            self.names.index(name, self.start + 1, self.start + 11)
            if level
            else self.names.index(name)
        )
        offset, length, _ = self.entries[i]
        if offset + length > len(self.data):
            raise ValueError(f"Incomplete lump {name}")
        return self.data[offset : offset + length]

    def records(self, name, fmt):
        return list(struct.iter_unpack(fmt, self.lump(name, level=True)))

    def patch(self, name):
        """Decode opaque runs down each column of a patch."""
        data = self.lump(name)
        w, h = struct.unpack_from("<HH", data)
        img = Image.new("RGBA", (w, h))
        pix = img.load()
        for x in range(w):
            offset = struct.unpack_from("<I", data, 8 + 4 * x)[0]
            while data[offset] != 255:
                top, length = data[offset : offset + 2]
                offset += 3
                for j, index in enumerate(data[offset : offset + length]):
                    if top + j < h:
                        pix[x, top + j] = tuple(self.palette[index * 3 : index * 3 + 3]) + (255,)
                offset += length + 1
        return img

    def texture(self, name):
        """Flats are palette indices. Wall textures use a list of patches."""
        if name in ("FLOOR4_8", "FLOOR0_1", "NUKAGE3"):
            flat = Image.frombytes("P", (64, 64), self.lump(name))
            flat.putpalette(self.palette)
            return flat.convert("RGB")
        directory = self.lump("TEXTURE1")
        patches = self.lump("PNAMES")
        count = struct.unpack_from("<I", directory)[0]
        for i in range(count):
            offset = struct.unpack_from("<I", directory, 4 + i * 4)[0]
            key, _, w, h, _, size = struct.unpack_from("<8sIhhIh", directory, offset)
            if key.rstrip(b"\0").decode("ascii") != name:
                continue
            img = Image.new("RGBA", (w, h))
            for j in range(size):
                x, y, index, _, _ = struct.unpack_from("<hhhhh", directory, offset + 22 + 10 * j)
                patch_name = patches[4 + index * 8 : 12 + index * 8].rstrip(b"\0").decode("ascii")
                img.alpha_composite(self.patch(patch_name), (x, y))
            return img.convert("RGB")
        raise ValueError(f"Missing texture {name}")
