"""Build the Ukrainian report from the single Markdown source and local model files.
Run python3 coursework/scripts/build_pdf.py. No network or signing operation.
"""
import argparse, io, re, os, shutil, subprocess, sys, json, tempfile, hashlib, math
from html import escape
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4,A3,A2,A1,landscape
from reportlab.lib.enums import TA_LEFT,TA_CENTER,TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.utils import simpleSplit
import fitz
sys.dont_write_bytecode=True
from draw_process import SVG as process_export, export as export_process

cw=Path(__file__).resolve().parents[1]
src=cw/'coursework_report.md'
out=cw/'build/coursework_report.pdf'
fonts=Path(os.environ.get('REPORT_FONTS','/usr/share/fonts/truetype'))
for f,path in {'Serif':'liberation/LiberationSerif-Regular','Heavy':'liberation/LiberationSerif-Bold','S':'dejavu/DejaVuSans','SB':'dejavu/DejaVuSans-Bold','M':'dejavu/DejaVuSansMono','Math':'noto/NotoSansMath-Regular'}.items():
    pm.registerFont(TTFont(f,str(fonts/(path+'.ttf'))))
pm.registerFontFamily('Serif',normal='Serif',bold='Heavy',italic='Serif',boldItalic='Heavy')
C=colors.HexColor
ink=C('#151c22');navy=C('#142f43');line=C('#8da1aa');hint=C('#37596a');light=C('#e8eff2')
pages=[];toc=[];assets={};codes=[];progress=[];links=[]
def width(s,f,z): return pm.stringWidth(s,f,z)
def markup(t):
    t=re.sub(r'\[([^\]\n]+)\]\(([^)\n]+)\)',r'\1',t)
    t=escape(t.strip(),quote=False)
    t=re.sub('`([^`]+)`',r'\1',t)
    t=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t)
    t=re.sub(r'([⁺ℕℱ↦⇸∀∅∈∉∧∨∪≙⊕◁⤔⩤])',lambda m:'<font name="'+('Math' if m[1] in '⤔⩤' else 'S')+'">'+m[1]+'</font>',t)
    return t
def para(t,w,z=14,lead=None,font='Serif',align=TA_JUSTIFY,indent=0,col=ink):
    st=ParagraphStyle('p',fontName=font,fontSize=z,leading=lead or 1.44*z,alignment=align,firstLineIndent=indent,textColor=col,splitLongWords=True)
    obj=Paragraph(markup(t),st)
    obj.wrap(w,50000)
    return obj
def page(size):
    b=io.BytesIO()
    c=Canvas(b,pagesize=size,invariant=1)
    return c,b
def finish(c,b,number,slot=None,picture=None,head=None):
    if number>1:
        w,h=c._pagesize
        c.setFillColor(hint);c.setFont('Serif',12 if w<900 else 14)
        c.drawRightString(w-44,h-30,str(number))
        if head:
            c.setFillColor(hint);c.setFont('S',8.5);c.drawString(61,h-29,head)
    c.showPage();c.save()
    item=(b.getvalue(),picture)
    if slot is None:pages.append(item)
    else:pages[slot]=item
def title(p):
    c,b=page(A4);w,h=A4
    bits=p.strip().split('\n\n')
    assert len(bits)==21
    y=h-51
    for i,t in enumerate(bits):
        z={0:13,1:13.6,2:13.4,3:13.4,4:19,5:14,6:15,7:14,8:16,11:14.5,20:14}.get(i,13.2)
        y-={4:65,5:4,7:14,8:1,9:42,12:16,14:18,16:13,17:3,18:6,19:6}.get(i,0)
        if i==20:y=75
        block=9<=i<20
        x=278 if block else 44
        obj=para(t.lstrip('# '),w-x-38,z,z*1.35,'Heavy' if i in (0,1,4,6,8,11) else 'Serif',TA_LEFT if block else TA_CENTER)
        y-=obj.height;obj.drawOn(c,x,y)
        if i==19:assert y>80,y
    finish(c,b,1)
def parse(p):
    out=[]
    for t in p.strip().split('\n\n'):
        t=t.strip()
        if not t:continue
        if t.startswith('%%code'):
            out.append(('code',codes[int(t[6:])]))
        elif t.startswith('%%fig '):out.append(('img',t[6:]))
        elif t.startswith('|'):
            data=[[v.strip() for v in x.strip().strip('|').split('|')] for x in t.splitlines() if x.strip()]
            assert len({len(r) for r in data})==1,(data[0],list(map(len,data)))
            out.append(('table',[data[0]]+data[2:]))
        elif t.startswith('### '):out.append(('h3',t[4:]))
        elif t.startswith('## '):out.append(('h2',t[3:]))
        elif re.match(r'^Таблиця \S+ — ',t):out.append(('tablecap',t))
        elif re.match(r'^Рисунок \S+ — ',t):out.append(('caption',t))
        elif re.fullmatch(r'\*\*[^*\n]+\*\*',t):out.append(('sub',t.strip('*')))
        elif re.match(r'^(?:\d+\. |- )',t):
            for l in t.splitlines():out.append(('item',l if not l.startswith('- ') else '• '+l[2:]))
        else:out.append(('text',t))
    return out
def encode(s):
    def cc(m):
        codes.append((m[1],m[2].rstrip('\n')))
        return '\n\n%%code'+str(len(codes)-1)+'\n\n'
    s=re.sub(r'<!-- source: models/(\w+)\.puml -->\n```plantuml\n.*?```',r'%%fig \1',s,flags=re.S)
    s=s.replace('<!-- bpmn -->','%%fig process')
    s=re.sub(r'```(\w*)\n(.*?)```',cc,s,flags=re.S)
    return [p.strip() for p in s.split('<!-- page -->') if p.strip()]
def codeLines(text,w,z):
    cols=int((w-16)/width('W','M',z))
    res=[]
    for ln in text.expandtabs(4).splitlines():
        while len(ln)>cols:
            n=ln.rfind(' ',0,cols+1)
            if n<cols*.53:n=cols
            res.append(ln[:n])
            ln='    '+ln[n:].lstrip()
        res.append(ln)
    return res
def codeDraw(c,ls,x,y,w,z,lead,background=True):
    if background:
        c.setFillColor(C('#f5f7f8'));c.rect(x,y-len(ls)*lead-9,w,len(ls)*lead+10,fill=1,stroke=0)
        c.setFillColor(C('#7190a0'));c.rect(x,y-len(ls)*lead-9,1.3,len(ls)*lead+10,fill=1,stroke=0)
    y-=z+4;c.setFillColor(ink)
    dx=width('W','M',z)
    for l in ls:
        pos=x+8
        for bit in re.split('([⤔⩤ℱ])',l):
            if bit:
                f='Math' if bit in ['⤔','⩤','ℱ'] else 'M'
                c.setFont(f,z if f=='M' else z*.92)
                c.drawString(pos,y,bit);pos+=dx*len(bit)
        y-=lead
def widths(name,n):
    if name in ['3.3','Г.1']:return [23,15,14,20,28]
    if name in ['3.4','Г.2','Г.3','Г.4']:return [8,20,19,12,12,14,15]
    if name in ['3.7','3.8']:return [22,8,7,8,8,47]
    if name in ['4.1','Д.5','Д.7']:return [12]+[88/(n-1)]*(n-1)
    if name.startswith('Е.') or name=='4.7':return [19,15,22,17,21,6]
    if name in ['Д.1','Д.2','Д.3','Д.4']:return [7,15,16,24,24,14]
    return {'З.1':[6,37,25,16,16],'П.1':[17,40,43],'1.1':[27,73],'1.2':[21,17,39,23],'1.3':[11,33,56],'1.4':[15,36,49],
            '1.5':[13,12,14,11,13,16,21],'1.6':[21,42,37],'2.1':[6,24,30,40],'2.2':[18,34,48],'2.3':[14,12,14,10,13,22,15],'2.4':[9,46,45],
            '3.1':[30,21,22,27],'3.2':[4,16,12,21,12,15,20],'3.5':[21,6,6,6,6,12,43],'3.6':[30,29,41],
            '3.9':[25,13,50,12],'3.10':[21,9,9,17,23,21],'3.11':[37,19,19,25],'3.12':[22,21,24,33],
            '3.13':[10,22,68],'3.14':[5,30,19,31,15],'4.2':[9,23,30,38],'4.3':[31,32,37],'4.4':[6,26,27,41],'4.5':[32,14,54],'4.6':[14,22,64],
            'А.1':[29,71],'Д.6':[8,42,8,42],'И.1':[6,37,57],'И.2':[20,34,46],'К.1':[17,22,30,31],'К.2':[28,72]}.get(name,[100/n]*n)
def tab(data,name,w,z):
    n=len(data[0]);ww=widths(name,n)
    assert len(ww)==n,(name,n,ww)
    ww=[v*w/sum(ww) for v in ww]
    center=name in ['4.1','Д.5','Д.6','Д.7','3.10','3.11','3.3','Г.1','Г.2','Г.3','Г.4','3.4']
    dx=2.2 if n>7 else 4.1
    dy=3.0*z/11 if len(data)<21 else 2.45*z/11
    if name=='З.1':dy=7.6
    if name=='П.1':dy=5.1
    cells=[]
    for i,row in enumerate(data):
        line1=[]
        for j,t in enumerate(row):
            ct=center or ww[j]<70 or (name in ['3.7','3.8'] and 0<j<5)
            if name=='З.1' and i and j==3:t='__________'
            line1.append(para(t,ww[j]-2*dx,z,z*1.17,'Heavy' if not i or j==0 else 'Serif',TA_CENTER if ct else TA_LEFT,0,navy if not i else ink))
        cells.append(line1)
    obj=Table(cells,ww,repeatRows=1)
    obj.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'MIDDLE'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,C('#f7f9fa')]),('GRID',(0,0),(-1,-1),0.38,line),('BACKGROUND',(0,0),(-1,0),light),('LINEBELOW',(0,0),(-1,0),0.8,hint),('LEFTPADDING',(0,0),(-1,-1),dx),('RIGHTPADDING',(0,0),(-1,-1),dx),('TOPPADDING',(0,0),(-1,-1),dy),('BOTTOMPADDING',(0,0),(-1,-1),dy)]))
    obj.height=obj.wrap(w,100000)[1]
    return obj
# Oversized figures use fold-out pages. Main paragraphs and source listings are A4.
dims={'lab01_usecase':A3,'lab02_classes':A2,'lab02_contracts':A2,'lab03_components':A3,'lab03_deployment':A3,
      'lab03_objects':A3,'lab04_activity':landscape(A2),'lab04_commit':landscape(A3),'lab05_notification_state':A2,
      'lab06_sequence_a':A3,'lab06_sequence_b':A3,'lab06_sequence_c':A2,'lab09_context':A3,'lab09_containers':A3,'lab09_modules':A2,
      'process':landscape(A1)}
wide={'1.5':landscape(A4),'2.3':landscape(A4),'2.4':A3,'3.2':A3,'3.13':A3,'3.14':A3,'4.2':A3,'4.4':A4,'4.7':A3,
      'Д.1':landscape(A3),'Д.2':landscape(A3),'Д.3':landscape(A3),'Д.4':landscape(A3),'Д.6':A4,
      'Е.1':A3,'Е.2':A3,'И.1':A3,'К.1':A3}
def process_sheet(blocks,sec,n):
    """Keep the text above the export short enough to allow reading the whole A1 figure."""
    size=dims['process'];w,h=size
    x=60;area=w-x-48;gap=35
    c,b=page(size)
    title=blocks[0][1]
    y=h-48
    obj=para(title,area,24,29,'Heavy',TA_LEFT,0,navy)
    obj.drawOn(c,x,y-obj.height)
    toc.append((2,title,n,48))
    y-=obj.height+13
    # The first column describes the request, the next covers locking, and the last covers retries.
    cols=((1,2),(3,),(4,5))
    widths=[(area-2*gap)*ratio for ratio in (.365,.27,.365)]
    ends=[];offset=x
    for indices,wcol in zip(cols,widths):
        yy=y
        for i in indices:
            obj=para(blocks[i][1],wcol,16,20,'Serif',TA_JUSTIFY,0)
            yy-=obj.height
            obj.drawOn(c,offset,yy)
            yy-=6
        ends.append(yy)
        offset+=wcol+gap
    y=min(ends)-9
    caption=para(blocks[-1][1],area,18.5,23,'Serif',TA_CENTER,0,navy)
    caption.drawOn(c,x,37)
    low=37+caption.height+10
    if y<=low:raise ValueError('Insufficient vertical space for BPMN')
    pic=('process',(x,h-y,x+area,h-low))
    progress.append((n,1.,1.,'process'))
    finish(c,b,n,picture=pic)

def worksheet(blocks,sec,n,slot=None):
    names=[v.split()[1] for k,v in blocks if k=='tablecap']
    name=names[0] if names else ''
    img=next((v for k,v in blocks if k=='img'),None)
    if img=='process' and slot is None and [kind for kind,_ in blocks]==['h3']+['text']*5+['img','caption']:
        return process_sheet(blocks,sec,n)
    size=dims.get(img,wide.get(name,A4))
    if sec=='Перелік умовних позначень і скорочень':size=A4
    def layout(f):
        nonlocal name
        w,h=size;x=64 if w<800 else 60
        z=(14 if w<800 else 15 if w<1100 else 17 if w<1500 else 19 if w<2000 else 22)*f
        if sec.startswith('Список'):z=13.0*f
        if sec.startswith('Завдання') and n==2:z=14.6*f
        if sec.startswith('Додаток'):z=min(z,14.4*f)
        left=48 if w>800 else 44
        area=w-x-left;av=h-100
        plan=[];name=''
        for i,(k,t) in enumerate(blocks):
            gap=9*f;g=0;limit=area;dx=0
            if k=='img':plan.append((k,t,0,7,8,0));continue
            if k=='code':
                lang,tx=t;cz=min(9.7,(area-16)/(81*.603))*f
                if lang=='java':cz=min(8.7,cz)
                ls=codeLines(tx,area,cz)
                plan.append((k,(ls,cz),len(ls)*cz*1.25+10,3,13,0))
                continue
            if k=='table':
                tz=(11 if w<800 else 12.5 if w<1100 else 13.3)*f
                if name=='З.1':tz=11.6*f
                if name in ['2.4','3.2','3.8','3.7','3.10','Е.1','Е.2','К.1','Г.2','Г.3','Г.4']:tz*=.91
                obj=tab(t,name,area,tz);gap=14*f
            elif k=='tablecap':
                name=t.split()[1];obj=para(t,limit,z*.92,z*1.06,'Heavy',TA_LEFT,0,navy);gap=6*f;g=4
            elif k=='h2':
                tx=t.upper() if t!='Abstract' and not t.startswith('Додаток') else t
                obj=para(tx,limit,z*1.15,z*1.39,'Heavy',TA_CENTER,0,navy);gap=19*f;g=0
                if sec.startswith('Завдання'):g=27
            elif k=='h3':
                obj=para(t,limit,z*1.1,z*1.32,'Heavy',TA_LEFT,0,navy);gap=12*f;g=10*f if i>1 else 0
            elif k=='caption':
                obj=para(t,limit,z*.90,z*1.12,'Serif',TA_CENTER,0,navy);gap=15*f
            elif k=='sub':
                obj=para(t,limit,z*1.03,z*1.32,'Heavy',TA_LEFT,0,navy);gap=9*f;g=5 if i else 0
            elif sec.startswith('Завдання') and n==2 and i<4:
                obj=para(t,limit,13.25*f,16.3*f,'Serif',TA_CENTER);gap=3
            else:
                if img and w>980:
                    limit=min(area,z*70)
                    dx=(area-limit)/2
                nospace=k=='item' or sec.startswith('Завдання')
                align=TA_LEFT if k=='item' or t.startswith(('Керівник роботи','Завдання прийняв','УНІВЕРСИТЕТСЬКА','UNIVERSITY LIBRARY')) else TA_JUSTIFY
                lead=z*(1.46 if k=='text' else 1.33)
                if sec.startswith('Список'):lead=z*1.26
                obj=para(t,limit,z,lead,'Serif',align,0 if nospace else 29)
                if k=='item':gap=(8.7 if sec.startswith('Список') else 5.7)*f
            plan.append((k,obj,obj.height,g,gap,dx))
        used=sum(a+b+c for _,_,a,b,c,_ in plan)-plan[-1][4]
        if img:
            width1,height1=assets[img][1]
            ratio=height1/width1
            ih=min(av-used,area*ratio)
            used+=max(ih,.57*av if img!='lab09_modules' else .42*av)
            for i,bq in enumerate(plan):
                if bq[0]=='img':plan[i]=(*bq[:2],ih,*bq[3:])
        return used/av,plan
    f=1.
    for j in range(10):
        fill,plan=layout(f)
        if fill<=1.0001:break
        f*=max(.86,min(.978,fill**(-.60)))
    if fill>1.001 or f<.67:raise ValueError((n,sec,fill,f))
    w,h=size;x=64 if w<800 else 60;area=w-x-(48 if w>800 else 44)
    c,b=page(size);y=h-55;pic=None;free=(h-100)*(1-fill)
    if free>50 and sec!='Завдання на курсову роботу':y-=min(free*.18,18)
    for k,obj,hh,g,gap,dx in plan:
        y-=g
        if k=='img':
            pic=(obj,(x,h-y,x+area,h-y+hh))
        elif k=='code':codeDraw(c,obj[0],x,y,area,obj[1],obj[1]*1.25)
        else:
            obj.drawOn(c,x+dx,y-hh)
            if k in ['h2','h3'] and slot is None:
                title1=next(v for kk,v in blocks if kk==k and v.upper()==obj.getPlainText().upper())
                toc.append((int(k[-1])-1,title1,n,round(h-y)))
        y-=hh+gap
    progress.append((n,round(f,2),round(fill,2),str(img or names or sec)[:24]))
    finish(c,b,n,slot,pic)
def longcode(blocks):
    section=blocks[0][1]
    for k,t in blocks:
        if k!='code':continue
        lang,body=t
        w,h=A4;x=57;area=w-x-42
        z=9.4;ld=z*1.26
        ls=codeLines(body,area,z)
        if lang in ['yaml','dockerfile'] and len(ls)<87:
            z=8.75
            ls=codeLines(body,area,z);ld=min(z*1.25,(h-198)/len(ls))
            if ld<z*1.09:z=8.05;ls=codeLines(body,area,z);ld=(h-166)/len(ls)
        leadtitle=blocks[:blocks.index((k,t))]
        if lang=='alloy' and len(leadtitle)>2:leadtitle=leadtitle[-1:]
        if lang=='vdmsl':leadtitle=[('sub','VDM-SL')]
        n0=0
        while ls:
            n=len(pages)+1;c,b=page(A4);y=h-54
            if n0==0:
                for typ,tt in leadtitle:
                    if typ not in ['h2','sub']:continue
                    if typ=='h2':toc.append((1,tt,n,50))
                    obj=para(tt,area,15.2 if typ=='h2' else 13.8,19,'Heavy',TA_CENTER if typ=='h2' else TA_LEFT,0,navy)
                    obj.drawOn(c,x,y-obj.height)
                    y-=obj.height+12
            cap=int((y-53)/ld);cut=min(cap,len(ls))
            if cut<len(ls):
                for i in range(cut,cut-12,-1):
                    if i>2 and (not ls[i-1].strip() or ls[i-1].startswith('└')):
                        cut=i;break
                if len(ls)-cut<10 and cut>20:cut-=8
            rows=ls[:cut];ls=ls[cut:]
            codeDraw(c,rows,x,y,area,z,ld)
            finish(c,b,n,head=(section+'  /  '+lang.upper()) if n0 else None)
            n0+=1
def indexpages(slots):
    groups=[[x for x in toc if x[2]<next(j[2] for j in toc if j[1].startswith('Розділ 3.'))]]
    groups.append([x for x in toc if x not in groups[0]])
    for ind,entries in enumerate(groups):
        n=slots[ind]+1;c,b=page(A4);w,h=A4;y=h-57;x=62;right=w-45
        o=para('ЗМІСТ' if not ind else 'ЗМІСТ  ·  ПРОДОВЖЕННЯ',right-x,16 if not ind else 13,21,'Heavy',TA_CENTER,0,navy)
        o.drawOn(c,x,y-o.height);y-=o.height+19
        total=0;z=12.4
        while True:
            items=[];total=0
            for lvl,t,pg,top in entries:
                start=x+15*(lvl-1);f='Heavy' if lvl==1 else 'Serif'
                oo=para(t,right-start-38,z,z*1.15,f,TA_LEFT,0,navy if lvl==1 else ink)
                total+=oo.height+(12 if lvl==1 else 5)
                items.append((start,oo,lvl,pg,f))
            if total<y-48:break
            z-=.25
        for start,obj,lvl,pg,f in items:
            y-=6 if lvl==1 else 1
            y-=obj.height;obj.drawOn(c,start,y)
            c.setFont(f,z);c.setFillColor(navy);c.drawRightString(right,y+z*.15,str(pg))
            endpoint=right-29
            t=obj.getPlainText()
            last=simpleSplit(t,f,z,right-start-38)[-1]
            if start+width(last,f,z)+6<endpoint:
                c.setDash([.6,2.1]);c.setLineWidth(.48);c.setStrokeColor(line)
                c.line(start+width(last,f,z)+6,y+z*.3,endpoint,y+z*.3);c.setDash()
            links.append((n-1,pg-1,(x,h-y-obj.height-2,right+2,h-y+3)))
            y-=6 if lvl==1 else 4
        assert y>=39,y
        finish(c,b,n,n-1)
def load_art(folder,exported):
    for item in json.loads((cw/'docs/figures.json').read_text(encoding='utf-8')):
        name=item['name'];sv=cw/'build/diagrams'/(name+'.svg')
        p=folder/(name+'.pdf')
        if not p.exists() or p.stat().st_mtime<sv.stat().st_mtime:
            subprocess.run(['inkscape',str(sv),'--export-filename='+str(p)],check=True,stderr=subprocess.PIPE)
        with fitz.open(p) as d:assets[name]=(p,(d[0].rect.width,d[0].rect.height))
    p=folder/'process.pdf'
    svg_path = Path(exported).resolve() if exported else process_export
    subprocess.run(['inkscape',str(svg_path),'--export-filename='+str(p)],check=True,stderr=subprocess.PIPE)
    with fitz.open(p) as d:assets['process']=(p,(d[0].rect.width,d[0].rect.height))
def number(n,a,b,c):
    return str(n)+' '+(c if 11<=n%100<=14 else a if n%10==1 else b if 2<=n%10<=4 else c)
def counts(s):
    pg={t:n for lvl,t,n,top in toc}
    main=pg['Список використаних джерел']-pg['Вступ']
    n=len(pages)
    fig=len(re.findall(r'^Рисунок \S+ — ',s,re.M));tb=len(re.findall(r'^Таблиця \S+ — ',s,re.M))
    ref=len(re.findall(r'^\d+\. ',s.split('## Список використаних джерел\n')[1].split('## Додаток А.')[0],re.M))
    print('Pages',n,'main',main,'figures',fig,'tables',tb,'references',ref)
    pp=number(n,'сторінку','сторінки','сторінок')
    mm=number(main,'сторінку','сторінки','сторінок')
    ff=number(fig,'рисунок','рисунки','рисунків')
    tt=number(tb,'таблицю','таблиці','таблиць')
    rr=number(ref,'джерело','джерела','джерел')
    s=re.sub(r'^Пояснювальна записка містить .*$',f'Пояснювальна записка містить {pp}, з них {main} — основна частина, {ff}, {tt}, 9 додатків та {rr}.',s,flags=re.M)
    s=re.sub(r'^The report comprises .*$',f'The report comprises {n} pages, including {main} pages of main text, {fig} figures, {tb} tables, 9 appendices and {ref} references.',s,flags=re.M)
    s=re.sub(r'Основна частина займає .+$',f'Основна частина займає {mm}. У записці наведено {ff}, {tt}, 9 додатків і {rr}.',s,flags=re.M)
    return s
def build(art,exported):
    if not exported and not process_export.exists():
        export_process()
    subprocess.run([sys.executable,str(cw/'scripts/verify.py'),'--before-pdf'],check=True)
    s=src.read_text(encoding='utf-8')
    load_art(art,exported)
    parts=encode(s)
    title(parts[0])
    sec='';rerender=[]
    for i,p in enumerate(parts[1:],1):
        block=parse(p)
        n=len(pages)+1
        sec=next((t for k,t in block if k=='h2'),sec)
        if '<!-- auto-toc -->' in p:
            slots=[len(pages),len(pages)+1];pages.extend([None,None]);continue
        if sec.startswith(('Додаток В.','Додаток Г.','Додаток Ж.')) and any(k=='code' for k,t in block):
            longcode(block);continue
        if sec=='Перелік умовних позначень і скорочень':
            rows=block[-1][1];half=1+math.ceil((len(rows)-1)/2)
            worksheet(block[:-1]+[('table',rows[:half])],sec,n)
            worksheet([('tablecap','Таблиця П.1 — Умовні позначення й скорочення (продовження)'),('table',[rows[0]]+rows[half:])],sec,n+1)
        else:
            worksheet(block,sec,n)
        if sec in ['Реферат','Abstract'] or 'Основна частина займає' in p:rerender.append((i,n,sec))
    new=counts(s);rev=encode(new)
    for i,n,sec in rerender:worksheet(parse(rev[i]),sec,n,n-1)
    indexpages(slots)
    doc=fitz.open()
    for box,pic in pages:
        with fitz.open(stream=box,filetype='pdf') as one:doc.insert_pdf(one)
        if pic:
            name,r=pic
            with fitz.open(assets[name][0]) as fig:doc[-1].show_pdf_page(fitz.Rect(r),fig,0,keep_proportion=True)
    for a,b,r in links:doc[a].insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(r),'page':b,'to':fitz.Point(0,0)})
    for pg in doc:
        for t in re.findall(r'URL \[([^\]]+)\]',new):
            if t not in pg.get_text().replace('\n',''):continue
            for rect in pg.search_for(t):
                pg.insert_link({'kind':fitz.LINK_URI,'from':rect,'uri':t})
    doc.set_toc([[lvl,t,n,max(0,top-12)] for lvl,t,n,top in toc],collapse=1)
    doc.set_metadata({'title':parts[0].split('\n\n')[8].strip('*«»'),'author':'Некрасов Артур Дмитрович','subject':'Моделювання та аналіз програмного забезпечення · ІПЗ-23-3','creator':'Markdown / PlantUML / ReportLab','keywords':'UML, BPMN, Z, VDM-SL, Alloy, C4, Java'})
    doc.save(art/'final.pdf',garbage=4,deflate=True,clean=True)
    doc.close()
    src.write_text(new,encoding='utf-8')
    shutil.copyfile(art/'final.pdf',out)
    print('Scale and fill outside normal range:',[v for v in progress if v[1]<.90 or v[2]<.57])
    if args.verbose:
        print('\n'.join(map(str,progress)))
    print(out)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache',type=Path,help='Working directory for intermediate local diagram PDFs')
    parser.add_argument('--process-svg',type=Path,help='Optional original SVG export of the same BPMN model from the editor')
    parser.add_argument('-v','--verbose',action='store_true')
    args=parser.parse_args()
    if args.cache:
        args.cache.mkdir(parents=True,exist_ok=True)
        build(args.cache.resolve(),args.process_svg)
    else:
        with tempfile.TemporaryDirectory() as d:build(Path(d),args.process_svg)

