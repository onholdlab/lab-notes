"""算分（全用程式）。命中＝這條指出的句子落在已知問題的句子上，而且這條的說明含有該問題的任一關鍵詞。
同時算「只看位置」的命中當上限。三次合併用「句子重疊就併成一條、依幾次提到排序」。
"""
import json, os, re, sys, glob, random, itertools, unicodedata, statistics
from collections import defaultdict

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    import opencc
    _S2T = opencc.OpenCC('s2t')
    def s2t(x): return _S2T.convert(x)
except Exception:
    def s2t(x): return x

def norm(x):
    x = unicodedata.normalize('NFKC', x or '')
    x = s2t(x).lower()
    return re.sub(r'\s+', '', x)

def load_json(p):
    return json.load(open(p, encoding='utf-8'))

def load_set(root=os.path.join(EXP, 'testset')):
    docs = {os.path.basename(p)[:-5]: load_json(p) for p in sorted(glob.glob(os.path.join(root, 'docs', '*.json')))}
    keys = {os.path.basename(p)[:-5]: load_json(p) for p in sorted(glob.glob(os.path.join(root, 'keys', '*.json')))}
    return docs, keys

def parse_issues(text):
    """從模型輸出取出 issues；抓第一個能解析的 JSON 物件。"""
    if not text:
        return []
    t = text.strip()
    t = re.sub(r'^```(?:json)?', '', t).strip()
    t = re.sub(r'```$', '', t).strip()
    cands = [t]
    m = re.search(r'\{.*\}', t, re.S)
    if m:
        cands.append(m.group(0))
    for c in cands:
        try:
            obj = json.loads(c)
            iss = obj.get('issues', []) if isinstance(obj, dict) else obj
            out = []
            for it in iss:
                if not isinstance(it, dict):
                    continue
                ss = it.get('sentences') or it.get('sentence') or []
                if isinstance(ss, str):
                    ss = [ss]
                ss = [re.sub(r'[^S0-9]', '', str(s).upper()) for s in ss]
                ss = ['S%02d' % int(s[1:]) for s in ss if re.fullmatch(r'S\d+', s)]
                out.append({'sentences': ss[:2], 'problem': str(it.get('problem', ''))})
            return out
        except Exception:
            continue
    # 備援（2026-12-20 21:4x 加，所有做法一律適用）：模型偶爾把 "problem": "…"} 寫成 "…"]}，JSON 讀不了；改用正規式逐條取出
    found = re.findall(r'"sentences"\s*:\s*\[([^\]]*)\]\s*,\s*"problem"\s*:\s*"((?:[^"\\]|\\.)*)"', t)
    if found:
        out = []
        for ss, prob in found:
            ids = ['S%02d' % int(x) for x in re.findall(r'S(\d+)', ss.upper())]
            out.append({'sentences': ids[:2], 'problem': prob})
        return out
    return None  # 解析失敗

def kw_hit(problem_text, keywords):
    pt = norm(problem_text)
    return any(norm(k) and norm(k) in pt for k in keywords)

def match(issues, problems, use_kw=True, k=8):
    got = {}
    for i, iss in enumerate((issues or [])[:k]):
        ss = set(iss['sentences'])
        for p in problems:
            if p['pid'] in got:
                continue
            if ss & set(p['anchors']) and (not use_kw or kw_hit(iss['problem'], p['keywords'])):
                got[p['pid']] = i
                break
    return got

def aggregate(runs, k=8):
    """runs：幾次各自的 issues。句子有重疊的條目併成一群；依「幾次有提到」、最好的名次排序，取前 k 群。"""
    items = []
    for r, iss in enumerate(runs):
        for rank, it in enumerate((iss or [])[:k]):
            if it['sentences']:
                items.append((r, rank, it))
    parent = list(range(len(items)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b in itertools.combinations(range(len(items)), 2):
        if set(items[a][2]['sentences']) & set(items[b][2]['sentences']):
            parent[find(a)] = find(b)
    groups = defaultdict(list)
    for i in range(len(items)):
        groups[find(i)].append(items[i])
    clusters = []
    for g in groups.values():
        support = len({r for r, _, _ in g})
        best = min(rank for _, rank, _ in g)
        mean = statistics.mean(rank for _, rank, _ in g)
        cnt = defaultdict(lambda: [0, 99])
        for _, rank, it in g:
            for s in it['sentences']:
                cnt[s][0] += 1; cnt[s][1] = min(cnt[s][1], rank)
        top = sorted(cnt, key=lambda s: (-cnt[s][0], cnt[s][1], s))[:2]
        clusters.append(((-support, best, mean), {'sentences': top, 'problem': ' / '.join(it['problem'] for _, _, it in g)}))
    clusters.sort(key=lambda c: c[0])
    return [c[1] for c in clusters[:k]]

def load_outputs(outdir=os.path.join(EXP, 'out')):
    """回傳 {(doc, arm, run): issues 或 None}。"""
    res = {}
    for p in glob.glob(os.path.join(outdir, '*', '*.json')):
        doc = os.path.basename(os.path.dirname(p))
        name = os.path.basename(p)[:-5]
        arm, run = name.rsplit('_', 1)
        o = load_json(p)
        res[(doc, arm, int(run))] = {'issues': parse_issues(o.get('text', '')), 'usage': o.get('usage', {})}
    return res

def boot_diff(per_doc_a, per_doc_b, n=10000, seed=1):
    docs = sorted(set(per_doc_a) & set(per_doc_b))
    rnd = random.Random(seed)
    diffs = []
    for _ in range(n):
        smp = [rnd.choice(docs) for _ in docs]
        diffs.append(statistics.mean(per_doc_a[d] - per_doc_b[d] for d in smp))
    diffs.sort()
    point = statistics.mean(per_doc_a[d] - per_doc_b[d] for d in docs)
    return point, diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]

if __name__ == '__main__':
    docs, keys = load_set()
    outs = load_outputs()
    print('docs', len(docs), 'keys', len(keys), 'outputs', len(outs),
          'parse-fail', sum(1 for v in outs.values() if v['issues'] is None))


def aggregate_v2(runs, k=8):
    """2026-12-20 21:5x 加（看過前 12 份結果後加，標為後加）：不串連的合併。
    依名次由前往後掃，每條只跟各群的「第一條」比句子；同一群每次最多收一條；依「幾次提到」、最好名次排序，取前 k 群。"""
    items = []
    for r, iss in enumerate(runs):
        for rank, it in enumerate((iss or [])[:k]):
            if it['sentences']:
                items.append((rank, r, it))
    items.sort(key=lambda x: (x[0], x[1]))
    groups = []
    for rank, r, it in items:
        for g in groups:
            if r not in g['runs'] and set(it['sentences']) & set(g['seed']['sentences']):
                g['runs'].add(r); g['ranks'].append(rank); g['texts'].append(it['problem']); break
        else:
            groups.append({'seed': it, 'runs': {r}, 'ranks': [rank], 'texts': [it['problem']]})
    groups.sort(key=lambda g: (-len(g['runs']), min(g['ranks']), sum(g['ranks']) / len(g['ranks'])))
    return [{'sentences': g['seed']['sentences'], 'problem': ' / '.join(g['texts'])} for g in groups[:k]]
