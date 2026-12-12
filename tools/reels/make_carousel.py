"""Render a 1080x1350 carousel from a JSON spec.

Usage: python3 make_carousel.py spec.json
Spec: {"brand": "visa|paws|scholar", "out_dir": "...", "prefix": "carousel", "slides": [...]}
Slide types:
  cover {eyebrow, title, emph, sub}
  list  {title, rows: [[n, text], ...]}
  item  {n, title, fact (short), body}
  cta   {kit, price: "", rows: [], line: "Link in bio"}
Outputs <prefix>-01.jpg ... as JPEG quality 90.
"""
import json, os, sys
from PIL import Image, ImageDraw
from brand import BRANDS, font, background, logo, wrap, card, pill
from make_reel import text_block, arrow, check_icon, norm

W, H = 1080, 1350
ROOT = os.path.dirname(os.path.abspath(__file__))


def slide(b, s, k, n):
    img = background(b, W, H).convert('RGBA')
    d = ImageDraw.Draw(img)
    navy, prim, acc = b['navy'], b['primary'], b['accent']
    X, CW = 90, 900
    t = s['type']
    if t == 'cta':
        lg = logo(b, int(b['cta_logo_h'] * 0.8))
        img.alpha_composite(lg, ((W - lg.width) // 2, 140))
        y = 140 + lg.height + 70
    else:
        lg = logo(b, int(b['logo_h'] * 0.72))
        img.alpha_composite(lg, (X, 70))
        y = 70 + lg.height + 90
    d = ImageDraw.Draw(img)
    if t == 'cover':
        if s.get('eyebrow'):
            pill(d, (X, y), s['eyebrow'].upper(), font(b['body'], 40), prim, (255, 255, 255))
            y += 110
        f = font(b['head'], 104)
        em = {norm(e) for w in s.get('emph', []) for e in w.split()}
        lines = wrap(d, s['title'], f, CW)
        while len(lines) > 4:
            f = font(b['head'], f.size - 8); lines = wrap(d, s['title'], f, CW)
        for line in lines:
            cx = X
            for w in line.split(' '):
                tw = d.textlength(w, font=f)
                if norm(w) in em:
                    d.rounded_rectangle((cx - 12, y + 8, cx + tw + 12, y + f.size + 14), 14, fill=b['hl'])
                d.text((cx, y), w, font=f, fill=navy)
                cx += tw + d.textlength(' ', font=f)
            y += int(f.size * 1.12)
        y += 30
        fs = font(b['body'], 50)
        for line in wrap(d, s.get('sub', ''), fs, CW):
            d.text((X, y), line, font=fs, fill=prim); y += 62
    elif t == 'item':
        d.rounded_rectangle((X, y, X + 150, y + 150), 30, fill=prim)
        fn = font(b['head'], 92)
        nt = str(s['n'])
        d.text((X + 75 - d.textlength(nt, font=fn) / 2, y + 18), nt, font=fn, fill=(255, 255, 255))
        y += 200
        y, _ = text_block(img, b, s['title'], None, b['head'], 84, X, y, CW, navy, acc, max_lines=2, min_size=60)
        d = ImageDraw.Draw(img)
        y += 10
        if s.get('fact'):
            ff = font(b['body'], 64)
            fw = d.textlength(s['fact'], font=ff)
            d.rounded_rectangle((X - 14, y, X + fw + 30, y + 100), 20, fill=b['hl'])
            d.text((X + 8, y + 10), s['fact'], font=ff, fill=navy)
            y += 140
        fb = font(b['text'], 50)
        for line in wrap(d, s['body'], fb, CW):
            d.text((X, y), line, font=fb, fill=navy); y += 64
    elif t == 'list':
        y, _ = text_block(img, b, s['title'], s.get('emph'), b['head'], 84, X, y, CW, navy, acc, max_lines=3, min_size=60)
        d = ImageDraw.Draw(img)
        y += 30
        fr = font(b['text'], 44)
        for num, txt in s['rows']:
            tl = wrap(d, txt, fr, CW - 150)
            h = max(110, 50 + len(tl) * 54)
            card(img, (X, y, X + CW, y + h))
            d = ImageDraw.Draw(img)
            d.ellipse((X + 28, y + h / 2 - 32, X + 92, y + h / 2 + 32), fill=prim)
            fn = font(b['body'], 38)
            d.text((X + 60 - d.textlength(str(num), font=fn) / 2, y + h / 2 - 26), str(num), font=fn, fill=(255, 255, 255))
            ty = y + (h - len(tl) * 54) / 2 - 2
            for line in tl:
                d.text((X + 120, ty), line, font=fr, fill=navy); ty += 54
            y += h + 20
    elif t == 'cta':
        fk = font(b['body'], 52)
        kl = wrap(d, s['kit'], fk, CW - 100)
        rows = s.get('rows', [])
        fr = font(b['text'], 42)
        h = 90 + len(kl) * 64 + len(rows) * 60 + (70 if s.get('price') else 30)
        card(img, (X, y, X + CW, y + h))
        d = ImageDraw.Draw(img)
        yy = y + 50
        for line in kl:
            d.text((X + 50, yy), line, font=fk, fill=navy); yy += 64
        for r in rows:
            check_icon(d, X + 66, yy + 30, 17, acc)
            d.text((X + 100, yy + 4), r, font=fr, fill=navy); yy += 60
        if s.get('price'):
            d.text((X + 50, yy + 10), s['price'], font=font(b['head'], 56), fill=prim)
        y += h + 60
        fl = font(b['head'], 68)
        line = s.get('line', 'Link in bio')
        lw = d.textlength(line, font=fl)
        d.rounded_rectangle(((W - lw) / 2 - 50, y, (W + lw) / 2 + 50, y + 116), 58, fill=prim)
        d.text(((W - lw) / 2, y + 14), line, font=fl, fill=(255, 255, 255))
        y += 170
        fs = font(b['body'], 40)
        for l2 in wrap(d, s.get('sub', 'Save this for later. Send it to someone who needs it.'), fs, CW):
            d.text((X, y), l2, font=fs, fill=navy); y += 50
    # footer
    ff = font(b['body'], 38)
    d.text((X, H - 110), b['domain'], font=ff, fill=navy)
    pg = f'{k}/{n}'
    pw = d.textlength(pg, font=ff)
    d.text((W - X - pw, H - 110), pg, font=ff, fill=navy)
    if k < n:
        arrow(d, W - X - pw - 90, H - 88, 50, navy, w=5)
    return img.convert('RGB')


def render(path):
    spec = json.load(open(path))
    b = BRANDS[spec['brand']]
    out = spec['out_dir'] if os.path.isabs(spec['out_dir']) else os.path.join(ROOT, spec['out_dir'])
    os.makedirs(out, exist_ok=True)
    n = len(spec['slides'])
    files = []
    for k, s in enumerate(spec['slides'], 1):
        p = os.path.join(out, f"{spec.get('prefix', 'carousel')}-{k:02d}.jpg")
        slide(b, s, k, n).save(p, quality=90)
        files.append(p)
    print(json.dumps(files))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        render(p)
