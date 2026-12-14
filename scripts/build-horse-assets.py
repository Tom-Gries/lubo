#!/usr/bin/env python3
"""Export the generated pony sheet as deterministic 400x300 one-bit firmware frames."""

import argparse
from collections import deque
import hashlib
import io
import json
from pathlib import Path
import sys

try:
    from PIL import Image, ImageChops, ImageFilter
except ImportError:
    raise SystemExit("Pillow fehlt. Mit der Python-Umgebung aus assets/horse/README.md ausfuehren.")


ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 400, 300
FRAME_BYTES = WIDTH * HEIGHT // 8
CLIPS = ("wake", "idle", "eat", "happy")
FRAMES_PER_CLIP = 4
NEUTRAL_TILE = (1, 0)
NEUTRAL_REUSE = {(0, 3), (1, 0), (1, 3), (3, 3)}


def opaque_interior(sprite):
    """Repair the sheet's transparent white body without filling exterior gaps.

    The source outline is opaque, but much of its white interior has low alpha.
    Flood-fill only the exterior of the closed opaque contour. In particular,
    the open space between the legs remains background, while body interiors
    protect the fence behind them. No pose geometry is synthesized.
    """
    alpha = sprite.getchannel("A")
    barrier = alpha.point(lambda value: 255 if value >= 128 else 0)
    # Close subpixel export pinholes in the existing outline only.
    barrier = barrier.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    width, height = barrier.size
    source = barrier.tobytes()
    exterior = bytearray(width * height)
    pending = deque()
    for x in range(width):
        pending.append(x)
        pending.append((height - 1) * width + x)
    for y in range(height):
        pending.append(y * width)
        pending.append(y * width + width - 1)
    while pending:
        index = pending.popleft()
        if exterior[index] or source[index]:
            continue
        exterior[index] = 1
        x, y = index % width, index // width
        if x:
            pending.append(index - 1)
        if x + 1 < width:
            pending.append(index + 1)
        if y:
            pending.append(index - width)
        if y + 1 < height:
            pending.append(index + width)
    filled = Image.frombytes("L", (width, height), bytes(0 if value else 255 for value in exterior))
    repaired_alpha = ImageChops.lighter(alpha, filled)
    # Preserve the source appearance on white, including its black outline.
    foreground = Image.new("RGBA", sprite.size, "white")
    foreground.alpha_composite(sprite)
    foreground.putalpha(repaired_alpha)
    return foreground


def extract_tiles(sheet):
    tiles = {}
    for row in range(4):
        for column in range(4):
            box = (sheet.width * column // 4, sheet.height * row // 4,
                   sheet.width * (column + 1) // 4, sheet.height * (row + 1) // 4)
            cell = sheet.crop(box)
            silhouette = cell.getchannel("A").point(lambda value: 255 if value >= 128 else 0)
            # The left 58% contains the pony's feet, but not the lower carrot.
            feet = silhouette.crop((0, 0, int(cell.width * 0.58), cell.height)).getbbox()
            if not feet:
                raise ValueError(f"Leere Sprite-Zelle {row + 1}/{column + 1}")
            tiles[row, column] = (opaque_interior(cell), feet[3])
    return tiles


def pack_black_bits(image):
    # PIL stores white as 1; GFX drawBitmap(BLACK, WHITE) expects black as 1.
    return bytes(value ^ 0xFF for value in image.convert("1", dither=Image.Dither.NONE).tobytes())


def image_from_black_bits(data):
    return Image.frombytes("1", (WIDTH, HEIGHT), bytes(value ^ 0xFF for value in data))


def rle_encode(data):
    encoded = bytearray()
    index = 0
    while index < len(data):
        value = data[index]
        end = index + 1
        while end < len(data) and end - index < 255 and data[end] == value:
            end += 1
        encoded.extend((end - index, value))
        index = end
    return bytes(encoded)


def rle_decode(data):
    if len(data) % 2:
        raise ValueError("Ungerade RLE-Laenge")
    result = bytearray()
    for index in range(0, len(data), 2):
        count, value = data[index:index + 2]
        if not count or count > FRAME_BYTES - len(result):
            raise ValueError("Ungueltige RLE-Grenze")
        result.extend(bytes((value,)) * count)
    if len(result) != FRAME_BYTES:
        raise ValueError("RLE hat nicht exakt 15000 Bildbytes")
    return bytes(result)


def generate_frames(sheet, background, sprite_size, baseline, threshold):
    background = background.convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.NEAREST)
    background = background.convert("L").point(lambda value: 255 if value >= threshold else 0)
    # Dedicated clean region for the carrot counter; identical in every frame.
    background.paste(255, (300, 0, WIDTH, 30))
    tiles = extract_tiles(sheet.convert("RGBA"))
    frames = []
    for row in range(4):
        for column in range(4):
            source = NEUTRAL_TILE if (row, column) in NEUTRAL_REUSE else (row, column)
            tile, _ = tiles[source]
            scale = sprite_size / tile.height
            width = round(tile.width * scale)
            sprite = tile.resize((width, sprite_size), Image.Resampling.NEAREST)
            x = 96
            scaled_feet = sprite.getchannel("A").point(lambda value: 255 if value >= 128 else 0)
            scaled_feet = scaled_feet.crop((0, 0, int(width * 0.58), sprite_size)).getbbox()
            if not scaled_feet:
                raise ValueError("Skalierter Sprite hat keine Huf-Baseline")
            y = baseline - scaled_feet[3]
            if x < 0 or y < 0 or x + width > WIDTH or y + sprite_size > HEIGHT + 40:
                raise ValueError("Sprite-Position liegt ausserhalb der vorgesehenen Bildflaeche")
            canvas = background.convert("RGBA")
            canvas.alpha_composite(sprite, (x, y))
            mono = canvas.convert("L").point(lambda value: 255 if value >= threshold else 0).convert("1")
            if set(mono.convert("L").tobytes()) - {0, 255}:
                raise ValueError("Ausgabebild ist nicht streng schwarz-weiss")
            packed = pack_black_bits(mono)
            if len(packed) != FRAME_BYTES:
                raise ValueError("Falsche Bitmapgroesse")
            encoded = rle_encode(packed)
            if rle_decode(encoded) != packed or image_from_black_bits(packed).tobytes() != mono.tobytes():
                raise ValueError("Bitmap/RLE-Roundtrip fehlgeschlagen")
            frames.append({"clip": CLIPS[row], "index": column, "image": mono,
                           "packed": packed, "rle": encoded, "source": source})
    neutral = frames[4]["packed"]
    for index in (3, 4, 7, 15):
        if frames[index]["packed"] != neutral:
            raise ValueError("Neutralbilder sind nicht identisch")
    return frames


def header_text():
    return """#pragma once

#include <cstddef>
#include <cstdint>
#include "horse_game.h"

namespace horse_assets
{
  constexpr uint16_t kWidth = 400;
  constexpr uint16_t kHeight = 300;
  constexpr size_t kBitmapBytes = 15000;
  constexpr uint16_t kFramesPerClip = 4;

  uint16_t frameCount(horse_game::State state);
  // MSB-first: 1 = black, 0 = white. Destination needs kBitmapBytes bytes.
  // false on invalid state/frame/buffer or malformed encoded bounds.
  bool decode(horse_game::State state, uint16_t frame, uint8_t *destination, size_t capacity);
}
"""


def source_text(frames):
    unique = {}
    references = []
    for frame in frames:
        key = frame["packed"]
        if key not in unique:
            unique[key] = (f"kImage{len(unique):02d}", frame["rle"])
        references.append(unique[key])
    lines = ['// Generated by scripts/build-horse-assets.py. Do not edit by hand.',
             '#include "horse_assets.h"', '', '#include <Arduino.h>', '#include <cstring>', '',
             'namespace', '{']
    for name, encoded in unique.values():
        lines.append(f'  const uint8_t {name}[] PROGMEM = {{')
        for index in range(0, len(encoded), 24):
            lines.append('    ' + ', '.join(f'0x{value:02x}' for value in encoded[index:index + 24]) + ',')
        lines.append('  };')
    lines += ['  struct EncodedFrame { const uint8_t *data; size_t length; };',
              '  const EncodedFrame kFrames[] = {']
    for name, _ in references:
        lines.append(f'    {{{name}, sizeof({name})}},')
    lines += ['  };', '', '  int clipIndex(horse_game::State state)', '  {', '    switch (state)', '    {']
    for index, name in enumerate(('Wake', 'Idle', 'Eat', 'Happy')):
        lines.append(f'      case horse_game::State::{name}: return {index};')
    lines += ['      default: return -1;', '    }', '  }', '}', '', 'namespace horse_assets', '{',
              '  uint16_t frameCount(horse_game::State state)', '  {',
              '    return clipIndex(state) < 0 ? 0 : kFramesPerClip;', '  }', '',
              '  bool decode(horse_game::State state, uint16_t frame, uint8_t *destination, size_t capacity)',
              '  {', '    const int clip = clipIndex(state);',
              '    if (clip < 0 || frame >= kFramesPerClip || !destination || capacity < kBitmapBytes) return false;',
              '    const EncodedFrame &encoded = kFrames[clip * kFramesPerClip + frame];',
              '    if (encoded.length % 2 != 0) return false;',
              '    size_t written = 0;', '    for (size_t offset = 0; offset < encoded.length; offset += 2)', '    {',
              '      const uint8_t count = pgm_read_byte(encoded.data + offset);',
              '      const uint8_t value = pgm_read_byte(encoded.data + offset + 1);',
              '      if (count == 0 || count > kBitmapBytes - written) return false;',
              '      std::memset(destination + written, value, count);', '      written += count;', '    }',
              '    return written == kBitmapBytes;', '  }', '}', '']
    return '\n'.join(lines), sum(len(encoded) for _, encoded in unique.values()), len(unique)


def png_bytes(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def store(path, content, check):
    content = content.encode("utf-8") if isinstance(content, str) else content
    if path.exists() and path.read_bytes() == content:
        return
    if check:
        raise ValueError(f"Generierte Datei veraltet oder fehlt: {path.relative_to(ROOT)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, default=ROOT / "assets/horse/source/horse-sprites-v1.png")
    parser.add_argument("--background", type=Path, default=ROOT / "assets/horse/source/pasture-v1.png")
    parser.add_argument("--sprite-size", type=int, default=250)
    parser.add_argument("--baseline", type=int, default=280)
    parser.add_argument("--threshold", type=int, default=160)
    parser.add_argument("--check", action="store_true", help="Pruefen ohne Dateien zu aendern")
    args = parser.parse_args()
    if not 1 <= args.threshold <= 254 or not 150 <= args.sprite_size <= 280:
        parser.error("Schwellwert 1..254 und Spritegroesse 150..280 erforderlich")
    sheet = Image.open(args.sheet).convert("RGBA")
    background = Image.open(args.background).convert("RGB")
    frames = generate_frames(sheet, background, args.sprite_size, args.baseline, args.threshold)
    source, compressed_bytes, unique_count = source_text(frames)
    output = ROOT / "assets/horse/generated"
    store(ROOT / "include/horse_assets.h", header_text(), args.check)
    store(ROOT / "src/horse_assets.cpp", source, args.check)
    for frame in frames:
        store(output / f'{frame["clip"]}-{frame["index"]}.png', png_bytes(frame["image"]), args.check)
    animation = io.BytesIO()
    frames[0]["image"].save(animation, format="GIF", save_all=True,
                            append_images=[frame["image"] for frame in frames[1:]],
                            duration=500, loop=0, optimize=False)
    store(output / "preview.gif", animation.getvalue(), args.check)
    manifest = {
        "width": WIDTH, "height": HEIGHT, "bitmapBytes": FRAME_BYTES,
        "framesPerClip": FRAMES_PER_CLIP, "frameDurationMs": 500,
        "spriteSize": args.sprite_size, "baseline": args.baseline,
        "threshold": args.threshold, "encoding": "count-byte,value-byte; MSB-first; black=1",
        "uniqueFrames": unique_count, "compressedBytes": compressed_bytes,
        "rawFrameBytes": FRAME_BYTES * len(frames),
        "sourceSha256": {args.sheet.name: hashlib.sha256(args.sheet.read_bytes()).hexdigest(),
                         args.background.name: hashlib.sha256(args.background.read_bytes()).hexdigest()},
        "frames": [{"clip": frame["clip"], "index": frame["index"],
                    "sourceCell": list(frame["source"]), "rleBytes": len(frame["rle"]),
                    "sha256": hashlib.sha256(frame["packed"]).hexdigest()} for frame in frames],
    }
    store(output / "manifest.json", json.dumps(manifest, indent=2) + "\n", args.check)
    print(f'PASS: 16 monochrome frames, {unique_count} unique, {compressed_bytes} RLE bytes; all 15000-byte roundtrips valid.')
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"FEHLER: {error}", file=sys.stderr)
        raise SystemExit(1)
