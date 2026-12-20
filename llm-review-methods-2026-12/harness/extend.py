"""第二輪：加題、Sonnet 複驗、算分檢查。在作者的 Windows 上跑，金鑰從檔案讀，不印出。
步驟（可重跑；已完成的跳過）：
  build  用 Opus 5.5 出 C01～C12、Sonnet 5.5 出 D01～D12（出題規則同第一輪，見 testset/BRIEF_API.md）
  haiku  在新題上跑第一輪同一套（Haiku 5.5，不開思考，plan main）
  judge  用 Sonnet 5.5 判 80 組「位置對上」的條目，檢查關鍵詞判定
  sonnet 在全部題上跑 Sonnet 5.5（不先思考）：D3、DM2、FCG2、QB3、AL3、AS3
用法：python extend.py --keyfile PATH [--steps build,haiku,judge,sonnet] [--workers 6]
"""
import argparse, json, os, sys, time, random, threading, re, ssl, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(EXP, 'specs')); sys.path.insert(0, os.path.join(EXP, 'harness'))
import methods
from score import parse_issues

M = {'haiku': 'claude-haiku-5-5', 'sonnet': 'claude-sonnet-5-5', 'opus': 'claude-opus-5-5'}
PLAN_MAIN = {'D': 6, 'DM': 3, 'FCG': 3, 'FCD': 6, 'QB': 6, 'QB2': 3, 'QB3': 3, 'AL': 6, 'AS': 6}
PLAN_SONNET = {'D': 3, 'DM': 2, 'FCG': 2, 'QB': 3, 'AL': 3, 'AS': 3}
NEW_DOCS = [  # (doc_id, domain, 題材, 出題模型)
    ('C01', 'game', '卡牌對戰或塔防遊戲的關卡與數值設計文件，寫給自己和協作的 AI，用來決定下一版改哪些數值', 'opus'),
    ('C02', 'sensor', 'STM32F103 加土壤濕度或水位感測器的自動澆水專題企劃，寫給指導老師決定要不要做、買哪些零件', 'opus'),
    ('C03', 'report', '學校作業：評論一個學生做的 App 或網站設計專題，寫給授課老師打分', 'opus'),
    ('C04', 'agent_rules', '多個 AI 代理排程、交接與共用信箱的規則檔，寫給之後每個 AI session 照著做', 'opus'),
    ('C05', 'proposal', '校內創新創業競賽的軟硬整合企劃書，寫給評審爭取決賽', 'opus'),
    ('C06', 'experiment', '比較兩種遊戲 UI 版面對新手上手速度的實驗計畫，寫給合作的同學決定實驗怎麼跑', 'opus'),
    ('C07', 'tutorial', 'STM32 UART 序列通訊（CubeMX＋Keil）的操作流程書，寫給要照著操作的學生', 'opus'),
    ('C08', 'weekly', 'AI 工具與模型的產業週報（新聞可虛構，但不能違反穩定的常識），寫給要決定下週做什麼的自己', 'opus'),
    ('C09', 'startup', '一人經營的桌遊周邊或手作電商企劃，寫給自己決定要不要投入三個月', 'opus'),
    ('C10', 'tech_design', '即時多人網頁遊戲的房間與配對伺服器設計文件，寫給接手實作的 AI 代理', 'opus'),
    ('C11', 'learning', '用示波器量 PWM 與 RC 濾波的學習報告，寫給指導老師看學到什麼、下一步做什麼', 'opus'),
    ('C12', 'game', '放置類或經營遊戲的離線收益與付費設計文件，寫給自己和協作的 AI 決定上線前要改什麼', 'opus'),
    ('D01', 'game', '節奏或音樂遊戲的判定與計分系統設計文件，寫給自己和協作的 AI 決定下一版要做哪些系統', 'sonnet'),
    ('D02', 'sensor', 'STM32F103 加加速度計的跌倒偵測或計步專題企劃，寫給指導老師決定要不要做、買哪些零件', 'sonnet'),
    ('D03', 'report', '學校作業：評論一篇關於 AI 輔助學習成效的學生研究，寫給授課老師打分', 'sonnet'),
    ('D04', 'agent_rules', '程式碼審查與合併代理的規則檔，寫給之後每個 AI session 照著做', 'sonnet'),
    ('D05', 'proposal', '智慧停車或智慧路燈的感測器應用競賽企劃書，寫給評審爭取決賽', 'sonnet'),
    ('D06', 'experiment', '比較兩種提示詞寫法對 AI 摘要品質的實驗計畫，寫給合作的同學決定實驗怎麼跑', 'sonnet'),
    ('D07', 'tutorial', 'STM32 上用 FreeRTOS 建立兩個任務控制 LED 與按鍵的操作流程書，寫給要照著操作的學生', 'sonnet'),
    ('D08', 'weekly', '獨立遊戲上架與行銷的週報（新聞可虛構，但不能違反穩定的常識），寫給要決定下週做什麼的自己', 'sonnet'),
    ('D09', 'startup', '一人經營的線上課程或教學訂閱企劃，寫給自己決定要不要投入三個月', 'sonnet'),
    ('D10', 'tech_design', '玩家上傳圖片與縮圖服務的後端設計文件，寫給接手實作的 AI 代理', 'sonnet'),
    ('D11', 'learning', '用邏輯分析儀抓 I2C 波形的學習與量測報告，寫給指導老師看學到什麼、下一步做什麼', 'sonnet'),
    ('D12', 'game', '多人派對遊戲的配對、房間與獎勵規則設計文件，寫給自己和協作的 AI 決定上線前要改什麼', 'sonnet'),
]

def _ctx():
    ca = os.path.expanduser('~/.ccr/ca-bundle.crt')
    return ssl.create_default_context(cafile=ca) if os.path.exists(ca) else ssl.create_default_context()
CTX = _ctx()

def api(key, model, prompt, max_tokens, mode):
    body = {'model': model, 'max_tokens': max_tokens, 'messages': [{'role': 'user', 'content': prompt}]}
    if mode == 'haiku_nothink':
        body['temperature'] = 1.0; body['thinking'] = {'type': 'disabled'}
    elif mode == 'sonnet_nothink':
        body['thinking'] = {'type': 'between_tools'}
    data = json.dumps(body).encode()
    proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    handlers = [urllib.request.HTTPSHandler(context=CTX)] + ([urllib.request.ProxyHandler({'https': proxy})] if proxy else [])
    opener = urllib.request.build_opener(*handlers)
    last = ''
    for attempt in range(12):
        req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=data, method='POST', headers={
            'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
        try:
            t0 = time.time()
            with opener.open(req, timeout=300) as r:
                resp = json.loads(r.read()); resp['_seconds'] = round(time.time() - t0, 2); return resp
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode('utf-8', 'replace'); last = f'HTTP {e.code} {msg}'
            if e.code in (429, 500, 502, 503, 529):
                ra = e.headers.get('retry-after') if e.headers else None
                wait = float(ra) if ra and ra.replace('.', '', 1).isdigit() else min(60, 2 ** attempt)
                time.sleep(min(90, wait + random.random())); continue
            raise RuntimeError(last)
        except Exception as e:
            last = repr(e)[:200]; time.sleep(min(30, 2 ** attempt))
    raise RuntimeError('gave up: ' + last)

def text_of(resp):
    return ''.join(c.get('text', '') for c in resp.get('content', []) if c.get('type') == 'text')

def status(step, **kw):
    p = os.path.join(EXP, '_extend_summary.json')
    s = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    s[step] = kw; s['_updated'] = time.strftime('%Y-%m-%d %H:%M:%S')
    json.dump(s, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- build ----------
def valid_doc(doc, key):
    ids = [s.get('id') for s in doc.get('sentences', [])]
    if not (25 <= len(ids) <= 42) or ids != ['S%02d' % i for i in range(1, len(ids) + 1)]:
        return 'sentence ids'
    ps = key.get('problems', [])
    if len(ps) != 6 or sorted(p.get('type') for p in ps) != ['T1', 'T1', 'T2', 'T2', 'T3', 'T3']:
        return 'problem types'
    anchors = [a for p in ps for a in p.get('anchors', [])]
    if any(a not in ids for a in anchors) or len(anchors) != len(set(anchors)) or any(not (1 <= len(p.get('anchors', [])) <= 2) for p in ps):
        return 'anchors'
    if any(not (3 <= len(p.get('keywords', [])) <= 8) for p in ps):
        return 'keywords'
    return ''

def build(key, workers):
    brief = open(os.path.join(EXP, 'testset', 'BRIEF_API.md'), encoding='utf-8').read()
    dd, kd = os.path.join(EXP, 'testset2', 'docs'), os.path.join(EXP, 'testset2', 'keys')
    os.makedirs(dd, exist_ok=True); os.makedirs(kd, exist_ok=True)
    todo = [x for x in NEW_DOCS if not os.path.exists(os.path.join(kd, x[0] + '.json'))]
    res = {'ok': 0, 'bad': [], 'tokens_in': 0, 'tokens_out': 0}; lock = threading.Lock()
    def one(x):
        did, dom, topic, who = x
        prompt = brief + f'\n\n## 這次要寫的那一份\ndoc_id：{did}\ndomain：{dom}\n題材：{topic}\n'
        for attempt in range(3):
            try:
                resp = api(key, M[who], prompt, 20000, 'think')
                u = resp.get('usage', {})
                with lock:
                    res['tokens_in'] += u.get('input_tokens', 0); res['tokens_out'] += u.get('output_tokens', 0)
                t = text_of(resp); m = re.search(r'\{.*\}', t, re.S)
                obj = json.loads(m.group(0))
                doc, k = obj['doc'], obj['key']; doc['doc_id'] = did; doc['domain'] = dom; k['doc_id'] = did
                why = valid_doc(doc, k)
                if why:
                    continue
                doc['builder'] = M[who]
                json.dump(doc, open(os.path.join(dd, did + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                json.dump(k, open(os.path.join(kd, did + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                with lock:
                    res['ok'] += 1
                return
            except Exception as e:
                time.sleep(3)
        with lock:
            res['bad'].append(did)
    with ThreadPoolExecutor(min(workers, 6)) as ex:
        list(ex.map(one, todo))
    print('build', res, flush=True); status('build', **res)

# ---------- run a plan ----------
def run_plan(key, model_key, mode, plan, docdirs, outdir, workers, max_tokens):
    bank, lib = methods.load_bank(), methods.load_library()
    jobs = []
    for dd in docdirs:
        for f in sorted(os.listdir(dd)):
            doc = json.load(open(os.path.join(dd, f), encoding='utf-8')); d = f[:-5]
            for arm, n in plan.items():
                prompt, meta = methods.build_prompt(arm, doc, bank, lib)
                for r in range(1, n + 1):
                    p = os.path.join(outdir, d, f'{arm}_{r}.json')
                    if not os.path.exists(p):
                        jobs.append((d, arm, r, prompt, meta, p))
    random.Random(7).shuffle(jobs)
    st = {'ok': 0, 'err': 0, 'in': 0, 'out': 0, 'of': len(jobs)}; lock = threading.Lock()
    def work(j):
        d, arm, r, prompt, meta, p = j
        try:
            resp = api(key, M[model_key], prompt, max_tokens, mode)
        except Exception as e:
            with lock:
                st['err'] += 1
            print('ERR', d, arm, r, str(e)[:200], flush=True); return
        rec = {'doc': d, 'arm': arm, 'run': r, 'model': resp.get('model'), 'text': text_of(resp), 'usage': resp.get('usage', {}),
               'stop_reason': resp.get('stop_reason'), 'seconds': resp.get('_seconds'), 'meta': meta}
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(rec, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
        with lock:
            st['ok'] += 1; st['in'] += rec['usage'].get('input_tokens', 0); st['out'] += rec['usage'].get('output_tokens', 0)
    tag = os.path.basename(outdir)
    pre, rest = jobs[:4], jobs[4:]
    for j in pre:
        work(j)
    good = [j for j in pre if os.path.exists(j[5]) and parse_issues(json.load(open(j[5], encoding='utf-8'))['text'])]
    if pre and len(good) < 2:
        print('PREFLIGHT FAILED', tag, st, flush=True); status(tag, status='preflight_failed', **st); return False
    print('preflight ok', tag, flush=True)
    with ThreadPoolExecutor(workers) as ex:
        for i, _ in enumerate(as_completed([ex.submit(work, j) for j in rest])):
            if (i + 1) % 50 == 0:
                print(tag, i + 1, '/', len(rest), st, flush=True); status(tag, status='running', done=i + 1, **st)
    status(tag, status='done', **st); print('done', tag, st, flush=True)
    return True

# ---------- judge ----------
def judge(key):
    smp = json.load(open(os.path.join(EXP, 'validation_sample.json'), encoding='utf-8'))['sample']
    od = os.path.join(EXP, 'judge_out'); os.makedirs(od, exist_ok=True)
    head = ('下面每一題有一個「已知問題」和一條「審查意見」。判斷這條意見是不是在指出這個已知問題：'
            '只要點出同一個錯在哪裡就算「是」，用字不必一樣；只是講到同一句但說的是別的事，算「否」。\n'
            '只輸出一個 JSON 物件，鍵是題號、值是「是」或「否」，例如 {"V01": "是", "V02": "否"}。\n\n')
    for b in range(0, len(smp), 10):
        p = os.path.join(od, f'batch_{b // 10 + 1}.json')
        if os.path.exists(p):
            continue
        part = smp[b:b + 10]
        body = head + '\n'.join(f"## {s['qid']}\n已知問題：{s['known']}\n審查意見：{s['issue']}\n" for s in part)
        resp = api(key, M['sonnet'], body, 8000, 'think')
        json.dump({'text': text_of(resp), 'usage': resp.get('usage', {}), 'qids': [s['qid'] for s in part]},
                  open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    status('judge', status='done'); print('judge done', flush=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keyfile', required=True)
    ap.add_argument('--steps', default='build,haiku,judge,sonnet')
    ap.add_argument('--workers', type=int, default=6)
    a = ap.parse_args()
    key = open(a.keyfile, encoding='utf-8').read().strip()
    steps = a.steps.split(',')
    if 'build' in steps:
        build(key, a.workers)
    if 'haiku' in steps:
        run_plan(key, 'haiku', 'haiku_nothink', PLAN_MAIN, [os.path.join(EXP, 'testset2', 'docs')], os.path.join(EXP, 'out2'), a.workers, 1500)
    if 'judge' in steps:
        judge(key)
    if 'sonnet' in steps:
        run_plan(key, 'sonnet', 'sonnet_nothink', PLAN_SONNET, [os.path.join(EXP, 'testset', 'docs'), os.path.join(EXP, 'testset2', 'docs')],
                 os.path.join(EXP, 'out_sonnet'), a.workers, 2000)
    print('ALL DONE', flush=True); status('all', status='done')

if __name__ == '__main__':
    main()
