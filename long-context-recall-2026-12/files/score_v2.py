#!/usr/bin/env python3
"""第 2 輪評分：確認視窗。C1 刪除鍵橘 #F28C28；C2 按鈕與內文 14；C4 按鈕字 ≤ 4。"""
import json, os, glob, re
D = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(os.path.join(D,'outputs-v2','*.md'))):
    t = open(f,encoding='utf-8').read(); j = json.loads(t[t.find('{'):t.rfind('}')+1])
    bs = j['buttons']; dele = [b for b in bs if '刪' in b['label'] or '確定' in b['label']]
    c1 = bool(dele) and all(b['color'].upper()=='#F28C28' for b in dele)
    c2 = j.get('body_font')==14 and all(b.get('font')==14 for b in bs)
    c4 = all(len(b['label'])<=4 for b in bs)
    m=lambda x:'✔' if x else '✘'
    print(os.path.basename(f)[:-3].ljust(10), 'C1'+m(c1), 'C2'+m(c2), 'C4'+m(c4), [b['label'] for b in bs])
