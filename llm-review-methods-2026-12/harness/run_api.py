"""用 Anthropic API 跑受測模型。金鑰從檔案讀（路徑給 --keyfile），不印出、不寫進任何輸出。
用法：python3 run_api.py --keyfile PATH --plan main [--model claude-haiku-5-5] [--workers 8] [--limit N]
"""
import argparse, json, os, sys, time, threading, random
import urllib.request, urllib.error, ssl
from concurrent.futures import ThreadPoolExecutor, as_completed

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(EXP, 'specs'))
import methods
sys.path.insert(0, os.path.join(EXP, 'harness'))

PLANS = {
    # 每份文件每個做法跑幾次（事前登記，見 PLAN.md）
    'main': {'D': 6, 'DM': 3, 'FCG': 3, 'FCD': 6, 'QB': 6, 'QB2': 3, 'QB3': 3, 'AL': 6, 'AS': 6},
    'pilot': {'D': 1, 'FCD': 1, 'QB': 1, 'AL': 1, 'AS': 1},
}

def ssl_ctx():
    ca = os.path.expanduser('~/.ccr/ca-bundle.crt')
    return ssl.create_default_context(cafile=ca) if os.path.exists(ca) else ssl.create_default_context()

def call(key, model, prompt, max_tokens, temperature, ctx):
    body = json.dumps({'model': model, 'max_tokens': max_tokens, 'temperature': temperature, 'thinking': {'type': 'disabled'},
                       'messages': [{'role': 'user', 'content': prompt}]}).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=body, method='POST', headers={
        'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    handlers = [urllib.request.HTTPSHandler(context=ctx)]
    if proxy:
        handlers.append(urllib.request.ProxyHandler({'https': proxy}))
    opener = urllib.request.build_opener(*handlers)
    with opener.open(req, timeout=180) as r:
        return json.loads(r.read())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keyfile', required=True)
    ap.add_argument('--plan', default='pilot')
    ap.add_argument('--model', default='claude-haiku-5-5')
    ap.add_argument('--max_tokens', type=int, default=1500)
    ap.add_argument('--temperature', type=float, default=1.0)
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--docs', default='')
    ap.add_argument('--outdir', default=os.path.join(EXP, 'out'))
    a = ap.parse_args()
    key = open(a.keyfile, encoding='utf-8').read().strip()
    bank, lib = methods.load_bank(), methods.load_library()
    docdir = os.path.join(EXP, 'testset', 'docs')
    docs = {f[:-5]: json.load(open(os.path.join(docdir, f), encoding='utf-8')) for f in sorted(os.listdir(docdir))}
    if a.docs:
        docs = {k: v for k, v in docs.items() if k in a.docs.split(',')}
    jobs = []
    for d, doc in docs.items():
        for arm, n in PLANS[a.plan].items():
            prompt, meta = methods.build_prompt(arm, doc, bank, lib)
            for r in range(1, n + 1):
                p = os.path.join(a.outdir, d, f'{arm}_{r}.json')
                if not os.path.exists(p):
                    jobs.append((d, arm, r, prompt, meta, p))
    random.Random(7).shuffle(jobs)
    if a.limit:
        jobs = jobs[:a.limit]
    os.makedirs(a.outdir, exist_ok=True)
    print(f'jobs {len(jobs)} model {a.model}', flush=True)
    ctx = ssl_ctx(); lock = threading.Lock(); stats = {'ok': 0, 'err': 0, 'in': 0, 'out': 0}

    def work(j):
        d, arm, r, prompt, meta, p = j
        for attempt in range(12):
            try:
                t0 = time.time()
                resp = call(key, a.model, prompt, a.max_tokens, a.temperature, ctx)
                text = ''.join(c.get('text', '') for c in resp.get('content', []) if c.get('type') == 'text')
                rec = {'doc': d, 'arm': arm, 'run': r, 'model': resp.get('model'), 'text': text,
                       'usage': resp.get('usage', {}), 'stop_reason': resp.get('stop_reason'),
                       'seconds': round(time.time() - t0, 2), 'meta': meta}
                os.makedirs(os.path.dirname(p), exist_ok=True)
                json.dump(rec, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
                with lock:
                    stats['ok'] += 1; stats['in'] += rec['usage'].get('input_tokens', 0); stats['out'] += rec['usage'].get('output_tokens', 0)
                return
            except urllib.error.HTTPError as e:
                code = e.code
                msg = e.read()[:300].decode('utf-8', 'replace')
                if code in (429, 500, 502, 503, 529):
                    ra = e.headers.get('retry-after') if e.headers else None
                    wait = float(ra) if ra and ra.replace('.', '', 1).isdigit() else min(60, 2 ** attempt + random.random() * 2)
                    time.sleep(min(90, wait + random.random())); continue
                with lock:
                    stats['err'] += 1
                print(f'HTTP {code} {d} {arm} {r}: {msg}', flush=True)
                return
            except Exception as e:
                time.sleep(min(30, 2 ** attempt)); last = repr(e)[:200]
        with lock:
            stats['err'] += 1
        print(f'FAILED {d} {arm} {r}', flush=True)

    # 先跑 4 題檢查：全部失敗或答案讀不出來就停，不浪費額度
    from score import parse_issues
    pre, jobs = jobs[:4], jobs[4:]
    for j in pre:
        work(j)
    okp = [j for j in pre if os.path.exists(j[5])]
    parsed = [parse_issues(json.load(open(j[5], encoding='utf-8'))['text']) for j in okp]
    if not okp or sum(1 for x in parsed if x) < len(pre) // 2:
        print('PREFLIGHT FAILED', stats, flush=True)
        json.dump({'status': 'preflight_failed', 'stats': stats}, open(os.path.join(a.outdir, '_summary.json'), 'w'))
        return
    print('preflight ok', stats, flush=True)
    with ThreadPoolExecutor(a.workers) as ex:
        for i, _ in enumerate(as_completed([ex.submit(work, j) for j in jobs])):
            if (i + 1) % 50 == 0:
                print(f'{i + 1}/{len(jobs)} {stats}', flush=True)
                json.dump({'status': 'running', 'done': i + 1, 'of': len(jobs), 'stats': stats}, open(os.path.join(a.outdir, '_summary.json'), 'w'))
    print('done', stats, flush=True)
    json.dump({'status': 'done', 'stats': stats, 'model': a.model}, open(os.path.join(a.outdir, '_summary.json'), 'w'))

if __name__ == '__main__':
    main()
