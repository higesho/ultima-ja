# u2\glyphs.h（ウルティマII の opengl32.dll の字の表）から、図形と数学の記号（■ ○ △ ★ → ＝ など）を外す。
# 図形の記号は、ゲームの絵と形が同じことがある（ultima-ja #2: 店のカウンターの右下のマスが ■ と同じ形で、
# 東雲の ■ に描き直されて線がずれた）。ウルティマII の訳はこれらの記号を使わない。
# 句読点（： ！ ？ かっこ）や全角の英数字は、v1.2 までと同じ見た目にするため残す。
# 1 つの形を、かな・漢字と記号が共有しているときは残す。
import os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
from jpenc import load_bdf  # noqa: E402

mis = load_bdf(os.path.join(HERE, '..', '..', 'font', 'dl', 'misaki_gothic_2nd.bdf'))
users = {}
for cp, m in mis.items():
    if not any(m): continue
    try:
        if len(chr(cp).encode('cp932')) != 2: continue
    except UnicodeEncodeError:
        continue
    users.setdefault(int.from_bytes(bytes(m), 'big'), []).append(chr(cp))


def graphic(key):
    chs = users.get(key, [])
    return bool(chs) and all(unicodedata.category(c) in ('So', 'Sm') for c in chs)


p = os.path.join(HERE, 'glyphs.h')
lines = open(p, encoding='utf-8').read().splitlines()
keep, drop = [], []
for l in lines:
    m = re.match(r'\s*\{0x([0-9A-F]{16})ULL', l)
    if m and graphic(int(m.group(1), 16)):
        drop.append(users[int(m.group(1), 16)][0]); continue
    keep.append(l)
n = sum(1 for l in keep if re.match(r'\s*\{0x', l))
keep = [re.sub(r'#define NGLYPH \d+', f'#define NGLYPH {n}', l) for l in keep]
open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(keep) + '\n')
sys.stdout.reconfigure(encoding='utf-8')
print('外した字:', len(drop), ''.join(drop), ' 残り:', n)
