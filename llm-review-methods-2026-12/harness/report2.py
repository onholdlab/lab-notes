"""第二輪分析：36 份合併（主要）、新 24 份單獨（複驗）、兩種合併方式、Sonnet 複驗、關鍵詞判定檢查。"""
import json, os, sys, glob, itertools, statistics, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'specs'))
from score import load_set, load_outputs, match, aggregate, aggregate_v2, boot_diff, EXP
import methods

def verdict(pt, lo, hi):
    if pt >= 0.05 and lo > 0: return '贏'
    if hi < 0.05: return '沒有比它好'
    return '未定'

def analyse(docs, keys, outs, b1_arms, b3_specs, aggs):
    D = sorted(docs)
    runs = collections.defaultdict(dict); usage = collections.defaultdict(list)
    for (d, arm, r), v in outs.items():
        if d in docs:
            runs[(d, arm)][r] = v['issues'] or []; usage[arm].append(v['usage'])
    probs = {d: keys[d]['problems'] for d in D}
    out = {'b1': {}, 'b1_type': {}, 'b1_false': {}, 'b3': {}, 'tok': {}}
    for arm in b1_arms:
        per, fal, ty = {}, {}, collections.defaultdict(list)
        for d in D:
            rr = runs.get((d, arm), {})
            if not rr: break
            ks, fs = [], []
            for iss in rr.values():
                h = match(iss, probs[d]); ks.append(len(h) / 6); fs.append(len(iss[:8]) - len(h))
                for p in probs[d]: ty[p['type']].append(1.0 if p['pid'] in h else 0.0)
            per[d] = statistics.mean(ks); fal[d] = statistics.mean(fs)
        if len(per) == len(D):
            out['b1'][arm] = per; out['b1_false'][arm] = statistics.mean(fal.values())
            out['b1_type'][arm] = {t: statistics.mean(v) for t, v in ty.items()}
        us = usage.get(arm, [])
        if us:
            out['tok'][arm] = (statistics.mean(u.get('input_tokens', 0) for u in us), statistics.mean(u.get('output_tokens', 0) for u in us))
    for aname, afun in aggs.items():
        for spec in b3_specs:
            per = {}
            for d in D:
                if spec == 'QBc':
                    a, b, c = [[v for _, v in sorted(runs.get((d, x), {}).items())] for x in ('QB', 'QB2', 'QB3')]
                    combos = [[x, y, z] for x in a for y in b for z in c]
                else:
                    combos = [list(t) for t in itertools.combinations([v for _, v in sorted(runs.get((d, spec), {}).items())], 3)]
                if not combos: break
                per[d] = statistics.mean(len(match(afun(c), probs[d])) / 6 for c in combos)
            if len(per) == len(D):
                out['b3'][(aname, spec)] = per
    return out

def mean(per): return statistics.mean(per.values())

def comp_rows(res, pairs, label):
    rows = []
    for a, b, tab in pairs:
        A = res['b1'].get(a) if tab == 'b1' else res['b3'].get(a)
        B = res['b1'].get(b) if tab == 'b1' else res['b3'].get(b)
        if A and B:
            pt, lo, hi = boot_diff(A, B)
            rows.append((label, a if isinstance(a, str) else f'{a[1]}×3（{a[0]}）', b if isinstance(b, str) else f'{b[1]}×3（{b[0]}）', pt, lo, hi, verdict(pt, lo, hi)))
    return rows

def main():
    d1, k1 = load_set(os.path.join(EXP, 'testset'))
    d2, k2 = load_set(os.path.join(EXP, 'testset2'))
    docs = {**d1, **d2}; keys = {**k1, **k2}
    oh = {**load_outputs(os.path.join(EXP, 'out')), **load_outputs(os.path.join(EXP, 'out2'))}
    osn = load_outputs(os.path.join(EXP, 'out_sonnet')) if os.path.isdir(os.path.join(EXP, 'out_sonnet')) else {}
    arms = ['D', 'DM', 'FCG', 'FCD', 'QB', 'QB2', 'QB3', 'AL', 'AS']
    specs = ['D', 'FCG', 'FCD', 'QB', 'QBc', 'AL', 'AS']
    aggs = {'v1串連': aggregate, 'v2不串連': aggregate_v2}
    L = ['# 第二輪結果', '']
    summary = {}
    for name, subset in [('36 份合併（主要）', docs), ('新 24 份（複驗）', d2), ('第一輪 12 份', d1)]:
        if not subset:
            continue
        res = analyse(subset, keys, oh, arms, specs, aggs)
        summary[name] = {'b1': {a: mean(v) for a, v in res['b1'].items()}, 'b3': {f'{k[0]}|{k[1]}': mean(v) for k, v in res['b3'].items()}}
        L += [f'## Haiku 5.5：{name}（{len(subset)} 份、{6 * len(subset)} 個已知問題）', '',
              '| 做法 | 預算1 抓到率 | 誤報條數 | T1 | T2 | T3 | 預算3（v2不串連） | 預算3（v1串連，登記） |', '|---|---:|---:|---:|---:|---:|---:|---:|']
        for a in arms:
            if a in res['b1']:
                t = res['b1_type'][a]
                v2 = res['b3'].get(('v2不串連', a)); v1 = res['b3'].get(('v1串連', a))
                L.append(f"| {a} | {mean(res['b1'][a]):.1%} | {res['b1_false'][a]:.2f} | {t.get('T1', 0):.0%} | {t.get('T2', 0):.0%} | {t.get('T3', 0):.0%} | {mean(v2):.1%} | {mean(v1):.1%} |" if v2 and v1 else
                         f"| {a} | {mean(res['b1'][a]):.1%} | {res['b1_false'][a]:.2f} | {t.get('T1', 0):.0%} | {t.get('T2', 0):.0%} | {t.get('T3', 0):.0%} | — | — |")
        qc2 = res['b3'].get(('v2不串連', 'QBc')); qc1 = res['b3'].get(('v1串連', 'QBc'))
        if qc2: L.append(f'| QB 互補（QB＋QB2＋QB3） | — | — | — | — | — | {mean(qc2):.1%} | {mean(qc1):.1%} |')
        pairs = [(m, x, 'b1') for m in ['QB', 'AL', 'AS'] for x in ['D', 'FCG', 'FCD']] + [('D', 'DM', 'b1')]
        for ag in ['v2不串連', 'v1串連']:
            pairs += [((ag, m), (ag, x), 'b3') for m in ['QB', 'QBc', 'AL', 'AS'] for x in ['D', 'FCD']]
        pairs += [(('v2不串連', 'D'), 'D', 'mix')]
        rows = comp_rows(res, [p for p in pairs if p[2] != 'mix'], name)
        A, B = res['b3'].get(('v2不串連', 'D')), res['b1'].get('D')
        if A and B:
            pt, lo, hi = boot_diff(A, B); rows.append((name, '多生幾次 D×3（v2）', '只跑一次 D', pt, lo, hi, verdict(pt, lo, hi)))
        L += ['', '| 比較（前者減後者） | 差距 | 95% 區間 | 判定 |', '|---|---:|---|---|']
        for _, a, b, pt, lo, hi, v in rows:
            L.append(f'| {a} 對 {b} | {pt * 100:+.1f} | {lo * 100:+.1f}～{hi * 100:+.1f} | {v} |')
        tok = res['tok']
        if name.startswith('36'):
            L += ['', '每次平均 token（輸入／輸出）：' + '、'.join(f'{a} {tok[a][0]:.0f}／{tok[a][1]:.0f}' for a in arms if a in tok)]
            # 從來沒被任何做法抓到的問題（可能是答案鍵有問題，或真的很難）
            never = []
            for d in sorted(subset):
                for p in keys[d]['problems']:
                    hit = any(p['pid'] in match(v['issues'] or [], keys[d]['problems']) for (dd, a, r), v in oh.items() if dd == d)
                    if not hit: never.append(p['pid'])
            L += ['', f'所有做法、所有次數都沒抓到的已知問題：{len(never)} 個（{"、".join(never)}）']
            summary[name]['never'] = never
        L.append('')
    # Sonnet 複驗
    if osn:
        res = analyse(docs, keys, osn, ['D', 'DM', 'FCG', 'QB', 'AL', 'AS'], [], {})
        summary['sonnet'] = {a: mean(v) for a, v in res['b1'].items()}
        L += ['## Sonnet 5.5 複驗（36 份，不先思考）', '', '| 做法 | 抓到率 | 誤報條數 | T1 | T2 | T3 |', '|---|---:|---:|---:|---:|---:|']
        for a in ['D', 'DM', 'FCG', 'QB', 'AL', 'AS']:
            if a in res['b1']:
                t = res['b1_type'][a]
                L.append(f"| {a} | {mean(res['b1'][a]):.1%} | {res['b1_false'][a]:.2f} | {t.get('T1', 0):.0%} | {t.get('T2', 0):.0%} | {t.get('T3', 0):.0%} |")
        rows = comp_rows(res, [(m, x, 'b1') for m in ['QB', 'AL', 'AS'] for x in ['D', 'FCG']] + [('D', 'DM', 'b1')], 'sonnet')
        L += ['', '| 比較 | 差距 | 95% 區間 | 判定 |', '|---|---:|---|---|']
        for _, a, b, pt, lo, hi, v in rows:
            L.append(f'| {a} 對 {b} | {pt * 100:+.1f} | {lo * 100:+.1f}～{hi * 100:+.1f} | {v} |')
        L.append('')
    # 關鍵詞判定檢查
    jd = os.path.join(EXP, 'judge_out')
    if os.path.isdir(jd):
        smp = {s['qid']: s for s in json.load(open(os.path.join(EXP, 'validation_sample.json'), encoding='utf-8'))['sample']}
        ans = {}
        for p in glob.glob(os.path.join(jd, '*.json')):
            o = json.load(open(p, encoding='utf-8'))
            m = re.search(r'\{.*\}', o['text'], re.S)
            try: ans.update(json.loads(m.group(0)))
            except Exception: pass
        both = [(smp[q]['kw'], v.strip().startswith('是')) for q, v in ans.items() if q in smp]
        if both:
            agree = sum(1 for k, j in both if k == j) / len(both)
            kwyes = [j for k, j in both if k]; kwno = [j for k, j in both if not k]
            meta = json.load(open(os.path.join(EXP, 'validation_sample.json'), encoding='utf-8'))
            P, N = meta['n_pos_total'], meta['n_neg_total']
            prec = sum(kwyes) / len(kwyes) if kwyes else float('nan'); missed = sum(kwno) / len(kwno) if kwno else float('nan')
            w_agree = (P * prec + N * (1 - missed)) / (P + N)
            summary['judge'] = {'n': len(both), 'agree_sample': agree, 'kw_yes_judge_yes': prec, 'kw_no_judge_yes': missed, 'weighted_agree': w_agree}
            L += ['## 關鍵詞判定的檢查（Sonnet 5.5 判，看不到做法）', '',
                  f'抽 {len(both)} 組。關鍵詞判「命中」的，判定者同意是同一個問題：{prec:.0%}；關鍵詞判「沒命中」的，判定者認為其實是同一個問題：{missed:.0%}。'
                  f'依母體比例（命中 {P}、沒命中 {N}）加權的一致率：{w_agree:.0%}。', '']
    open(os.path.join(EXP, 'results-round2.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    json.dump(summary, open(os.path.join(EXP, 'results-round2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n'.join(L))

if __name__ == '__main__':
    main()
