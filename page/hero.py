"""Pack a picture for the page: python3 hero.py FILE MAX_KB MAX_WIDTH > out.webp   (needs Pillow; build.mjs calls it)"""
import io,sys
from PIL import Image
f,kb,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
try: im=Image.open(f).convert('RGB')
except Exception as e: sys.stderr.write(f'{f} is not a whole picture: {e}\n'); sys.exit(3)
if im.width>w: im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
for q in (95,93,90,86,82,78,74,70,65,60,54,48,40):
    b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=4)
    if b.tell()<=kb*1000: break
sys.stderr.write(f'{f} {im.width} x {im.height}, quality {q}, {b.tell()//1000} kB\n'); sys.stdout.buffer.write(b.getvalue())
