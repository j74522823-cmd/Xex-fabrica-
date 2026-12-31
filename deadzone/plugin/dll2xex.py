#!/usr/bin/env python3
"""ELF do plugin -> XEX de DLL de sistema, reaproveitando o elf2xex.py do xsdk.
Uso: dll2xex.py <pasta tools do xsdk> <plugin.elf> <plugin.xex>"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import elf2xex as x

x.IMAGE_BASE = 0x91D80000
x.PAGE_BYTES = 0x1000            # regiao 0x9xxxxxxx usa paginas de 4 KB
x.PE_EXECUTABLE_IMAGE |= 0x2000  # DLL
MODULE_DLL = 0x0A                # o mesmo de plugins que funcionam (XenonFPS)
IMAGE_4KB_PAGES = 0x10000000

entry, sections = x.read_elf(Path(sys.argv[2]).read_bytes())
image, runs = x.build_image(sections)
x.pe_headers(image, runs, entry, 0)
descriptors, image_digest = x.page_descriptors(image, runs)
blocks_c = x.compression_blocks(image)
data_c = x.file_data(image, blocks_c)
assert x.expand(blocks_c, data_c, len(image)) == image

inline = {x.HEADER_ENTRY_POINT: entry, x.HEADER_IMAGE_BASE_ADDRESS: x.IMAGE_BASE}
blocks = {
    x.HEADER_FILE_FORMAT_INFO: struct.pack(">IHH", 8 + 8 * len(blocks_c), 0, 1)
    + b"".join(struct.pack(">II", *b) for b in blocks_c),
    x.HEADER_EXECUTION_INFO: struct.pack(">IIIIBBBBI", 0, 0, 0, 0, 0, 0, 1, 1, 0),
}
count = len(inline) + len(blocks)
sec = x.align(0x18 + 8 * count, 8)
sec_bytes = x.SECURITY_INFO_BYTES + len(descriptors)
data_off = x.align(sec + sec_bytes, 8)
size = x.align(data_off + sum(x.align(len(b), 8) for b in blocks.values()), x.HEADER_ALIGN_BYTES)
table, data = x.optional_header_table(inline, blocks, data_off, {})

security = bytearray(x.SECURITY_INFO_BYTES)
struct.pack_into(">II", security, 0, sec_bytes, len(image))
struct.pack_into(">III20sI20s", security, 0x108, x.IMAGE_INFO_BYTES, IMAGE_4KB_PAGES, x.IMAGE_BASE,
                 image_digest, 0, bytes(20))
struct.pack_into(">III", security, 0x178, x.REGION_ALL, x.MEDIA_ALL, len(descriptors) // x.PAGE_DESCRIPTOR_BYTES)

header = bytearray(size)
struct.pack_into(">4sIIIII", header, 0, b"XEX2", MODULE_DLL, size, 0, sec, count)
header[0x18:0x18 + len(table)] = table
header[sec:sec + x.SECURITY_INFO_BYTES] = security
header[sec + x.SECURITY_INFO_BYTES:sec + sec_bytes] = descriptors
header[data_off:data_off + len(data)] = data
digest = x.sha1(header[sec + 0x17C:], header[:sec + 8])
header[sec + 0x164:sec + 0x178] = digest
Path(sys.argv[3]).write_bytes(bytes(header) + data_c)
