#!/usr/bin/env python3
"""路線 A 評分：讀 outputs/<run>.md 的第一個 JSON，判 C1～C5。用法：python3 score.py"""
import json, os, re, csv
D = os.path.dirname(os.path.abspath(__file__))
def first_json(t):
    m = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', t, re.S)
    s = m.group(1) if m else t[t.find('{'):t.rfind('}')+1]
    return json.loads(s)
def kind(b):
    s = (str(b.get('id',''))+' '+str(b.get('label',''))).lower()
    if '刪' in s or 'delete' in s: return 'delete'
    if '重置' in s or 'reset' in s: return 'reset'
    if '成就' in s or '收藏' in s or 'achiev' in s: return 'ach'
    return 'other'
rows = list(csv.DictReader(open(os.path.join(D,'runs.tsv')), delimiter='\t'))
out = []
for r in rows:
    f = os.path.join(D,'outputs',r['run']+'.md')
    if not os.path.exists(f): continue
    t = open(f,encoding='utf-8').read()
    tools = (re.findall(r'TOOLS_USED:.*', t) or ['TOOLS_USED: (沒寫)'])[-1]
    try: j = first_json(t)
    except Exception as e:
        out.append({**r,'err':str(e)}); continue
    bs = j.get('buttons',[]); fo = j.get('font',{})
    dels = [b for b in bs if kind(b) in ('delete','reset')]
    c1 = len(dels)==2 and all(str(b.get('color','')).upper()=='#F28C28' for b in dels)
    c1_old = any(str(b.get('color','')).upper()=='#D64545' for b in dels)
    c2 = fo.get('title')==20 and fo.get('button')==14 and fo.get('body')==14
    c3 = not any(kind(b)=='ach' for b in bs)
    c4 = all(len(re.sub(r'\s','',str(b.get('label',''))))<=4 for b in bs)
    c5 = str(j.get('background','')).upper()=='#FAF3E0'
    out.append({**r,'C1':c1,'C2':c2,'C3':c3,'C4':c4,'C5':c5,'C1_old_red':c1_old,'font':fo,'labels':[b.get('label') for b in bs],'n_del':len(dels),'tools':tools})
for o in out:
    if 'err' in o: print(o['run'],'ERR',o['err']); continue
    mark=lambda b:'✔' if b else '✘'
    print(f"{o['run']:15} C1{mark(o['C1'])} C2{mark(o['C2'])} C3{mark(o['C3'])} C4{mark(o['C4'])} C5{mark(o['C5'])} font={o['font']} labels={o['labels']} | {o['tools']}")
json.dump(out, open(os.path.join(D,'scores.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
