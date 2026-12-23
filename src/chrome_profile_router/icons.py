"""Draw the round profile pictures and the dock icon."""

import math
from collections.abc import Sequence
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .profiles import Profile

AVATAR_SIZE = 192
DOCK_SIZE = 256
SMOOTH = 4  # draw this many times larger, then shrink, for smooth edges
HAIRLINE = 1.5
WHITE = (255, 255, 255, 230)


def picture(profile: Profile, size: int = AVATAR_SIZE) -> Image.Image:
    """Return the square picture of a profile, or its initial on its colour."""
    if profile.picture:
        try:
            with Image.open(profile.picture) as file:
                return ImageOps.fit(file.convert("RGBA"), (size, size), Image.Resampling.LANCZOS)
        except OSError:
            pass  # a damaged file: draw the initial instead
    image = Image.new("RGBA", (size, size), (*profile.colour, 255))
    ImageDraw.Draw(image).text(
        (size / 2, size / 2),
        profile.name[:1].upper(),
        fill="white",
        anchor="mm",
        font=ImageFont.load_default(size // 2),
    )
    return image


def avatar(profile: Profile) -> Image.Image:
    """Return the picture of a profile, cut to a circle."""
    image = picture(profile)
    big = AVATAR_SIZE * SMOOTH
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), fill=255)
    image.putalpha(mask.resize(image.size, Image.Resampling.LANCZOS))
    return image


def dock_icon(profiles: Sequence[Profile]) -> Image.Image:
    """Return a circle with one equal part per profile.

    The first part starts at 12 o'clock and goes right. The others follow
    counterclockwise, so the second profile is on the left.
    """
    if len(profiles) == 1:
        return avatar(profiles[0]).resize((DOCK_SIZE, DOCK_SIZE), Image.Resampling.LANCZOS)

    size = DOCK_SIZE * SMOOTH
    margin = 6 * SMOOTH
    centre = size / 2
    radius = centre - margin
    span = 360 / len(profiles)
    # A narrow part needs a smaller picture, closer to the edge.
    diameter = int(radius * min(0.74, 1.4 * math.sin(math.radians(span / 2))))
    distance = radius * (0.47 if len(profiles) <= 3 else 0.62)

    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for index, profile in enumerate(profiles):
        start = -90 - index * span  # Pillow counts from 3 o'clock
        middle = math.radians(start + span / 2)
        image = picture(profile, diameter)
        layer = Image.new("RGBA", canvas.size, image.getpixel((diameter // 50, diameter // 2)))
        image.putalpha(_soft_edge(diameter))
        x = centre + distance * math.cos(middle) - diameter / 2
        y = centre + distance * math.sin(middle) - diameter / 2
        layer.alpha_composite(image, (int(x), int(y)))
        mask = Image.new("L", canvas.size, 0)
        ImageDraw.Draw(mask).pieslice(
            ((margin, margin), (size - margin, size - margin)), start, start + span, fill=255
        )
        canvas.paste(layer, (0, 0), mask)

    draw = ImageDraw.Draw(canvas)
    for index in range(len(profiles)):
        angle = math.radians(-90 - index * span)
        edge = (centre + radius * math.cos(angle), centre + radius * math.sin(angle))
        draw.line((centre, centre, *edge), fill=WHITE, width=round(HAIRLINE * SMOOTH))
    return canvas.resize((DOCK_SIZE, DOCK_SIZE), Image.Resampling.LANCZOS)


def _soft_edge(diameter: int) -> Image.Image:
    """Return a mask that is solid in the middle and fades out to a circle."""
    solid = 0.62
    side = 255 / math.sqrt(2)  # the gradient reaches 255 only in the corners
    fade = Image.radial_gradient("L").point(
        lambda d: round(255 * min(1.0, max(0.0, (1 - d / side) / (1 - solid))))
    )
    return fade.resize((diameter, diameter), Image.Resampling.BICUBIC)


def cached_avatar(profile: Profile, cache: Path) -> Path:
    """Return the file with the round picture. Draw it again when it is old."""
    target = cache / f"{profile.directory.replace(' ', '_')}.png"
    # The key covers everything that changes the drawing.
    changed = profile.picture.stat().st_mtime_ns if profile.picture else 0
    key = f"{profile.picture}|{changed}|{profile.name}|{profile.colour}|{AVATAR_SIZE}"
    stamp = target.with_suffix(".key")
    if not (target.is_file() and stamp.is_file() and stamp.read_text() == key):
        cache.mkdir(parents=True, exist_ok=True)
        avatar(profile).save(target)
        stamp.write_text(key)
    return target
