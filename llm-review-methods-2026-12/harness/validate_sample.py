"""抽樣檢查關鍵詞判定：只取「位置對上」的條目，關鍵詞判命中、判沒命中各抽 40 組，給獨立代理判斷說明是不是真的在講那個已知問題。"""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import load_set, load_outputs, kw_hit, EXP

def main(outdir, n_each=40, seed=11):
    docs, keys = load_set(); outs = load_outputs(outdir)
    pos, neg = [], []
    for (d, arm, r), v in sorted(outs.items()):
        for i, iss in enumerate((v['issues'] or [])[:8]):
            for p in keys[d]['problems']:
                if set(iss['sentences']) & set(p['anchors']):
                    rec = {'doc': d, 'arm': arm, 'run': r, 'i': i, 'pid': p['pid'], 'kw': kw_hit(iss['problem'], p['keywords']),
                           'known': p['what'] + '（' + p['why'] + '）', 'issue': iss['problem'], 'sentences': iss['sentences']}
                    (pos if rec['kw'] else neg).append(rec)
    rnd = random.Random(seed)
    smp = rnd.sample(pos, min(n_each, len(pos))) + rnd.sample(neg, min(n_each, len(neg)))
    rnd.shuffle(smp)
    for k, s in enumerate(smp):
        s['qid'] = f'V{k + 1:02d}'
    json.dump({'n_pos_total': len(pos), 'n_neg_total': len(neg), 'sample': smp},
              open(os.path.join(EXP, 'validation_sample.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    lines = ['# 判斷題（每題：一個已知問題、一條審查意見。判斷這條意見是不是在指出這個已知問題）', '',
             '規則：意見只要點出同一個問題的核心（同一個錯在哪裡），就算「是」，用字不必一樣；只是指到同一句但講別的事，算「否」。', '']
    for s in smp:
        lines += [f"## {s['qid']}", f"已知問題：{s['known']}", f"審查意見：{s['issue']}", '']
    open(os.path.join(EXP, 'validation_questions.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('pos', len(pos), 'neg', len(neg), 'sampled', len(smp))

if __name__ == '__main__':
    main(sys.argv[1])
