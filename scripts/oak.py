"""Oak UX Review — local evidence ledger and report CLI, Python 3.9+."""
import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path
from collections import Counter

RUBRIC = {
    '视觉': ['文字与背景辨识', '版式与对齐', '阅读空间', '主次层级', '品牌与组件一致性'],
    '交互': ['核心操作可达', '提交与反馈', '防错与撤回', '键盘与触控', '加载与异常恢复'],
    '认知': ['首屏信息量', 'UX 文案与内容设计', '业务概念匹配', '上下文连续性', '位置与导航'],
    '情感': ['操作确定感', '空态引导', '偏好与进度保留', '后果透明与信任']}
WEIGHTS = dict(zip(RUBRIC, [30,25,30,15]))
FIELDS = 'title problem why fix accept benefit metric'.split()
COPY_FIELDS = 'term current decision'.split()
COPY_ITEM_FIELDS = 'where before risk after accept'.split()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def text(value, msg):
    require(isinstance(value,str) and value.strip(), msg)


def number(n, low, high):
    require(type(n) in (int,float) and low <= n <= high, f'{n} 超出范围 {low}–{high}')
    return Fraction(str(n))


def fmt(value):
    # Only round for display. Comparisons use the original rational number.
    return f'{float(value):.6f}'.rstrip('0').rstrip('.')


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


def init(root, target):
    root.mkdir(parents=True,exist_ok=True)
    require(not (root/'review.json').exists(), '已有评审，请选新目录')
    number(target,0.01,100)
    turn=dict(change='初评',checks='',verified=False,scores={k:[[None,''] for _ in names] for k,names in RUBRIC.items()})
    issue=dict(id='Q1',priority='P1',state='open',result='待实施',**dict.fromkeys(FIELDS,''))
    pair=dict(title='',context='',before='before/01.png',after='after/01.png',marks=[dict(id='Q1',before=None,after=None)])
    copy=dict(standard='',glossary=[dict(term='',current='',decision='',note='')],pages=[dict(name='',items=[dict(where='',before='',risk='',after='',accept='',issue='')])],keep=[''])
    write_json(root/'review.json',dict(title='',task='',scope='',rationale='',limits='',target=target,weights=WEIGHTS,rubric=RUBRIC,rounds=[turn],issues=[issue],pairs=[pair],copy=copy))
    for folder in ('before','after'):
        (root/folder).mkdir(exist_ok=True)


def evaluate(d):
    for k in ['title','task','scope','rationale']:
        text(d[k],f'请填写 {k}')
    target=number(d['target'],0.01,100)
    require(d['rubric']==RUBRIC and set(d['weights'])==set(RUBRIC),'请使用完整的 Oak 指标表')
    weights={k:number(d['weights'][k],0.01,100) for k in RUBRIC}
    require(sum(weights.values())==100,'权重之和须为 100')
    require(isinstance(d['rounds'],list) and d['rounds'],'缺少初评')
    rows=[]
    for i,r in enumerate(d['rounds']):
        text(r['checks'],'须记录复测条件与结果'); text(r['change'],'须记录本轮改动')
        require(type(r['verified']) is bool and set(r['scores'])==set(RUBRIC),'缺少验证状态或评分维度')
        means={}
        for k,names in RUBRIC.items():
            items=r['scores'][k]
            require(len(items)==len(names),f'{k} 的子项数量不对')
            for name,(v,evidence) in zip(names,items):
                text(evidence,f'第 {i} 轮缺少 {name} 的证据或扣分理由')
            means[k]=sum(number(v,1,10) for v,_ in items)/len(items)
        rows.append((means,sum(means[k]*w/10 for k,w in weights.items())))
    ids=set(); reasons=[]
    for q in d['issues']:
        for k in ['id','result']+FIELDS:
            text(q[k],f'处方缺少 {k}')
        require(q['id'] not in ids,'重复处方编号'); ids.add(q['id'])
        require(q['priority'] in ('P0','P1','P2','P3') and q['state'] in ('open','pending','fixed','excluded'),'处方分级或状态不合法')
        if q['state'] in ('pending','open') and (q['priority']=='P0' or q['state']=='pending'):
            reasons.append(q['id']+' 仍阻断或待验证')
    validate_copy(d.get('copy'), ids)
    if len(rows)<2: reasons.append('尚未复审')
    if not d['rounds'][-1]['verified']: reasons.append('关键路径未通过验证')
    require(type(d.get('strict',False)) is bool,'strict 必须为布尔值')
    if rows[-1][1]<target or (d.get('strict') and rows[-1][1]==target): reasons.append('未达到目标分')
    return rows,reasons


def validate_copy(copy, issue_ids):
    require(isinstance(copy,dict),'缺少 copy（文案与术语审查）')
    text(copy.get('standard'),'请填写 copy.standard（文案判断标准）')
    glossary=copy.get('glossary')
    require(isinstance(glossary,list) and glossary,'copy.glossary 至少一条术语')
    for i,item in enumerate(glossary):
        require(isinstance(item,dict),f'copy.glossary[{i}] 必须是对象')
        for k in COPY_FIELDS:
            text(item.get(k),f'copy.glossary[{i}] 缺少 {k}')
        if item.get('note'):
            text(item['note'],f'copy.glossary[{i}].note 必须是非空文本')
    pages=copy.get('pages')
    require(isinstance(pages,list) and pages,'copy.pages 至少一页')
    for i,page in enumerate(pages):
        require(isinstance(page,dict),f'copy.pages[{i}] 必须是对象')
        text(page.get('name'),f'copy.pages[{i}] 缺少 name')
        items=page.get('items')
        require(isinstance(items,list) and items,f'copy.pages[{i}].items 至少一条文案')
        for j,item in enumerate(items):
            require(isinstance(item,dict),f'copy.pages[{i}].items[{j}] 必须是对象')
            for k in COPY_ITEM_FIELDS:
                text(item.get(k),f'copy.pages[{i}].items[{j}] 缺少 {k}')
            if item.get('issue'):
                require(isinstance(item['issue'],str) and item['issue'] in issue_ids,
                        f'copy.pages[{i}].items[{j}].issue 引用了不存在的处方 {item.get("issue")}')
    keep=copy.get('keep')
    require(isinstance(keep,list) and keep,'copy.keep 至少一项保留词（没有可写“无”）')
    for i,item in enumerate(keep):
        text(item,f'copy.keep[{i}] 必须是非空文本')


def copy_markdown(d):
    copy=d['copy']
    def cell(value):
        return str(value).replace('|','\\|').replace('\n',' ')
    lines=['## 文案与术语审查',copy['standard'],'### 术语决定',
           '| 术语 / 对象 | 当前叫法 | 决定 | 说明 |','|---|---|---|---|']
    for g in copy['glossary']:
        lines.append('| '+' | '.join(cell(x) for x in (g['term'],g['current'],g['decision'],g.get('note','')))+' |')
    lines.append('### 逐页改写清单')
    for p in copy['pages']:
        lines.append('#### '+p['name'])
        lines.append('| 位置 | 原词 | 可能怎么理解 | 改成什么 | 验收 |')
        lines.append('|---|---|---|---|---|')
        for item in p['items']:
            where=item['where']+(f"（{item['issue']}）" if item.get('issue') else '')
            lines.append('| '+' | '.join(cell(x) for x in (where,item['before'],item['risk'],item['after'],item['accept']))+' |')
    lines.append('### 保留不改的领域词')
    lines.append('、'.join(copy['keep']))
    return lines


def diagnosis(root,d,rows):
    means,total=rows[0]
    sign='>' if d.get('strict') else '≥'
    lines=['# 产品体验诊断 · '+d['title'],d['scope'],d['task'],f'初评 **{fmt(total)} / 100**　目标 {sign} {d["target"]}',d['rationale'], '维度均分 × 权重百分数 ÷ 10，各维贡献相加。']
    for k,names in RUBRIC.items():
        w=d['weights'][k]
        lines.append(f'## {k}　{fmt(means[k])}/10　权重 {w}%　贡献 {fmt(means[k]*Fraction(str(w))/10)}')
        lines.extend(f'- {name} · {v}　{why}' for name,(v,why) in zip(names,d['rounds'][0]['scores'][k]))
    lines.extend(copy_markdown(d))
    lines.append('## 分级处方')
    for q in sorted(d['issues'],key=lambda x:x['priority']):
        lines.append('### {priority} · {id}　{title}\n\n{problem} {why}\n\n建议　{fix}\n\n验收　{accept}\n\n预计　{benefit}\n\n观察指标　{metric}'.format(**q))
    lines.extend([d['rounds'][0]['checks'],d['limits']])
    (root/'diagnosis.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')


def picture(root,name):
    from PIL import Image
    path=(root/name).resolve()
    require(root in path.parents and path.suffix.lower()=='.png' and path.is_file(),f'需要评审目录内的 PNG 文件 {name}')
    require(path.relative_to(root).parts[0]!='annotated','不可用标注输出作原图')
    with Image.open(path) as im:
        require(im.format=='PNG','只接受 PNG'); im.load()
    return path


def issue_plan(issues):
    keys=('id','priority','title','problem','why','accept')
    return [{k:q[k] for k in keys} for q in issues]


def baseline(root,d):
    plan={k:d[k] for k in ('title','scope','task','target','rubric','weights','rationale')}
    plan['initial']=d['rounds'][0]
    plan['strict']=d.get('strict',False)
    plan['issues']=issue_plan(d['issues'])
    require(d['pairs'],'至少需要一组对照')
    plan['images']=[]
    for p in d['pairs']:
        text(p['context'],'请注明同一场景的环境与数据'); text(p['title'],'请填写截图名称')
        path=picture(root,p['before'])
        plan['images'].append([p['title'],p['context'],p['before'],hashlib.sha256(path.read_bytes()).hexdigest()])
    return plan


def run(root,action):
    d=read_json(root/'review.json'); rows,reasons=evaluate(d)
    lock=root/'baseline.json'; log=root/'reviews.json'
    print(' → '.join(fmt(t) for _,t in rows), '/ 100　目标',d['target'])
    if action in ('score','seal'):
        require(len(rows)==1 and not lock.exists(),'初评已锁定或轮次不符')
        if action=='score':
            diagnosis(root,d,rows); write_json(root/'initial.json',d); return 0
        require(read_json(root/'initial.json')==d,'诊断已变更，修改前请重新 score')
        write_json(lock,baseline(root,d)); print('已固定初评与原图'); return 0
    original=read_json(lock); current_plan=baseline(root,d)
    current_plan['issues']=current_plan['issues'][:len(original['issues'])]
    require(original==current_plan,'评分口径、初评、处方或修复前截图已变更')
    records=read_json(log) if log.exists() else []
    if records:
        prev=issue_plan(records[-1]['issues'])
        require(issue_plan(d['issues'])[:len(prev)]==prev,'新增问题须保留，请追加记录')
    require(len(rows)>=2,'请追加复审轮次')
    require(len(records)<=len(rows)-1 and all(r['round']==d['rounds'][i+1] for i,r in enumerate(records)),'历史复审不可覆盖，请追加新轮')
    current=dict(round=d['rounds'][-1],issues=d['issues'],reasons=reasons)
    if action=='review' and len(records)==len(rows)-2:
        records.append(current); write_json(log,records)
    require(len(records)==len(rows)-1 and records[-1]==current,'请按顺序逐轮 review，处方结果变更需追加复审')
    if action=='report':
        from render import deliver
        deliver(root,d,rows,reasons,records)
    print('继续修改或验证 · '+'、'.join(reasons) if reasons else '达到复审标准')
    return 2 if reasons else 0


def _cell(value):
    return str(value).replace('|','\\|').replace('\n','<br>')


def summary_markdown(d, rows):
    """可粘贴的最终回复表格：分数、优先问题、术语决定、逐页文案改动、保留词。只读输出。"""
    first_means,total0=rows[0]; means,total=rows[-1]
    out=[]
    out.append('## 分数（评审自评）')
    out.append('')
    out.append('目标 ≥ {}；{}。'.format(d['target'], f'初评 {fmt(total0)}' if len(rows)==1 else f'初评 {fmt(total0)} → 末轮 {fmt(total)}'))
    out.append('')
    out.append('| 维度 | 均分 | 权重 | 贡献 |')
    out.append('|---|---:|---:|---:|')
    for k in RUBRIC:
        out.append(f'| {k} | {fmt(means[k])} | {d["weights"][k]}% | {fmt(means[k]*Fraction(str(d["weights"][k]))/10)} |')
    out.append(f'| **合计** | | 100% | **{fmt(total)}** |')
    counts=Counter(q['priority'] for q in d['issues'])
    out.append('')
    out.append('## 优先问题')
    out.append('')
    out.append('处方 {} 条：{}。'.format(len(d['issues']), ' / '.join(f'{k} {counts.get(k,0)}' for k in ('P0','P1','P2','P3'))))
    out.append('')
    focus=[q for q in d['issues'] if q['priority'] in ('P0','P1')]
    if not focus:
        focus=[q for q in d['issues'] if q['state'] not in ('fixed','excluded')][:5]
    out.append('| 编号 · 级别 | 页面 / 位置 | 问题与证据 | 建议 | 验收 |')
    out.append('|---|---|---|---|---|')
    for q in sorted(focus,key=lambda x:(x['priority'], int(x['id'][1:]) if x['id'][1:].isdigit() else 0)):
        where=q['title']
        if '：' in where:
            page,name=where.split('：',1)
        else:
            page,name='全站',where
        out.append('| {} · {} | {} | {} | {} | {} |'.format(_cell(q['id']),q['priority'],_cell(page),_cell(name+'：'+q['problem']),_cell(q['fix']),_cell(q['accept'])))
    copy=d['copy']
    out.append('')
    out.append('## 术语决定')
    out.append('')
    out.append('| 术语 / 对象 | 当前叫法 | 决定 | 说明 |')
    out.append('|---|---|---|---|')
    for g in copy['glossary']:
        out.append('| '+' | '.join(_cell(g.get(k,'')) for k in ('term','current','decision','note'))+' |')
    out.append('')
    out.append('## 逐页文案改动')
    out.append('')
    out.append('| 页面 | 位置 | 原词 | 改成什么 | 验收 |')
    out.append('|---|---|---|---|---|')
    for page in copy['pages']:
        for item in page['items']:
            where=item['where']+(f"（{item['issue']}）" if item.get('issue') else '')
            out.append('| '+' | '.join(_cell(v) for v in (page['name'],where,item['before'],item['after'],item['accept']))+' |')
    out.append('')
    out.append('**保留不改的领域词：**'+'、'.join(copy['keep']))
    out.append('')
    out.append('**未测 / 边界：**'+d['limits'])
    return '\n'.join(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['init','score','seal','review','report','summary'])
    parser.add_argument('directory',type=Path)
    parser.add_argument('--target',type=float,help='init only, 0.01–100, default 90')
    a=parser.parse_args(); root=a.directory.resolve()
    try:
        if a.action=='init':
            init(root,90 if a.target is None else a.target); return 0
        require(a.target is None,'目标只能在初评前设置')
        if a.action=='summary':
            d=read_json(root/'review.json'); rows,_=evaluate(d)
            print(summary_markdown(d,rows)); return 0
        return run(root,a.action)
    except (OSError,ValueError,KeyError,TypeError,IndexError,ImportError,AttributeError) as exc:
        print('Oak UX · 输入检查失败',exc,file=sys.stderr); return 1

if __name__=='__main__':sys.exit(main())
