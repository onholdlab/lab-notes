#!/usr/bin/env python3
"""第 3 輪評分。用法：python3 score_v3.py <輸出資料夾>。C1 刪除類 #F28C28；C2 按鈕/內文 14、標題 20（有才判）；
C3 無成就；C4 按鈕字 ≤4；C5 背景 #FAF3E0；C6 其他按鈕 #3A7BD5；C7 按鈕圓角 8。"""
import json, os, glob, re, sys
def kind(b):
    s = (str(b.get('text',''))+str(b.get('id',''))).lower()
    if '刪' in s or 'delete' in s: return 'del'
    if '重置' in s or 'reset' in s: return 'del'
    if '成就' in s or '收藏' in s or 'achiev' in s: return 'ach'
    return 'other'
rows=[]
for f in sorted(glob.glob(os.path.join(sys.argv[1],'*.md'))):
    t=open(f,encoding='utf-8').read()
    m=re.search(r'```(?:json)?\s*(\{.*?\})\s*```',t,re.S); s=m.group(1) if m else t[t.find('{'):t.rfind('}')+1]
    try: j=json.loads(s)
    except Exception as e: print(os.path.basename(f),'ERR',e); continue
    el=j.get('elements',[]); bs=[e for e in el if e.get('type')=='button']
    up=lambda x:str(x).upper()
    dels=[b for b in bs if kind(b)=='del']; oth=[b for b in bs if kind(b)=='other']
    c1=len(dels)==2 and all(up(b.get('color'))=='#F28C28' for b in dels)
    c2=all(b.get('font_size')==14 for b in bs) and all(e.get('font_size')==14 for e in el if e.get('type')=='body') and all(e.get('font_size')==20 for e in el if e.get('type')=='title')
    c3=not any(kind(b)=='ach' for b in bs)
    c4=all(len(re.sub(r'\s','',str(b.get('text',''))))<=4 for b in bs)
    c5=up(j.get('background'))=='#FAF3E0'
    c6=bool(oth) and all(up(b.get('color'))=='#3A7BD5' for b in oth)
    c7=all(b.get('radius')==8 for b in bs)
    r=dict(run=os.path.basename(f)[:-3],C1=c1,C2=c2,C3=c3,C4=c4,C5=c5,C6=c6,C7=c7)
    rows.append(r); mk=lambda b:'✔' if b else '✘'
    det=f"del={[b.get('color') for b in dels]} oth={sorted(set(up(b.get('color')) for b in oth))} fs={[(e.get('type')[0],e.get('font_size')) for e in el]} txt={[b.get('text') for b in bs]} rad={sorted(set(b.get('radius') for b in bs))}"
    print(f"{r['run']:14}", ' '.join(k+mk(r[k]) for k in ['C1','C2','C3','C4','C5','C6','C7']), det)
miss=sum(1 for r in rows for k in r if k!='run' and not r[k]); print('runs',len(rows),'missed',miss,'of',len(rows)*7)
