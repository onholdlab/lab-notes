"""方法規格（可執行）。每個方法＝一段固定的程式＋逐字固定的提示詞。
2026-12-20 定稿；定稿時主 session 沒看過測試題的內容。改這個檔就要重新登記（PLAN.md 的雜湊會不符）。
"""
import hashlib, json, os, re, random

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261220
M_QUESTIONS = 8        # 每次給的問題數（FCG、FCD、QB 都一樣）
MAX_ASSOC = 8          # 聯想庫每次最多給幾條聯想
MAX_ASSERT = 15        # 肯定句最多列幾句
MAX_ISSUES = 8         # 輸出最多幾條

# ---------- 載入 ----------
def load_bank():
    bank = []
    for line in open(os.path.join(HERE, 'bank.tsv'), encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        qid, trig, dom, q, kws = line.rstrip('\n').split('\t')
        bank.append({'id': qid, 'trig': trig, 'domain': dom, 'q': q,
                     'kw': [k.strip() for k in kws.split(',') if k.strip()]})
    return bank

def load_library():
    lib = []
    for line in open(os.path.join(HERE, 'library.tsv'), encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        term, aliases, defin, assoc = line.rstrip('\n').split('\t')
        lib.append({'term': term, 'aliases': [a.strip() for a in aliases.split(',') if a.strip()],
                    'def': defin, 'assoc': [a.strip() for a in assoc.split('｜') if a.strip()]})
    return lib

def doc_text(doc):
    return '\n'.join([doc.get('title', ''), doc.get('context', '')] + [s['text'] for s in doc['sentences']])

def _kw_in(kw, text):
    if kw.startswith('re:'):
        return re.search(kw[3:], text) is not None
    return kw.lower() in text.lower()

def _tiebreak(key):
    return hashlib.sha256(f'{SEED}:{key}'.encode()).hexdigest()

# ---------- 固定檢查表 ----------
# FCG：作者現行的通用框架題（交付流程第 5 步四題）＋常用追問最常見的四類
FCG_IDS = ['G25', 'G24', 'G26', 'G27', 'G01', 'G05', 'G09', 'G04']

def fcd_ids(domain, bank):
    """FCD：這一類文件的固定檢查表＝題庫裡該領域排在最前面的 6 題＋G01＋G03（不看文件內容）。"""
    dom = [q['id'] for q in bank if q['domain'] == domain][:6]
    return dom + ['G01', 'G03']

# ---------- 千萬題庫法：依文件挑互補的題 ----------
def select_qb(doc, bank, rank=1):
    """rank=1 取第一組 8 題；rank=2、3 依序取下一組（不重複），供三次呼叫互補用。"""
    text = doc_text(doc)
    pool = [q for q in bank if q['domain'] in (doc['domain'], 'gen')]
    def score(q):
        rel = sum(1 for k in q['kw'] if _kw_in(k, text))
        return rel + (0.5 if q['domain'] == doc['domain'] else 0.0)
    order = sorted(pool, key=lambda q: (-score(q), _tiebreak(doc['doc_id'] + q['id'])))
    taken = set()
    for r in range(1, rank + 1):
        cnt, pick = {}, []
        for q in order:
            if q['id'] in taken or len(pick) >= M_QUESTIONS:
                continue
            if cnt.get(q['trig'], 0) >= 2:
                continue
            pick.append(q['id']); cnt[q['trig']] = cnt.get(q['trig'], 0) + 1
        taken.update(pick)
    return pick

# ---------- 聯想庫：文件裡出現的詞觸發聯想 ----------
def select_al(doc, lib):
    text = doc_text(doc)
    hits = []
    for e in lib:
        n = sum(text.lower().count(a.lower()) for a in e['aliases'])
        if n > 0:
            longest = max(len(a) for a in e['aliases'] if a.lower() in text.lower())
            hits.append((n, longest, e))
    hits.sort(key=lambda h: (-h[0], -h[1], h[2]['term']))
    lines = []
    for _, _, e in hits:
        for a in e['assoc']:
            if len(lines) >= MAX_ASSOC:
                break
            lines.append((e['term'], e['def'], a))
        if len(lines) >= MAX_ASSOC:
            break
    return lines

# ---------- 少用肯定句：程式找出斷言句 ----------
ASSERT_PATTERNS = [
    r'一定', r'必定', r'必然', r'絕對', r'肯定', r'(?<!不)確定', r'確保', r'保證', r'必須', r'務必', r'一律',
    r'就是', r'就能', r'就會', r'即可', r'只要', r'只有', r'唯一', r'(?<!首)都', r'全部', r'所有', r'每個',
    r'每一', r'每次', r'總是', r'永遠', r'從不', r'從來', r'不可能', r'不會', r'無法', r'完全', r'顯然',
    r'明顯', r'無疑', r'證明', r'證實', r'根本', r'首創', r'第一個', r'最(?![後近初終])', r'大幅', r'遠超',
    r'100%', r'零(?![件售星])', r'毫無', r'勢必', r'注定', r'確實', r'沒有任何', r'任何',
]
ASSERT_RE = [re.compile(p) for p in ASSERT_PATTERNS]

def assert_count(text):
    return sum(len(r.findall(text)) for r in ASSERT_RE)

def select_as(doc):
    scored = [(assert_count(s['text']), i, s['id']) for i, s in enumerate(doc['sentences'])
              if not s['text'].lstrip().startswith('#')]
    flagged = [x for x in scored if x[0] > 0]
    if len(flagged) > MAX_ASSERT:
        flagged = sorted(flagged, key=lambda x: (-x[0], x[1]))[:MAX_ASSERT]
    flagged.sort(key=lambda x: x[1])
    return [x[2] for x in flagged]

# ---------- 提示詞（逐字固定） ----------
HEAD = '下面是一份文件，每句前面有編號。\n\n情境：{context}\n\n標題：{title}\n\n{numbered}\n\n'
TASK_OPEN = ('請找出這份文件的問題：會讓結論錯、讓讀者做錯決定、或違反文件自己目的的地方。不挑風格與用字。\n'
             '最多列 8 條，最嚴重的放前面。每條標 1～2 個句子編號，用一句話寫出問題。\n\n')
TASK_MUST = ('你必須找出這份文件的問題：會讓結論錯、讓讀者做錯決定、或違反文件自己目的的地方。絕對不要挑風格與用字。\n'
             '最多只能列 8 條，最嚴重的一定要放最前面。每條都必須標 1～2 個句子編號，而且必須用一句話寫出問題。\n\n')
OUT_OPEN = '只輸出一個 JSON 物件，不要有其他文字，格式：\n{"issues": [{"sentences": ["S03"], "problem": "……"}]}'
OUT_MUST = '一定只能輸出一個 JSON 物件，絕對不能有其他文字，格式必須是：\n{"issues": [{"sentences": ["S03"], "problem": "……"}]}'
Q_BLOCK = '審的時候，逐一用下面這些問題檢查這份文件（不一定每題都適用，不適用的就跳過）：\n{lines}\n\n'
A_BLOCK = '這份文件提到的一些詞，常需要連帶想到下面這些事（不一定適用，不適用的就跳過）：\n{lines}\n\n'
S_BLOCK = '下面這些句子用了肯定的說法（斷言）。逐句想：這句真的能這麼肯定嗎？根據是什麼？有沒有反例或例外？\n{ids}\n\n'

def numbered(doc):
    return '\n'.join(f"[{s['id']}] {s['text']}" for s in doc['sentences'])

def build_prompt(arm, doc, bank, lib):
    """arm：D、DM、FCG、FCD、QB、QB2、QB3、AL、AS。回傳 (提示詞, meta)。"""
    head = HEAD.format(context=doc.get('context', ''), title=doc.get('title', ''), numbered=numbered(doc))
    byid = {q['id']: q for q in bank}
    meta = {'arm': arm}
    if arm == 'D':
        return head + TASK_OPEN + OUT_OPEN, meta
    if arm == 'DM':
        return head + TASK_MUST + OUT_MUST, meta
    if arm in ('FCG', 'FCD', 'QB', 'QB2', 'QB3'):
        if arm == 'FCG':
            ids = FCG_IDS
        elif arm == 'FCD':
            ids = fcd_ids(doc['domain'], bank)
        else:
            ids = select_qb(doc, bank, rank={'QB': 1, 'QB2': 2, 'QB3': 3}[arm])
        meta['questions'] = ids
        lines = '\n'.join(f'{i + 1}. {byid[q]["q"]}' for i, q in enumerate(ids))
        return head + TASK_OPEN + Q_BLOCK.format(lines=lines) + OUT_OPEN, meta
    if arm == 'AL':
        sel = select_al(doc, lib)
        meta['assoc'] = [t for t, _, _ in sel]
        if not sel:
            return head + TASK_OPEN + OUT_OPEN, meta
        lines = '\n'.join(f'- 「{t}」（{d}）：{a}' for t, d, a in sel)
        return head + TASK_OPEN + A_BLOCK.format(lines=lines) + OUT_OPEN, meta
    if arm == 'AS':
        ids = select_as(doc)
        meta['assertive'] = ids
        if not ids:
            return head + TASK_OPEN + OUT_OPEN, meta
        return head + TASK_OPEN + S_BLOCK.format(ids='、'.join(ids)) + OUT_OPEN, meta
    raise ValueError(arm)

ARMS = ['D', 'DM', 'FCG', 'FCD', 'QB', 'QB2', 'QB3', 'AL', 'AS']
