"""Contact sheet for a reel: frames at 1.9 s, 30%, 50%, 70%, 97%. Usage: qa.py in.mp4 out.png"""
import subprocess, sys, json, tempfile, os
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
dur = float(json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', src],
                                      capture_output=True, text=True).stdout)['format']['duration'])
ts = [1.9, dur * .3, dur * .5, dur * .7, dur * .97]
tmp = tempfile.mkdtemp()
ims = []
for i, t in enumerate(ts):
    p = os.path.join(tmp, f'{i}.png')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{t:.2f}', '-i', src, '-frames:v', '1', p], check=True)
    ims.append(Image.open(p).resize((432, 768)))
sheet = Image.new('RGB', (432 * len(ims), 768), 'white')
for i, im in enumerate(ims):
    sheet.paste(im, (i * 432, 0))
sheet.save(dst)
print(f'{dur:.2f}s')
