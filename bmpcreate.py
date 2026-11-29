import sys
import numpy as np

'''
Version 2 ACTUALLY CORRECT of converter
Input is any image value and outputs a BITMAPCOREHEADER
Windows Bitmap file.

Written by Joe Janicki
29.11.2026
'''

if '--help' in sys.argv or '-h' in sys.argv:
    print("Usage: `python3 bmpcreate.py <input> <output> <bits per pixel>`")
    quit()

if len(sys.argv) < 2:
    print("Error: no input file specified. Use -h for help")
    quit()
if len(sys.argv) < 3:
    print("Error: no output file specified. Use -h for help")
    quit()
if len(sys.argv) < 4:
    cdepth = '24'
    print("Warning: no color depth specified, defaulting to 24 bits per pixel")
else:
    cdepth = sys.argv[3]

inpath = sys.argv[1]
outpath = sys.argv[2]

if cdepth not in ['1','4','8','24']:
    print("Error: invalid color depth for image. Must be 1, 4, 8, or 24 bits.")
    quit()

import pygame as pg
import random

cdepth = int(cdepth)

in_image = pg.image.load(inpath)

def generate_pallete(img, bpp):
    TRAINING_STEPS = 10000
    LEARN_RATE = 0.1
    pal = {}
    for i in range(1 << bpp):
        pal[i] = np.array([random.randint(0,255) for _ in range(3)])

    print("Generating pallete:")
    for step in range(TRAINING_STEPS):
        pixel_x = random.randint(0, img.get_width() - 1)
        pixel_y = random.randint(0, img.get_height() - 1)
        sample_color = np.array(list(img.get_at((pixel_x, pixel_y))[:3]))
        closest_index = min(pal, key=lambda k: np.linalg.norm(sample_color - pal[k]) )
        dist = np.linalg.norm(sample_color - pal[closest_index])
        pal[closest_index] =  (sample_color - pal[closest_index]) * LEARN_RATE + pal[closest_index]
        if step % 100 == 0:
            print(f"{round(100 * step / TRAINING_STEPS,2)}%        \r", end="")
    print("Done.")

    for k in pal:
        pal[k] = (int(pal[k][0]),
                  int(pal[k][1]),
                  int(pal[k][2]))
    return pal

if cdepth != 24:
    pallete = generate_pallete(in_image, cdepth)
else:
    pallete = {}


pxdata_size = ((in_image.get_width() * cdepth + 31) // 32) * 4 * in_image.get_height()

bitmapheader = bytearray(14)

dibheader = bytearray(12)
if cdepth != 24:
    palletedata = bytearray(3 * (1 << cdepth))
else:
    palletedata = bytearray(0)
pixeldata = bytearray(pxdata_size)

bitmapheader[0:2] = b'BM'
bitmapheader[2:6] = (14 + 12 + len(palletedata) + pxdata_size).to_bytes(4, 'little')
bitmapheader[6:10] = (0).to_bytes(4, 'little')
bitmapheader[10:14] = (14 + 12 + len(palletedata)).to_bytes(4, 'little')

dibheader[0:4] = (12).to_bytes(4, 'little')
dibheader[4:6] = in_image.get_width().to_bytes(2, 'little')
dibheader[6:8] = in_image.get_height().to_bytes(2, 'little')
dibheader[8:10] = (1).to_bytes(2, 'little')
dibheader[10:12] = cdepth.to_bytes(2, 'little')

for k in pallete:
    palletedata[k * 3:(k+1) * 3] = bytes([pallete[k][2], pallete[k][1], pallete[k][0]])

width = in_image.get_width()
height = in_image.get_height()
print("Generating bitmap.")
for py in range(height):
    if py % 10 == 0:
        print(f"{round(100 * py / height ,2)}%     \r", end="")
    row = height - 1 - py
    for px in range(width):
        clr = in_image.get_at((px, py))[:3]

        if cdepth == 24:
            offset = (row * ((width * 24 + 31) // 32 * 4)) + px * 3
            pixeldata[offset:offset + 3] = bytes(
                [clr[2], clr[1], clr[0]]
            )
        else:
            index = min(
                pallete,
                key=lambda k: sum(
                    (clr[i] - pallete[k][i]) ** 2
                    for i in range(3))
                )

            row_size = ((width * cdepth + 31) // 32) * 4
            offset = row * row_size

            if cdepth == 8:
                pixeldata[offset + px] = index

            elif cdepth == 4:
                byte_offset = offset + px // 2

                if px % 2 == 0:
                    pixeldata[byte_offset] |= index << 4
                else:
                    pixeldata[byte_offset] |= index

            elif cdepth == 1:
                byte_offset = offset + px // 8
                bit_position = 7 - (px % 8)

                pixeldata[byte_offset] |= index << bit_position

print("Done.")
with open(outpath, 'wb') as fp:
    fp.write(
        bytes(bitmapheader + dibheader + palletedata + pixeldata)
    )
