"""Annotate original PNG pixels. Embed pairs into a self-contained local review."""
import base64
import html
from fractions import Fraction
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from oak import picture, require, fmt, text


def esc(value):
    return html.escape(str(value), quote=True)


def annotate(path, marks, side, dest):
    with Image.open(path) as im:
        image=im.convert('RGB')
    w,h=image.size
    color='#b63f24' if side=='before' else '#006449'
    draw=ImageDraw.Draw(image)
    r=max(10,min(32,round(w/80)))
    line=max(2,r//5)
    occupied=[]
    for index,mark in enumerate(marks,1):
        box=mark.get(side)
        if box is None: continue
        require(isinstance(box,list) and len(box)==4 and all(type(n) is int for n in box),'坐标必须是四个原图像素整数')
        x,y,u,v=box
        require(0<=x<u<=w and 0<=y<v<=h,f'{path.name} 标注越界 {box}')
        for width,ink in ((line+2,'white'),(line,color)):
            draw.rounded_rectangle((x,y,u-1,v-1),radius=6,outline=ink,width=width)
        for a,b in [(x-r//2,y),(u+r//2,y),(x,v),(u,v)]:
            cx=max(r+2,min(w-r-3,a));cy=max(r+2,min(h-r-3,b))
            if all((i-cx)**2+(j-cy)**2>(2*r+3)**2 for i,j in occupied):break
        occupied.append((cx,cy))
        draw.ellipse((cx-r,cy-r,cx+r,cy+r),fill=color,outline='white',width=2)
        draw.text((cx,cy),str(index),font=ImageFont.load_default(size=int(r*1.15)),fill='white',anchor='mm')
    image.save(dest)
    return (w,h),base64.b64encode(dest.read_bytes()).decode('ascii')


def comparisons(root,d):
    out=root/'annotated'; out.mkdir(exist_ok=True)
    require(out.resolve().parent==root and not out.is_symlink(),'输出目录不合法')
    issues={q['id']:q for q in d['issues']}
    seen=set(); blocks=[]
    for n,p in enumerate(d['pairs'],1):
        require(p['marks'],'缺少标注')
        notes=''
        for j,m in enumerate(p['marks'],1):
            require(m['id'] in issues and (m.get('before') or m.get('after')),'标注必须关联已知处方且至少框出一侧')
            q=issues[m['id']]; seen.add(q['id'])
            notes+=f'<li><b>{j}</b><a href="#item-{list(issues).index(q["id"])}">{esc(q["id"])} · {esc(q["title"])}</a></li>'
        before=picture(root,p['before']); after=picture(root,p['after'])
        require(not before.samefile(after),'请分别保存修改前和修改后截图')
        if before.read_bytes()==after.read_bytes():
            text(p.get('identicalReason'),'两张图片完全相同，请核查或填写 identicalReason 说明')
        images=''; dims=[]
        for key,label in [('before','修改前'),('after','修改后')]:
            dest=out/f'{n:02}-{key}.png'
            require(not dest.is_symlink(),'标注文件不能是软链接')
            size,data=annotate(picture(root,p[key]),p['marks'],key,dest); dims.append(size)
            alt=esc(p['title'])+' · '+label
            images+=f'<figure><figcaption class="{key}">{label} <span>{size[0]} × {size[1]}　放大 ↗</span></figcaption><button class="zoom" aria-label="放大{alt}"><img alt="{alt}" loading="lazy" src="data:image/png;base64,{data}"></button></figure>'
        require(dims[0]==dims[1],f'第 {n} 组截图尺寸不同')
        narrow=' narrow' if dims[0][0]<dims[0][1] else ''
        blocks.append(f'<article><h3><small>{n:02}</small>{esc(p["title"])}</h3><p>{esc(p["context"])}</p><div class="pair{narrow}">{images}</div><ol>{notes}</ol></article>')
    for q in issues.values():
        if q['state']=='fixed' and q['id'] not in seen: text(q.get('nonvisual'),q['id']+' 缺少截图或非视觉验证说明')
    return ''.join(blocks)


def scorecard(d,rows,records,archive):
    cards=''; timeline=''; details=''
    for k,w in d['weights'].items():
        first,last=rows[0][0][k],rows[-1][0][k]
        cards+=f'<div><strong>{esc(k)}</strong>　{w}%<p>{fmt(first)} → <b>{fmt(last)}</b> / 10</p><div class="meter"><i style="width:{float(last)*10}%"></i><u style="left:{float(first)*10}%"></u></div>贡献 {fmt(last*Fraction(str(w))/10)} 分</div>'
    for i,(r,(_,total)) in enumerate(zip(d['rounds'],rows)):
        label=f'第 {i} 轮' if i else '初评'
        state='历史自评' if archive else ('初评' if not i else '、'.join(records[i-1]['reasons']) or '复审达标')
        timeline+=f'<div class="step"><strong>{label}<br><b>{fmt(total)}</b></strong><div>{esc(r["change"])}<p>{esc(r["checks"])}</p><small>{esc(state)}</small></div></div>'
        if archive:continue
        items=''
        for k,names in d['rubric'].items():
            items+=f'<h4>{esc(k)}　均分 {fmt(rows[i][0][k])}</h4>'
            for name,(value,reason) in zip(names,r['scores'][k]):
                items+=f'<p><strong>{esc(name)} · {esc(value)}</strong>　{esc(reason)}</p>'
        details+=f'<details><summary>{label} · 子项评分与证据</summary>{items}</details>'
    return cards,timeline,details


def copy_section(d):
    """全量文案与术语审查：判断标准、术语表、逐页改写、保留词。"""
    copy=d['copy']
    index={q['id']:i for i,q in enumerate(d['issues'])}
    def issue_ref(item):
        if not item.get('issue'):
            return ''
        i=index.get(item['issue'])
        return f' <a href="#item-{i}">{esc(item["issue"])}</a>' if i is not None else ''
    parts=['<p class="prose">'+esc(copy['standard'])+'</p>']
    parts.append('<h3>术语决定</h3><div class="copy-table-wrap"><table class="copy-table"><thead><tr>'
                 '<th>术语 / 对象</th><th>当前叫法</th><th>决定</th><th>说明</th></tr></thead><tbody>')
    for g in copy['glossary']:
        parts.append('<tr>'+''.join(f'<td>{esc(v)}</td>' for v in (g['term'],g['current'],g['decision'],g.get('note','')))+'</tr>')
    parts.append('</tbody></table></div>')
    parts.append('<h3>逐页改写清单</h3>')
    for page in copy['pages']:
        parts.append('<h4>'+esc(page['name'])+'</h4><div class="copy-table-wrap"><table class="copy-table"><thead><tr>'
                     '<th>位置</th><th>原词</th><th>可能怎么理解</th><th>改成什么</th><th>验收</th></tr></thead><tbody>')
        for item in page['items']:
            where=esc(item['where'])+issue_ref(item)
            parts.append('<tr>'+f'<td>{where}</td>'+''.join(f'<td>{esc(v)}</td>' for v in (item['before'],item['risk'],item['after'],item['accept']))+'</tr>')
        parts.append('</tbody></table></div>')
    parts.append('<p class="prose"><strong>保留不改的领域词：</strong>'+esc('、'.join(copy['keep']))+'</p>')
    return ''.join(parts)


def prescriptions(d):
    states={'fixed':'已验证','open':'未处理','pending':'待验证','excluded':'复核排除'}
    result=''
    for i,q in sorted(enumerate(d['issues']),key=lambda row:row[1]['priority']):
        cells=''.join(f'<dt>{label}</dt><dd>{esc(q[key])}</dd>' for key,label in [('problem','原有问题'),('why','为何要改'),('fix','改动方案'),('accept','验收条件'),('result','验证结果'),('benefit','预计收益'),('metric','如何验证')])
        result+=f'<article class="rx" id="item-{i}"><small>{esc(q["priority"])}　/　{esc(q["id"])}　·　{states[q["state"]]}</small><h3>{esc(q["title"])}</h3><dl>{cells}</dl>{esc(q.get("nonvisual",""))}</article>'
    return result or '<p>本次未记录问题。</p>'


def deliver(root,d,rows,reasons,records,archive=False):
    from string import Template
    images=comparisons(root,d)
    cards,timeline,details=scorecard(d,rows,records,archive)
    final=rows[-1][1]; start=rows[0][1]; change=final-start
    if archive:
        status='历史自评 · 达到当时目标' if final>=Fraction(str(d['target'])) else '历史自评 · 未达目标'
    else:status='待复审 · '+'、'.join(reasons) if reasons else '复审达标'
    template=Template(Path(__file__).with_name('report.html').read_text(encoding='utf8'))
    target=('&gt; ' if d.get('strict') else '≥ ')+esc(d['target'])
    output=template.substitute(target=target,**{k:esc(d[k]) for k in ['title','scope','task','rationale','limits']},cards=cards,timeline=timeline,details=details,images=images,issues=prescriptions(d),copy=copy_section(d),score=fmt(final),start=fmt(start),delta=('+' if change>0 else '')+fmt(change),status=esc(status),tone='warn' if reasons else 'ok',count=len(d['pairs']))
    (root/'report.html').write_text(output,encoding='utf8')
    print(root/'report.html')
