"""Render a branded 1080x1920 reel from a JSON spec.

Usage: python3 make_reel.py spec.json
Spec: {"brand": "visa|paws|scholar", "out": "out/x.mp4", "speed": 1.05, "scenes": [...]}
Scene types: hook, stat, myth, quiz, point, compare, timeline, cta. Every scene has "say".
Optional per scene: "tts" (text actually spoken, if it must differ from the caption text).
Reveal words: the first occurrence of the word (case-insensitive, punctuation stripped) in "say".
"""
import json, os, re, subprocess, sys, tempfile, shutil
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
from brand import BRANDS, font, background, logo, wrap, card, pill

W, H = 1080, 1920
ROOT = os.path.dirname(os.path.abspath(__file__))
_kok = None


def tts(text, speed):
    global _kok
    if _kok is None:
        from kokoro_onnx import Kokoro
        _kok = Kokoro(os.path.join(ROOT, 'models/kokoro-v1.0.onnx'), os.path.join(ROOT, 'models/voices-v1.0.bin'))
    s, sr = _kok.create(text, voice='af_heart', speed=speed, lang='en-us')
    s = np.asarray(s, dtype=np.float32)
    env = np.abs(s)
    thr = 0.02 * env.max()
    idx = np.where(env > thr)[0]
    a, b = (idx[0], idx[-1]) if len(idx) else (0, len(s) - 1)
    a = max(0, a - int(0.03 * sr)); b = min(len(s), b + int(0.06 * sr))
    return s[a:b], sr


def words_of(text):
    return text.split()


def norm(w):
    return re.sub(r'[^a-z0-9£€$%]', '', w.lower())


def word_times(words, dur):
    wts = [len(norm(w)) + 2.5 + (2.0 if re.search(r'[.,:;!?]$', w) else 0) for w in words]
    tot = sum(wts)
    t, out = 0.0, []
    for w in wts:
        out.append(t)
        t += dur * w / tot
    return out


def find_word(words, target, start=0):
    tn = norm(target)
    for i in range(start, len(words)):
        if norm(words[i]) == tn:
            return i
    raise ValueError(f'reveal word "{target}" not in say text')


# ---------------- drawing ----------------

class Ctx:
    def __init__(self, b, bold=False):
        self.b = b
        self.bold = bold

    def fg(self):
        return (255, 255, 255) if self.bold else self.b['navy']


def base(b, bold=False, big_logo=False):
    if bold:
        top = np.array(b['primary'], np.float32)
        img = Image.new('RGB', (W, H), b['primary'])
        ys = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        arr = top * (1 - 0.25 * ys) + np.array(b['navy'], np.float32) * 0.25 * ys
        img = Image.fromarray(np.broadcast_to(arr, (H, W, 3)).astype(np.uint8))
    else:
        img = background(b, W, H)
    img = img.convert('RGBA')
    if big_logo:
        lg = logo(b, b['cta_logo_h'])
        img.alpha_composite(lg, ((W - lg.width) // 2, 190))
    else:
        lg = logo(b, b['logo_h'])
        x = (W - lg.width) // 2
        if bold:
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((x - 40, b['logo_y'] - 22, x + lg.width + 40, b['logo_y'] + lg.height + 22), 48, fill=(255, 255, 255))
        img.alpha_composite(lg, (x, b['logo_y']))
    return img


def progress(img, b, frac, bold):
    d = ImageDraw.Draw(img)
    segs, x0, x1, y, gap = 3, 60, 1020, 44, 10
    sw = (x1 - x0 - gap * (segs - 1)) / segs
    on = (255, 255, 255) if bold else b['primary']
    off = (255, 255, 255, 90) if bold else b['navy']
    for i in range(segs):
        sx = x0 + i * (sw + gap)
        d.rounded_rectangle((sx, y, sx + sw, y + 8), 4, fill=(205, 215, 228) if not bold else (120, 140, 210))
        f = min(max(frac * segs - i, 0), 1)
        if f > 0:
            d.rounded_rectangle((sx, y, sx + sw * f, y + 8), 4, fill=on if not bold else (255, 255, 255))


def text_block(img, b, text, emph, spec, size, x, y, width, color, accent, max_lines=6, line_h=1.08, min_size=56):
    d = ImageDraw.Draw(img)
    while True:
        f = font(spec, size)
        lines = wrap(d, text, f, width)
        if len(lines) <= max_lines and all(d.textlength(l, font=f) <= width for l in lines) or size <= min_size:
            break
        size -= 6
    lh = int(size * line_h)
    em = {norm(e) for w in (emph or []) for e in w.split()}
    for i, line in enumerate(lines):
        ly = y + i * lh
        d.text((x, ly), line, font=f, fill=color)
        if em:
            cx = x
            for w in line.split(' '):
                tw = d.textlength(w, font=f)
                if norm(w) in em:
                    uy = ly + int(size * 1.02)
                    d.rounded_rectangle((cx, uy, cx + tw, uy + max(8, size // 14)), 6, fill=accent)
                cx += tw + d.textlength(' ', font=f)
    return y + len(lines) * lh, size


def check_icon(d, cx, cy, r, bg, fg=(255, 255, 255)):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg)
    w = max(4, r // 4)
    d.line([(cx - r * 0.45, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)], fill=fg, width=w, joint='curve')


def x_icon(d, cx, cy, r, bg, fg=(255, 255, 255)):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg)
    k, w = r * 0.38, max(4, r // 4)
    d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=fg, width=w)
    d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=fg, width=w)


def arrow(d, x, y, size, color, w=7):
    d.line([(x, y), (x + size, y)], fill=color, width=w)
    d.line([(x + size * 0.55, y - size * 0.42), (x + size, y), (x + size * 0.55, y + size * 0.42)], fill=color, width=w, joint='curve')


def draw_scene(s, b, step, bold_ctx):
    """Return RGBA image for scene s at reveal step."""
    t = s['type']
    bold = s.get('style') == 'bold' and t == 'hook'
    img = base(b, bold=bold, big_logo=(t == 'cta'))
    d = ImageDraw.Draw(img)
    navy, prim, acc = b['navy'], b['primary'], b['accent']
    X, CW = 80, 920
    if t == 'hook':
        fg = (255, 255, 255) if bold else navy
        eb_col = (210, 222, 255) if bold else acc
        y = 420
        if s.get('eyebrow'):
            d.text((X, y), s['eyebrow'].upper(), font=font(b['text'], 40), fill=eb_col)
            y += 100
        text_block(img, b, s['text'], s.get('emph'), b['head'], 150, X, y, CW, fg, (255, 255, 255) if bold else acc, max_lines=6)
    elif t == 'stat':
        f = font(b['text'], 38)
        tw = d.textlength(s['eyebrow'].upper(), font=f)
        pill(d, ((W - tw - 56) / 2, 440), s['eyebrow'].upper(), f, navy, (255, 255, 255))
        size = 200
        fv = font(b['head'], size)
        while d.textlength(s['value'], font=fv) > 900:
            size -= 10; fv = font(b['head'], size)
        vw = d.textlength(s['value'], font=fv)
        asc, desc = fv.getmetrics()
        y0 = 560
        d.rounded_rectangle(((W - vw) / 2 - 36, y0, (W + vw) / 2 + 36, y0 + asc + desc - 10), 40, fill=b['hl'])
        d.text(((W - vw) / 2, y0 - 6), s['value'], font=fv, fill=navy)
        fl = font(b['body'], 60)
        ly = y0 + asc + desc + 40
        for line in wrap(d, s['label'], fl, 880):
            lw = d.textlength(line, font=fl)
            d.text(((W - lw) / 2, ly), line, font=fl, fill=navy)
            ly += 70
    elif t == 'myth':
        y = 430
        f = font(b['body'], 70)
        lines = wrap(d, s['myth'], f, 820)
        h1 = 150 + len(lines) * 82
        card(img, (X, y, X + CW, y + h1), alpha=235 if step else 255)
        d = ImageDraw.Draw(img)
        pill(d, (X + 48, y + 40), 'MYTH', font(b['body'], 40), b['bad'], (255, 255, 255))
        col = b['muted'] if step else navy
        for i, line in enumerate(lines):
            ly = y + 130 + i * 82
            d.text((X + 48, ly), line, font=f, fill=col)
            if step:
                lw = d.textlength(line, font=f)
                d.line([(X + 48, ly + 44), (X + 48 + lw, ly + 44)], fill=b['bad'], width=8)
        if step:
            y2 = y + h1 + 50
            lines2 = wrap(d, s['fact'], f, 820)
            h2 = 150 + len(lines2) * 82
            card(img, (X, y2, X + CW, y2 + h2), outline=acc)
            d = ImageDraw.Draw(img)
            pill(d, (X + 48, y2 + 40), s.get('label', 'FACT'), font(b['body'], 40), prim, (255, 255, 255))
            for i, line in enumerate(lines2):
                d.text((X + 48, y2 + 130 + i * 82), line, font=f, fill=navy)
    elif t == 'quiz':
        pill(d, (X, 400), 'QUICK QUIZ', font(b['body'], 36), navy, (255, 255, 255))
        yb, _ = text_block(img, b, s['question'], s.get('emph'), b['head'], 84, X, 490, CW, navy, acc, max_lines=3)
        d = ImageDraw.Draw(img)
        y = yb + 40
        fo = font(b['body'], 54)
        for i, o in enumerate(s['options']):
            right = step and i == s['answer']
            faded = step and not right
            card(img, (X, y, X + CW, y + 130), fill=(b['hl'] if right else (255, 255, 255)), outline=navy if right else None, alpha=150 if faded else 255)
            d = ImageDraw.Draw(img)
            lc = (180, 186, 196) if faded else navy
            d.rounded_rectangle((X + 30, y + 37, X + 86, y + 93), 12, fill=lc if not faded else (226, 230, 236))
            d.text((X + 44, y + 38), 'ABC'[i], font=font(b['body'], 40), fill=(255, 255, 255) if not faded else (160, 166, 176))
            d.text((X + 120, y + 30), o, font=fo, fill=lc)
            if right:
                check_icon(d, X + CW - 70, y + 65, 30, navy)
            y += 160
    elif t in ('point', 'compare', 'timeline'):
        y = 400
        if t == 'point' and s.get('n') is not None:
            d.ellipse((X, y, X + 118, y + 118), fill=prim)
            n = str(s['n']); fn = font(b['head'], 64)
            d.text((X + 59 - d.textlength(n, font=fn) / 2, y + 18), n, font=fn, fill=(255, 255, 255))
            y += 160
        if t == 'compare' and s.get('vs'):
            d.ellipse((X, y, X + 118, y + 118), fill=prim)
            fn = font(b['head'], 56)
            d.text((X + 59 - d.textlength('VS', font=fn) / 2, y + 22), 'VS', font=fn, fill=(255, 255, 255))
            y += 160
        yb, _ = text_block(img, b, s['title'], s.get('emph'), b['head'], 92 if t != 'timeline' else 86, X, y, CW, navy, acc, max_lines=3, min_size=60)
        d = ImageDraw.Draw(img)
        y = yb + 40
        if t == 'point':
            rows = s['rows'][:step + 1] if s.get('progressive', True) else s['rows']
            fl = font(b['body'], 50)
            ft = font(b['text'], 44)
            labw = max(d.textlength(r[0], font=fl) for r in s['rows']) + 40
            for lab, txt in rows:
                tl = wrap(d, txt, ft, CW - labw - 70)
                h = max(130, 64 + len(tl) * 54)
                card(img, (X, y, X + CW, y + h))
                d = ImageDraw.Draw(img)
                d.text((X + 32, y + h / 2 - 30), lab, font=fl, fill=prim)
                ty = y + (h - len(tl) * 54) / 2 - 4
                for line in tl:
                    d.text((X + 32 + labw, ty), line, font=ft, fill=navy)
                    ty += 54
                y += h + 24
        elif t == 'compare':
            for k, (key, (lab, txt)) in enumerate((('bad', s['bad']), ('good', s['good']))):
                if k == 1 and not step:
                    break
                fl = font(b['body'], 60)
                tl = wrap(d, txt, fl, CW - 100)
                h = 130 + len(tl) * 70
                card(img, (X, y, X + CW, y + h), outline=(navy if k else None))
                d = ImageDraw.Draw(img)
                (x_icon if k == 0 else check_icon)(d, X + 56, y + 54, 22, b['bad'] if k == 0 else prim)
                d.text((X + 92, y + 32), lab.upper(), font=font(b['body'], 38), fill=b['bad'] if k == 0 else prim)
                for i, line in enumerate(tl):
                    d.text((X + 44, y + 96 + i * 70), line, font=fl, fill=navy)
                y += h + 30
        else:  # timeline
            items = s['items'][:step + 1]
            fl, ft = font(b['body'], 52), font(b['text'], 44)
            ys = []
            for lab, txt in items:
                tl = wrap(d, txt, ft, CW - 160)
                ys.append((y, lab, tl))
                y += 72 + len(tl) * 54 + 34
            if len(ys) > 1:
                d.line([(X + 62, ys[0][0] + 40), (X + 62, ys[-1][0] + 40)], fill=navy, width=6)
            for i, (iy, lab, tl) in enumerate(ys):
                last = i == len(ys) - 1
                d.ellipse((X + 32, iy + 10, X + 92, iy + 70), fill=navy)
                d.ellipse((X + 50, iy + 28, X + 74, iy + 52), fill=(255, 255, 255) if last else b['hl'])
                d.text((X + 130, iy + 6), lab, font=fl, fill=navy)
                for j, line in enumerate(tl):
                    d.text((X + 130, iy + 72 + j * 54), line, font=ft, fill=navy)
    elif t == 'cta':
        y = 190 + b['cta_logo_h'] + 110
        fk = font(b['body'], 48)
        kl = wrap(d, s['kit'], fk, 820)
        rows = s.get('rows', [])
        fr = font(b['text'], 40)
        h = 70 + len(kl) * 60 + len(rows) * 56 + 170
        card(img, (X, y, X + CW, y + h))
        d = ImageDraw.Draw(img)
        yy = y + 46
        for line in kl:
            d.text((X + 48, yy), line, font=fk, fill=navy); yy += 60
        for r in rows:
            check_icon(d, X + 64, yy + 28, 16, acc)
            d.text((X + 96, yy + 4), r, font=fr, fill=navy); yy += 56
        yy += 30
        fb = font(b['body'], 56)
        btn = s.get('button', 'Get the kit')
        bw = d.textlength(btn, font=fb) + 200
        d.rounded_rectangle((X + 46, yy, X + 46 + bw, yy + 118), 22, fill=prim)
        d.text((X + 106, yy + 24), btn, font=fb, fill=(255, 255, 255))
        arrow(d, X + 46 + bw - 110, yy + 60, 48, (255, 255, 255))
        fd = font(b['body'], 64)
        dw = d.textlength(b['domain'], font=fd)
        d.text(((W - dw) / 2, y + h + 40), b['domain'], font=fd, fill=prim)
    return img


def caption(img, b, words, cur, bold):
    """Draw the 2-3 word caption group containing word index cur."""
    groups, g = [], []
    for i, w in enumerate(words):
        g.append(i)
        if len(g) == 3 or re.search(r'[.,:;!?]$', w):
            groups.append(g); g = []
    if g:
        groups.append(g)
    grp = next(gr for gr in groups if cur in gr)
    d = ImageDraw.Draw(img)
    f = font(b['body'], 84)
    sp = d.textlength(' ', font=f)
    ws = [words[i] for i in grp]
    widths = [d.textlength(w, font=f) for w in ws]
    lines, line, lw = [], [], 0
    for i, wd in zip(grp, widths):
        if line and lw + sp + wd > 900:
            lines.append(line); line, lw = [], 0
        lw += (sp if line else 0) + wd
        line.append((i, wd))
    lines.append(line)
    y = 1450
    fg = (255, 255, 255) if bold else b['navy']
    stroke = b['navy'] if bold else (255, 255, 255)
    for line in lines:
        tot = sum(wd for _, wd in line) + sp * (len(line) - 1)
        x = (W - tot) / 2
        for i, wd in line:
            if i == cur:
                d.rounded_rectangle((x - 14, y - 2, x + wd + 14, y + 92), 18, fill=(255, 255, 255) if bold else b['primary'])
                d.text((x, y - 8), words[i], font=f, fill=b['primary'] if bold else (255, 255, 255))
            else:
                d.text((x, y - 8), words[i], font=f, fill=fg, stroke_width=6, stroke_fill=stroke)
            x += wd + sp
        y += 100


def render(spec_path):
    spec = json.load(open(spec_path))
    b = BRANDS[spec['brand']]
    speed = spec.get('speed', 1.05)
    out = spec['out'] if os.path.isabs(spec['out']) else os.path.join(ROOT, spec['out'])
    tmp = tempfile.mkdtemp(prefix='reel_')
    audio, sr = [], 24000
    gap = 0.14
    timeline, t0 = [], 0.0
    for si, s in enumerate(spec['scenes']):
        words = words_of(s['say'])
        a, sr = tts(s.get('tts', s['say']).replace(b['domain'], b['say_domain']), speed)
        dur = len(a) / sr
        wt = word_times(words, dur)
        # reveal steps
        reveals = []
        if s['type'] in ('myth', 'quiz', 'compare'):
            reveals = [find_word(words, s['reveal'])]
        elif s['type'] == 'point':
            rv = s.get('reveal')
            if rv:
                pos = 0
                for r in rv:
                    pos = find_word(words, r, pos); reveals.append(pos)
            else:
                n = len(s['rows'])
                reveals = [int(len(words) * k / n) for k in range(1, n)]
        elif s['type'] == 'timeline':
            rv = s.get('reveal')
            if rv:
                pos = 0
                for r in rv:
                    pos = find_word(words, r, pos); reveals.append(pos)
            else:
                n = len(s['items'])
                reveals = [int(len(words) * k / n) for k in range(1, n)]
        timeline.append(dict(s=s, words=words, wt=[t0 + x for x in wt], start=t0, dur=dur + gap, reveals=reveals))
        audio.append(a); audio.append(np.zeros(int(gap * sr), np.float32))
        t0 += dur + gap
    total = t0 + 0.5
    audio.append(np.zeros(int(0.5 * sr), np.float32))
    sf.write(os.path.join(tmp, 'a.wav'), np.concatenate(audio), sr)
    # frames
    entries, cache = [], {}
    for si, sc in enumerate(timeline):
        s = sc['s']
        bold = s.get('style') == 'bold' and s['type'] == 'hook'
        n = len(sc['words'])
        for wi in range(n):
            st = sum(1 for r in sc['reveals'] if wi >= r)
            key = (si, st)
            if key not in cache:
                cache[key] = draw_scene(s, b, st, bold)
            img = cache[key].copy()
            t_start = sc['wt'][wi]
            t_end = sc['wt'][wi + 1] if wi + 1 < n else (sc['start'] + sc['dur'] + (0.5 if si == len(timeline) - 1 else 0))
            progress(img, b, t_start / total, bold)
            caption(img, b, sc['words'], wi, bold)
            p = os.path.join(tmp, f'f{len(entries):04d}.png')
            img.convert('RGB').save(p)
            entries.append((p, t_end - t_start))
    if timeline:
        entries[0] = (entries[0][0], entries[0][1] + timeline[0]['wt'][0])
    with open(os.path.join(tmp, 'list.txt'), 'w') as fh:
        for p, du in entries:
            fh.write(f"file '{p}'\nduration {du:.4f}\n")
        fh.write(f"file '{entries[-1][0]}'\n")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'list.txt'),
                    '-i', os.path.join(tmp, 'a.wav'), '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '20', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], check=True)
    shutil.rmtree(tmp)
    nwords = sum(len(sc['words']) for sc in timeline)
    print(json.dumps(dict(out=out, seconds=round(total, 2), words=nwords)))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        render(p)
