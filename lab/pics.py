"""Pictures go into the log, as that is all that can be read from outside: tests on the other side put them together again."""
import base64, glob, io, os, sys
from PIL import Image
for f in sorted(glob.glob((sys.argv[1] if len(sys.argv) > 1 else 'pictures') + '/*.png')):
    m = Image.open(f).convert('RGB'); m.thumbnail((1400, 1400)); o = io.BytesIO(); m.save(o, 'JPEG', quality=60); b = base64.b64encode(o.getvalue()).decode()
    for i in range(0, len(b), 6000): print(f'PIC:{os.path.basename(f)[:-4]}.jpg:{i // 6000}:{b[i:i + 6000]}')
