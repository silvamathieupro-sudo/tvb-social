"""Shared brand settings and drawing helpers for reels and carousels."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, 'assets')
F = os.path.join(ROOT, 'fonts')
INTER = '/usr/share/fonts/opentype/inter/Inter-{}.otf'
POP = '/usr/share/fonts/truetype/google-fonts/Poppins-{}.ttf'

BRANDS = {
    'visa': dict(
        name='The Visa Blueprint', domain='getvisablueprint.com', say_domain='get visa blueprint dot com',
        navy=(11, 51, 99), primary=(0, 79, 148), accent=(89, 191, 187), hl=(167, 232, 212),
        bad=(220, 138, 136), muted=(96, 125, 150),
        bg=[(224, 245, 241), (251, 253, 253), (231, 241, 249)],
        logo='visa-logo-t.png', logo_h=190, logo_y=96, cta_logo_h=280,
        head=('inter', 'ExtraBold'), body=('jakarta', 800), text=('jakarta', 600),
    ),
    'paws': dict(
        name='Cleared Paws', domain='clearedpaws.com', say_domain='cleared paws dot com',
        navy=(10, 29, 80), primary=(21, 54, 159), accent=(21, 54, 159), hl=(206, 219, 247),
        bad=(214, 96, 96), muted=(98, 112, 150),
        bg=[(231, 236, 246), (241, 241, 243), (247, 245, 241)],
        logo='paws-logo.png', logo_h=106, logo_y=96, cta_logo_h=120,
        head=('pop', 'Bold'), body=('pop', 'Bold'), text=('pop', 'Medium'),
    ),
    'scholar': dict(
        name='Scholar Dossier', domain='scholardossier.com', say_domain='scholar dossier dot com',
        navy=(27, 53, 88), primary=(27, 53, 88), accent=(217, 148, 42), hl=(248, 226, 186),
        bad=(200, 90, 80), muted=(110, 122, 140),
        bg=[(250, 239, 220), (243, 243, 245), (231, 236, 244)],
        logo='scholar-logo.png', logo_h=112, logo_y=100, cta_logo_h=130,
        head=('inter', 'ExtraBold'), body=('inter', 'Bold'), text=('inter', 'SemiBold'),
    ),
}

_cache = {}


def font(spec, size):
    fam, w = spec
    key = (fam, w, size)
    if key in _cache:
        return _cache[key]
    if fam == 'inter':
        f = ImageFont.truetype(INTER.format(w), size)
    elif fam == 'pop':
        f = ImageFont.truetype(POP.format(w), size)
    elif fam == 'jakarta':
        f = ImageFont.truetype(os.path.join(F, 'PlusJakartaSans.ttf'), size)
        f.set_variation_by_axes([w])
    else:
        raise ValueError(fam)
    _cache[key] = f
    return f


def background(b, w, h):
    """Soft three-stop diagonal gradient."""
    c = np.array(b['bg'], dtype=np.float32)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (ys / h * 0.8 + xs / w * 0.2)
    t = np.clip(t, 0, 1)[..., None]
    top = c[0] + (c[1] - c[0]) * np.clip(t / 0.5, 0, 1)
    out = np.where(t < 0.5, top, c[1] + (c[2] - c[1]) * np.clip((t - 0.5) / 0.5, 0, 1))
    return Image.fromarray(out.astype(np.uint8), 'RGB')


def logo(b, h):
    im = Image.open(os.path.join(A, b['logo'])).convert('RGBA')
    return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)


def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def card(img, box, radius=34, fill=(255, 255, 255), outline=None, shadow=True, alpha=255):
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 10, x1, y1 + 10), radius, fill=(20, 40, 80, 38))
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        img.alpha_composite(sh)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(box, radius, fill=fill + (alpha,), outline=outline, width=3 if outline else 0)
    img.alpha_composite(lay)


def pill(draw, xy, text, fnt, bg, fg, padx=28, pady=14, radius=None):
    x, y = xy
    tw = draw.textlength(text, font=fnt)
    asc, desc = fnt.getmetrics()
    h = asc + desc + pady * 2 - 10
    r = radius if radius is not None else h // 2
    draw.rounded_rectangle((x, y, x + tw + padx * 2, y + h), r, fill=bg)
    draw.text((x + padx, y + pady - 4), text, font=fnt, fill=fg)
    return x + tw + padx * 2, y + h
