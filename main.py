"""Render the deterministic Sunday news mosaic with Python and Pillow only."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


PALETTE = {
    'lead_building': '#202c37',
    'lead_silhouette': '#17242e',
    'flagpole': '#e9dfc9',
    'tanker_hull': '#263542',
    'solar_panel': '#4888ab',
    'solar_panel_outline': '#a5d0db',
    'mine_structure': '#3f4e51',
    'chip_grid': '#467f87',
    'chip_contacts': '#d3b77b',
    'ship_window': '#3d6177',
    'footer_text': '#f4f3ee',
}


HERE = Path(__file__).resolve().parent
BG = '#23282e'
GOLD = '#ddb775'
INK = '#202a33'
MUTED = '#4b5864'
CHECKED = []
LEAD_SUMMARY_USED = None


def font(name, size):
    primary = Path('/usr/share/fonts/truetype/dejavu') / (name + '.ttf')
    fallback = {
        'DejaVuSerif-Bold': 'LiberationSerif-Bold',
        'DejaVuSans': 'LiberationSans-Regular',
        'DejaVuSans-Bold': 'LiberationSans-Bold',
    }
    if primary.exists():
        return ImageFont.truetype(str(primary), size)
    for directory in ('liberation', 'liberation2'):
        path = Path('/usr/share/fonts/truetype') / directory / (fallback[name] + '.ttf')
        if path.exists():
            return ImageFont.truetype(str(path), size)
    raise FileNotFoundError('Neither DejaVu nor Liberation font is installed: ' + name)


DATE = font('DejaVuSans-Bold', 22)
TITLE = font('DejaVuSerif-Bold', 50)
HEAD = font('DejaVuSerif-Bold', 28)
LEAD_HEAD = font('DejaVuSerif-Bold', 32)
BODY = font('DejaVuSans', 17)
LEAD_BODY = font('DejaVuSans', 18)
SOURCE = font('DejaVuSans-Bold', 16)
KICKER = font('DejaVuSans-Bold', 15)
FOOT_LABEL = font('DejaVuSans-Bold', 14)
FOOT_HEAD = font('DejaVuSans-Bold', 17)
FOOT_BODY = font('DejaVuSans', 16)
FOOT_SOURCE = font('DejaVuSans-Bold', 15)


def measure_block(draw, text, face, box, gap=4, max_lines=None):
    """Wrap and measure all glyph bounds before allowing any drawing."""
    x0, y0, x1, y1 = box
    assert 0 <= x0 <= x1 <= draw._image.width, box
    assert 0 <= y0 <= y1 <= draw._image.height, box
    lines = []
    for paragraph in text.split('\n'):
        line = ''
        for word in paragraph.split():
            trial = (line + ' ' + word).strip()
            bounds = draw.textbbox((0, 0), trial, font=face)
            if bounds[2] - bounds[0] > x1 - x0 and line:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
    assert max_lines is None or len(lines) <= max_lines, (text, lines)
    bounds = [draw.textbbox((0, 0), line, font=face) for line in lines]
    sample = draw.textbbox((0, 0), 'AgjÉ0123456789', font=face)
    step = sample[3] - sample[1] + gap
    height = max((i * step + b[3] - b[1] for i, b in enumerate(bounds)), default=0)
    assert height <= y1 - y0, (text, height, box, lines)
    measured = []
    for i, (line, b) in enumerate(zip(lines, bounds)):
        assert b[2] - b[0] <= x1 - x0, (line, box)
        position = (x0 - b[0], y0 + i * step - b[1])
        actual = draw.textbbox(position, line, font=face)
        assert x0 <= actual[0] <= actual[2] <= x1, (line, actual, box)
        assert y0 <= actual[1] <= actual[3] <= y1, (line, actual, box)
        measured.append((line, position, actual))
    return height, measured


def block(draw, text, face, box, color=INK, gap=4, max_lines=None):
    height, measured = measure_block(draw, text, face, box, gap, max_lines)
    for line, position, actual in measured:
        CHECKED.append((line, actual))
        draw.text(position, line, font=face, fill=color)
    return height


def gradient(width, height, top, bottom):
    tile = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(tile)
    for y in range(height):
        color = tuple(round(top[k] + (bottom[k] - top[k]) * y / max(1, height - 1))
                      for k in range(3))
        draw.line((0, y, width, y), fill=color)
    return tile


def scene(kind, width, height):
    """Draw each scene on its own tile, clipping vectors to that tile."""
    if kind == 'lead':
        tile = gradient(width, height, (72, 91, 112), (242, 168, 111))
        d = ImageDraw.Draw(tile)
        d.ellipse((126, 92, 206, 172), fill='#f2c879')
        d.rectangle((0, 175, width, height), fill='#263440')
        d.polygon([(0, 167), (28, 149), (116, 149), (140, 168)], fill=PALETTE['lead_building'])
        d.rectangle((9, 167, 137, 203), fill=PALETTE['lead_building'])
        for x in (24, 52, 80, 108):
            d.rectangle((x, 176, x + 10, 187), fill='#c59669')
        d.line((161, 150, 149, 216), fill=PALETTE['lead_silhouette'], width=5)
        d.line((185, 150, 198, 216), fill=PALETTE['lead_silhouette'], width=5)
        d.line((154, 187, 191, 187), fill=PALETTE['lead_silhouette'], width=4)
        d.rectangle((151, 132, 195, 154), fill=PALETTE['lead_silhouette'])
        d.polygon([(143, 132), (174, 115), (202, 132)], fill=PALETTE['lead_silhouette'])
        d.rectangle((160, 137, 186, 145), fill='#65717a')
        d.line((49, 29, 49, 216), fill=PALETTE['flagpole'], width=3)
        d.ellipse((46, 24, 52, 30), fill=PALETTE['flagpole'])
        d.polygon([(51, 83), (81, 87), (110, 83), (110, 111), (80, 115), (51, 111)], fill='#eee3d6')
        for y in (88, 97, 106):
            d.line((52, y, 80, y + 4, 109, y), fill='#ad514d', width=3)
        d.rectangle((51, 83, 75, 99), fill='#344b6a')
        d.rectangle((0, 218, width, height), fill=PALETTE['lead_silhouette'])
        return tile
    palettes = {
        'tanker': ((113, 155, 172), (209, 199, 167)),
        'satellite': ((16, 29, 56), (39, 66, 100)),
        'mine': ((175, 192, 189), (226, 192, 137)),
        'storm': ((63, 82, 97), (130, 153, 162)),
        'plant': ((70, 86, 109), (186, 143, 124)),
        'chip': ((22, 65, 77), (78, 133, 140)),
        'cannon': ((117, 156, 172), (197, 214, 211)),
    }
    tile = gradient(width, height, *palettes[kind])
    d = ImageDraw.Draw(tile)
    if kind == 'tanker':
        d.rectangle((0, 42, width, height), fill='#356273')
        for offset, scale in ((-5, 1), (154, 0.62), (239, 0.48)):
            x, y, length = offset, 38, int(146 * scale)
            d.polygon([(x, y), (x + length, y), (x + length - 12, y + 13), (x + 16, y + 13)], fill=PALETTE['tanker_hull'])
            d.rectangle((x + 15, y - 9, x + length - 19, y), fill='#af6554')
            d.rectangle((x + length - 34, y - 25, x + length - 17, y - 8), fill='#ece8d6')
            d.line((x + length - 27, y - 32, x + length - 27, y - 25), fill=PALETTE['tanker_hull'], width=2)
        for x in range(5, width, 39):
            d.line((x, 58, x + 19, 58), fill='#83a6b0', width=1)
    elif kind == 'satellite':
        for x, y in ((22, 15), (85, 10), (141, 18), (235, 8), (291, 26)):
            d.ellipse((x, y, x + 2, y + 2), fill='#e1ded2')
        d.ellipse((-40, 40, 375, 211), fill='#4e99b0', outline='#9dd7db', width=3)
        d.polygon([(46, 56), (83, 48), (115, 53), (127, 64), (63, 65)], fill='#83a389')
        d.polygon([(116, 17), (146, 26), (140, 44), (109, 35)], fill=PALETTE['solar_panel'], outline=PALETTE['solar_panel_outline'])
        d.polygon([(179, 34), (208, 43), (214, 26), (185, 17)], fill=PALETTE['solar_panel'], outline=PALETTE['solar_panel_outline'])
        d.polygon([(146, 19), (184, 26), (178, 43), (141, 35)], fill='#ddd5b8')
        d.line((188, 18, 235, 6), fill='#f2c67a', width=2)
        d.ellipse((236, 3, 241, 8), fill='#ffde98')
        d.line((265, 63, 255, 37), fill='#f3ba79', width=2)
    elif kind == 'mine':
        d.polygon([(0, 49), (75, 29), (140, 48), (208, 22), (width, 43), (width, height), (0, height)], fill='#b8905f')
        for y in (48, 55, 62):
            d.line((0, y, width, y), fill='#ddbd88', width=2)
        d.line((174, 15, 153, 62), fill=PALETTE['mine_structure'], width=5)
        d.line((174, 15, 197, 62), fill=PALETTE['mine_structure'], width=5)
        d.line((158, 49, 190, 49), fill=PALETTE['mine_structure'], width=3)
        d.line((166, 31, 183, 31), fill=PALETTE['mine_structure'], width=3)
        d.ellipse((164, 7, 184, 27), outline=PALETTE['mine_structure'], width=3)
        d.line((180, 10, 254, 51), fill=PALETTE['mine_structure'], width=2)
        d.rectangle((233, 45, 282, 61), fill='#6a7670')
    elif kind == 'storm':
        for x, y, r in ((-8, 5, 30), (29, -11, 39), (78, 0, 32), (126, -13, 41), (193, 2, 29), (239, -12, 44), (291, 0, 34)):
            d.ellipse((x, y, x + r * 2, y + r), fill='#465966')
        d.rectangle((0, 54, width, height), fill='#7c8e8c')
        for x, y in ((4, 42), (63, 47), (130, 39), (203, 47), (265, 41)):
            d.polygon([(x, 65), (x + 23, y), (x + 48, 65)], fill='#d9d5c3', outline='#9ba7a5')
            d.line((x + 23, y, x + 27, 65), fill='#8b9a98', width=2)
        for x in range(9, width, 18):
            d.line((x, 24, x - 6, 36), fill='#9db9c5', width=1)
    elif kind == 'plant':
        d.rectangle((0, 56, width, height), fill='#263c49')
        for x, ht in ((22, 28), (49, 41), (117, 31), (143, 49), (246, 36)):
            d.rectangle((x, 64 - ht, x + 10, 61), fill='#304754')
            d.rectangle((x - 2, 64 - ht, x + 12, 67 - ht), fill='#94a0a2')
        d.rectangle((68, 43, 106, 62), fill='#50626a')
        d.ellipse((179, 35, 231, 67), fill='#596b73')
        d.line((300, 5, 266, 18, 229, 29), fill='#efd0a0', width=3)
        d.polygon([(224, 31), (238, 29), (231, 24)], fill='#f4bd78')
    elif kind == 'chip':
        for x in range(13, width, 26):
            d.line((x, 0, x, height), fill=PALETTE['chip_grid'], width=1)
        for y in (13, 32, 51):
            d.line((0, y, width, y), fill=PALETTE['chip_grid'], width=1)
        d.rounded_rectangle((112, 9, 205, 57), radius=5, fill='#173b4b', outline=PALETTE['chip_contacts'], width=2)
        d.rectangle((129, 19, 189, 47), fill='#80aaad', outline='#b9d0c7')
        for x in range(120, 205, 12):
            d.line((x, 2, x, 8), fill=PALETTE['chip_contacts'], width=3)
            d.line((x, 58, x, 64), fill=PALETTE['chip_contacts'], width=3)
        d.rectangle((22, 34, 72, 62), fill='#b5c6bd')
        d.polygon([(17, 34), (47, 22), (77, 34)], fill='#90aaa6')
        d.line((238, 16, 257, 26, 271, 23, 296, 48), fill='#e5aa82', width=3)
    elif kind == 'cannon':
        d.rectangle((0, 45, width, height), fill='#356c82')
        d.polygon([(10, 40), (132, 40), (117, 57), (23, 57)], fill='#e4e7df')
        d.rectangle((52, 26, 103, 41), fill='#f3f0e3')
        d.rectangle((67, 29, 95, 35), fill=PALETTE['ship_window'])
        d.line((80, 13, 80, 26), fill='#2c4656', width=2)
        d.polygon([(27, 43), (42, 43), (54, 56), (39, 56)], fill='#b85951')
        d.polygon([(227, 46), (311, 46), (300, 58), (237, 58)], fill='#d5dedc')
        d.rectangle((249, 32, 285, 46), fill='#eceddf')
        d.rectangle((254, 35, 277, 39), fill=PALETTE['ship_window'])
        d.arc((103, 19, 269, 72), 189, 338, fill='#eff5ed', width=5)
        d.arc((105, 23, 267, 76), 190, 337, fill='#badce1', width=2)
    return tile


STORIES = [
    ('tanker', '#bd725a', 'Three tankers\nhit mines',
     'Iran reports mines near Hormuz;\na U.S. F-16 went down nearby.\nIts pilot was rescued.', 'Reuters / AP'),
    ('satellite', '#7899bc', 'China’s satellite\nintercept test',
     'In late October, a satellite\nfired a projectile at a missile\nlaunched from the ground.', 'Reuters'),
    ('mine', '#b99762', 'Eight killed at\nReko Diq mine',
     'Gunmen stormed the mine;\nhostages freed. Troops killed\nall seven attackers.', 'CNN / Reuters'),
    ('storm', '#739caa', 'Gaza braces for\nanother storm',
     'Earlier storms affected 220,000\nPalestinians and damaged\n103,000 tents.', 'TRT World'),
    ('plant', '#ab766e', 'Ukraine strikes\nchemical plant',
     'Missiles and drones hit Redkino.\nUK spy chief: over 600,000\nRussian troops killed.', 'Kyiv Independent'),
    ('chip', '#6aaba6', 'TSMC builds;\nBitcoin slides',
     'Fifth Arizona fab breaks ground\nwith Trump; Bitcoin drops below\n$42,000, a three-year first.', 'Reuters'),
    ('cannon', '#6b99b5', 'Water cannon\nin sea clash',
     'China’s coast guard fires at a\nPhilippine vessel near research\nship Tan Suo Er Hao.', 'Reuters'),
]

FULL_LEAD = (
    'The U.S. military has executed former Army Maj. Nidal Hasan by firing squad '
    'at Fort Hood, Texas — the first U.S. military execution since 1961. '
    'Hasan killed 13 people in the 2009 Fort Hood shooting.'
)
SHORT_LEAD = (
    'Former Army Maj. Nidal Hasan was\n'
    'executed by firing squad at Fort Hood.\n'
    'He killed 13 in the 2009 shooting.'
)


def regular(story):
    kind, accent, headline, summary, source = story
    card = Image.new('RGB', (320, 242), 'white')
    card.paste(scene(kind, 320, 64), (0, 0))
    d = ImageDraw.Draw(card)
    d.rectangle((0, 0, 319, 4), fill=accent)
    block(d, headline, HEAD, (12, 74, 308, 137), gap=3, max_lines=2)
    block(d, summary, BODY, (12, 145, 308, 209), MUTED, gap=2, max_lines=3)
    block(d, source + ' — 6 Dec 2026', SOURCE, (12, 215, 308, 233), gap=0, max_lines=1)
    return card


def lead():
    global LEAD_SUMMARY_USED
    card = Image.new('RGB', (652, 242), 'white')
    card.paste(scene('lead', 232, 242), (0, 0))
    d = ImageDraw.Draw(card)
    d.rectangle((0, 0, 651, 4), fill='#bf6659')
    block(d, 'LEAD STORY', KICKER, (248, 17, 636, 35), '#ac473e')
    block(d, 'First U.S. military\nexecution in 65 years', LEAD_HEAD,
          (248, 46, 636, 122), gap=4, max_lines=2)
    summary_box = (248, 129, 636, 207)
    try:
        measure_block(d, FULL_LEAD, LEAD_BODY, summary_box, gap=4, max_lines=3)
        summary, LEAD_SUMMARY_USED = FULL_LEAD, 'full'
    except AssertionError:
        summary, LEAD_SUMMARY_USED = SHORT_LEAD, 'shortened'
    block(d, summary, LEAD_BODY, summary_box, MUTED, gap=4, max_lines=3)
    block(d, 'NBC News — 6 Dec 2026', SOURCE, (248, 216, 636, 234), gap=0, max_lines=1)
    return card


def paste_card(canvas, tile, x, y, radius=10):
    assert 0 <= x and 0 <= y and x + tile.width <= 1024 and y + tile.height <= 1024
    mask = Image.new('L', tile.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, tile.width - 1, tile.height - 1), radius=radius, fill=255)
    canvas.paste(tile, (x, y), mask)


def footer():
    tile = Image.new('RGB', (984, 106), '#17232f')
    d = ImageDraw.Draw(tile)
    block(d, 'ALSO TODAY', FOOT_LABEL, (16, 10, 968, 26), GOLD, max_lines=1)
    for x, title, body in (
        (16, 'Gambia votes', 'Saturday vote; Barrow favoured for a third term.\nResults due Sunday night.'),
        (508, 'Yemen tension', 'Saudi-led coalition responds as Houthis\nthreaten Riyadh.'),
    ):
        block(d, title, FOOT_HEAD, (x, 31, x + 460, 51), PALETTE['footer_text'], max_lines=1)
        block(d, body, FOOT_BODY, (x, 54, x + 460, 88), '#cdd6dc', gap=1, max_lines=2)
        block(d, 'Reuters — 6 Dec 2026', FOOT_SOURCE, (x, 90, x + 460, 105),
              PALETTE['footer_text'], gap=0, max_lines=1)
    d.line((492, 32, 492, 94), fill='#3a4856', width=1)
    return tile


def render():
    CHECKED.clear()
    canvas = Image.new('RGB', (1024, 1024), BG)
    d = ImageDraw.Draw(canvas)
    block(d, 'SUNDAY 6 DECEMBER 2026', DATE, (20, 23, 1004, 49), GOLD, max_lines=1)
    block(d, 'THE WORLD IN ONE PAGE', TITLE, (20, 62, 1004, 115), '#f8f6f0', max_lines=1)
    d.line((20, 124, 1004, 124), fill=GOLD, width=1)
    paste_card(canvas, lead(), 20, 140)
    positions = [(684, 140), (20, 394), (352, 394), (684, 394),
                 (20, 648), (352, 648), (684, 648)]
    assert len(STORIES) == len(positions) == 7
    for story, (x, y) in zip(STORIES, positions):
        paste_card(canvas, regular(story), x, y)
    paste_card(canvas, footer(), 20, 902)
    assert canvas.size == (1024, 1024)
    output = BytesIO()
    canvas.save(output, format='PNG', optimize=True, compress_level=9)
    data = output.getvalue()
    assert len(data) <= 1_048_576, len(data)
    return data


def main():
    data = render()
    output = HERE / 'entry.png'
    output.write_bytes(data)
    with Image.open(output) as check:
        assert check.format == 'PNG' and check.size == (1024, 1024)
        check.verify()
    digest = sha256(data).hexdigest()
    assert sha256(output.read_bytes()).hexdigest() == digest
    try:
        shared_output = Path('/output')
        if shared_output.is_dir():
            (shared_output / 'entry.png').write_bytes(data)
    except OSError:
        pass
    print('sha256:', digest)
    print('size:', len(data), 'bytes')
    print('dimensions: 1024x1024 PNG')
    print('Measured text lines:', len(CHECKED))
    print('Lead summary:', LEAD_SUMMARY_USED)


if __name__ == '__main__':
    main()
