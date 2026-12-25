#!/usr/bin/env python3
"""Check the firmware files here against ASMedia's originals, or build them yourself.

    python3 build_images.py ORIGINALS             # build every image in memory and compare it with the file in firmware/
    python3 build_images.py ORIGINALS OUTPUT      # the same, and write the images to the new folder OUTPUT

ORIGINALS is a folder with ASMedia's unchanged firmware files. Their names do not matter, they are found by their
SHA-256. README.md says where to get them. The program prints every byte that differs from the original.
It also works if there are no files in firmware/: the right SHA-256 of every image is written in this program.
It never overwrites a file. Exit code: 0 all eight images are right, 1 something is wrong or an original is missing,
2 wrong usage.
"""
from hashlib import sha256
from pathlib import Path
import struct
import sys
import zlib

HERE = Path(__file__).resolve().parent
PROGRAM_SIZE = 0x8000                       # the 8051 program inside an image
IMAGE_SIZES = (0x20000, 0x40000)
FIELDS = [(0x11C, 4), (0x12F, 1), (0x238, 4), (0x248, 4), (0x2FF, 1)]       # the checksums that depend on the program

# release: SHA-256 of ASMedia's file
ORIGINALS = {
    "201105": "554f106c2fea5a5174a3f452a23537786a64cf551ae20518f36fbccff2647a18",
    "211108": "85ebea4c832a844f571b0d40113993cb752a104ff5b5fbb50429d644809a153c",
    "221118-0000": "9ec0293ce40961f6af184ce80d948c8e8fe81b6b31fac9516ca10ce6d7d00a1c",
    "241025-05": "8d7e9fb1c8239649a9f4c0725ca0e73558ed1dd523f7cb4b30299782eb327dd5",
    "241224": "a693d686a91af75a30e7194cc8a08563753a62580f33e4b003efa36b2553430c",
    "250613": "8dfc1d280143465ef1347726edcb6db33d32f01d17df79ceb086455857e23246",
}


def start_wait(address):
    """ASMedia's own wait before the first command to a drive: MOV R7,#low; MOV R6,#high, then a call of the wait
    routine. 800 ticks become 6,000. One tick is about 1 ms."""
    return [("wait before the first command to a drive, 800 -> 6000 ticks",
             address, bytes.fromhex("7f207e03"), bytes((0x7F, 6000 & 255, 0x7E, 6000 >> 8)))]


def six_ports(moved=0):
    """Show the six real ports instead of 30. Addresses of release 211108; 221118 has the same code ten bytes later.
    The number of ports and the list of ports must fit together, and the number is the same code for all five chips
    in the table, so all five rows change."""
    return [("number of ports, 4 x N + 8 -> N", 0x4DE8 + moved, bytes.fromhex("25e025e02407"), bytes.fromhex("140000000000")),
            ("no extra ports, row of the ASM1062", 0x5282 + moved, bytes.fromhex("ff0000"), bytes(3)),
            ("no extra ports, row of the ASM1064", 0x528B + moved, bytes.fromhex("ffff00"), bytes(3)),
            ("no extra ports, row of the ASM1164", 0x5294 + moved, bytes.fromhex("ffff00"), bytes(3)),
            ("no extra ports, row of the ASM1165", 0x529D + moved, bytes.fromhex("ffff0f"), bytes(3)),
            ("no extra ports, row of the ASM1166", 0x52A6 + moved, bytes.fromhex("ffffff"), bytes(3))]


# file in firmware/: (release, [(what, address in the program, old bytes, new bytes)], SHA-256)
IMAGES = {
    "ASM1166_winraid_221118-0000_6ports_start6s.ROM": (
        "221118-0000", start_wait(0x1E39) + six_ports(10), "086979dd9e230633e6e88fd91ae0f030dd77cd3fffbd5da798ab86018c3b35b0"),
    "ASM1166_winraid_221118-0000_start6s.ROM": (
        "221118-0000", start_wait(0x1E39), "f758dc43439dd6934957ec8bbaf3ae55e26f32f87ed5823c9b3163ff6fc655a3"),
    "ASM1166_radxa_241025-05_start6s.ROM": (
        "241025-05", start_wait(0x1E39), "aab047974319d847b477a12360e83484ddc9176b079fee5bad45049880f85921"),
    "ASM1166_station-drivers_241224_start6s.ROM": (
        "241224", start_wait(0x1E39), "4fa944da8b7167168c0be432d4820b80b576c0cc4559e0324bd1a9b422543a80"),
    "ASM1166_topton_250613_start6s.ROM": (
        "250613", start_wait(0x1E39), "435427a401e327f5e69707d95c8f12291d9a2624be4537296c8977f7fa4b5774"),
    "max-2tb-disks/ASM1166_silverstone_211108_6ports_start6s_MAX-2TB-DISKS.ROM": (
        "211108", start_wait(0x1E39) + six_ports(), "8947c26141e4248e8c90420d316603d1fa10b11f4c10c029f2bd8de4dc9a0e8e"),
    "max-2tb-disks/ASM1166_silverstone_211108_start6s_MAX-2TB-DISKS.ROM": (
        "211108", start_wait(0x1E39), "7e3b9168abc37b4ea2cf3823e9f6cf769fc126744afd632e69ffac7454c741d4"),
    "max-2tb-disks/ASM1166_winraid_201105_start6s_MAX-2TB-DISKS.ROM": (
        "201105", start_wait(0x1E7B), "96f1c8eebe4f25b4d161da33f5feeec5936d4ffd3eecd5ccf3d60a5758bdb21f"),
}


class Wrong(Exception):
    """An image is not what it should be."""


def need(condition, text):
    if not condition:
        raise Wrong(text)


def find_originals(folder):
    """{release: image} for every known original in the folder."""
    release_of, found = {digest: release for release, digest in ORIGINALS.items()}, {}
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.stat().st_size in IMAGE_SIZES:
            data = path.read_bytes()
            release = release_of.get(sha256(data).hexdigest())
            if release:
                found[release] = data
    return found


def build(original, edits):
    """Change the program, then the five checksums that depend on it. Their order matters."""
    image = bytearray(original)
    program = struct.unpack_from("<I", image)[0]
    for what, address, old, new in edits:
        at = program + address
        need(len(old) == len(new) and image[at:at + len(old)] == old, f"{what}: the original has other bytes at {at:#07x}")
        image[at:at + len(new)] = new
    crc = zlib.crc32(image[program:program + PROGRAM_SIZE])
    struct.pack_into(">I", image, 0x11C, crc)                               # first copy, big-endian
    image[0x12F] = sum(image[0x100:0x12F]) & 0xFF                           # covers 11C
    struct.pack_into("<I", image, 0x238, zlib.crc32(image[0x100:0x200]))    # covers 11C and 12F
    struct.pack_into("<I", image, 0x248, crc)                               # second copy, little-endian
    image[0x2FF] = sum(image[0x200:0x2FF]) & 0xFF                           # covers 238 and 248
    return bytes(image)


def crc_bitwise(data):
    """CRC-32 without zlib, so that the check does not repeat the builder's own step."""
    value = 0xFFFFFFFF
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = value >> 1 ^ (0xEDB88320 if value & 1 else 0)
    return value ^ 0xFFFFFFFF


def problems(image):
    """Check an image using only the addresses stored in it. Returns what is wrong, or an empty list."""
    wrong = []
    entries = [struct.unpack_from("<III", image, at) for at in (0x220, 0x230, 0x240)]
    for label, (start, size, stored) in zip(("drivers for the PC", "header", "program"), entries):
        if not 0 < size <= len(image) - start:
            wrong.append(f"{label}: outside the file")
        elif crc_bitwise(image[start:start + size]) != stored:
            wrong.append(f"{label}: wrong CRC")
    if struct.unpack_from(">III", image, 0x114) != entries[2]:
        wrong.append("program: the two copies of address, size and CRC differ")
    if struct.unpack_from("<I", image)[0] != entries[2][0]:
        wrong.append("program: wrong address at the start of the file")
    if struct.unpack_from("<I", image, 0x2F4)[0] != len(image):
        wrong.append("wrong file size")
    wrong += [f"wrong byte sum at {end:#x}" for start, end in ((0x100, 0x12F), (0x200, 0x2FF))
              if sum(image[start:end]) & 0xFF != image[end]]
    return wrong


def check(original, image, edits, expected):
    """Raise Wrong unless the image is right. Returns the changed places as [(what, file offset, old, new)]."""
    need(not problems(original), f"the original is damaged: {problems(original)}")
    need(not problems(image), f"the new image is damaged: {problems(image)}")
    program = struct.unpack_from("<I", original)[0]
    places = [(what, program + address, len(old)) for what, address, old, _ in edits]
    places += [("checksum", at, size) for at, size in FIELDS]
    allowed = {at + i for _, at, size in places for i in range(size)}
    need(len(original) == len(image), "the size changed")
    need(all(a == b or at in allowed for at, (a, b) in enumerate(zip(original, image))), "a byte changed that should not")
    need(sha256(image).hexdigest() == expected, "the SHA-256 is not the expected one")
    return [(what, at, original[at:at + size], image[at:at + size]) for what, at, size in places]


def main(arguments):
    if len(arguments) not in (1, 2) or arguments[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    folder, output = Path(arguments[0]), Path(arguments[1]) if len(arguments) == 2 else None
    if not folder.is_dir():
        print(f"{folder} is not a folder", file=sys.stderr)
        return 2
    if output:
        if output.exists():
            print(f"{output} exists already. Give the name of a new folder.", file=sys.stderr)
            return 2
        try:
            output.mkdir(parents=True)
        except OSError as error:
            print(f"cannot create the folder {output}: {error.strerror}", file=sys.stderr)
            return 2
    originals = find_originals(folder)
    not_right = compared = 0
    for name, (release, edits, expected) in IMAGES.items():
        print(name)
        if release not in originals:
            print(f"  NOT CHECKED: no original of release {release} in {folder}\n    needed: SHA-256 {ORIGINALS[release]}\n")
            not_right += 1
            continue
        try:
            original = originals[release]
            image = build(original, edits)
            print(f"  built from release {release}. Changed places, as offsets in the file:")
            for what, at, old, new in check(original, image, edits, expected):
                print(f"    0x{at:05X}  {old.hex(' ')} -> {new.hex(' ')}  {what}")
            print(f"  nothing else changed, all checksums are right\n  SHA-256 {expected}")
            if output:
                target = output / name
                target.parent.mkdir(exist_ok=True)
                with open(target, "xb") as handle:
                    handle.write(image)
                print(f"  written to {target}")
            published = HERE / "firmware" / name
            if published.exists():
                need(published.read_bytes() == image, "THE FILE IN firmware/ IS DIFFERENT. Do not use it.")
                print("  the file in firmware/ is the same\n")
                compared += 1
            else:
                print("  the file is not in firmware/, nothing to compare\n")
        except Wrong as error:
            print(f"  WRONG: {error}\n")
            not_right += 1
    print(f"{len(IMAGES) - not_right} of {len(IMAGES)} images are right, {compared} of them were compared with the file in firmware/")
    return 1 if not_right else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
