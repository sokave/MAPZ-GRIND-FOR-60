"""Verify the assembled local copy against the Markdown, without signing it."""
from pathlib import Path
import re, json, fitz, unicodedata
here=Path(__file__).resolve().parents[1]
s=(here/'coursework_report.md').read_text(encoding='utf-8')
p=fitz.open(here/'build/coursework_report.pdf')
def norm(t):
    return re.sub(r'\s+','',unicodedata.normalize("NFKC",t).casefold())
texts=[page.get_text() for page in p]
assert p.is_pdf and not p.needs_pass and not p.is_repaired
assert 'Некрасов Артур Дмитрович' in texts[0] and 'ІПЗ-23-3' in texts[0]
assert 'Власенко О. В.' in texts[0]
allwords=norm(''.join(texts))
for i,pg in enumerate(p):
    assert texts[i].strip() and '�' not in texts[i],i+1
    assert all(x>0 and y>0 and x1<pg.rect.width and y1<pg.rect.height for x,y,x1,y1,*_ in pg.get_text('words')),(i+1,'text bounds')
outline=p.get_toc()
headings=[(len(k)-1,v) for k,v in re.findall(r'^(##|###) (.+)$',re.sub(r'```.*?```','',s,flags=re.S),re.M) if v!='Зміст']
assert [(l,t) for l,t,_ in outline]==headings
for l,t,n in outline:assert norm(t) in norm(texts[n-1]),(n,t)
dest=[link['page'] for n in (5,6) for link in p[n].get_links() if link['kind']==fitz.LINK_GOTO]
assert dest==[n-1 for _,_,n in outline]
pg={t:n for _,t,n in outline}
main=pg['Список використаних джерел']-pg['Вступ']
assert 50<=main<=70,main
stats=[len(p),main]+[len(re.findall(x,s,re.M)) for x in (r'^Рисунок \S+ — ',r'^Таблиця \S+ — ',r'^## Додаток ')]
stats+=[len(re.findall(r'^\d+\. ',s.split('## Список використаних джерел\n')[1].split('## Додаток А.')[0],re.M))]
for pattern in (r'^Пояснювальна записка містить .*$',r'^The report comprises .*$'):
    line=re.search(pattern,s,re.M)[0]
    assert list(map(int,re.findall(r'\d+',line)))==stats and norm(line) in allwords
for caption in re.findall(r'^(?:Рисунок|Таблиця) \S+ — .+$',s,re.M):
    assert norm(caption) in allwords,caption
assert len([i for i in p if i.get_xobjects()])==stats[2]
assert not any(x in allwords for x in ['<!--page-->','@total@','@main@','%%code','%%fig'])
# The process is placed as a vector XObject. All original captions must remain readable.
from xml.etree import ElementTree as ET
process=ET.parse(here/'models/lab10_reservation_process.bpmn').getroot()
plane_ids={e.get('bpmnElement') for e in process.find('.//{*}BPMNPlane') if e.get('bpmnElement')}
labels=[e.get('name') for e in process.iter() if e.get('name') and
        (e.get('id') in plane_ids or e.tag.endswith('}message'))]
figure=[i for i,t in enumerate(texts) if 'Рисунок 2.7 — Взаємодія під час бронювання' in t]
assert len(figure)==1,figure
f=figure[0]
assert p[f].get_xobjects() and not p[f].get_images(full=True)
assert all(norm(t) in norm(texts[f]) for t in labels),[t for t in labels if norm(t) not in norm(texts[f])]
print('PASS figure 2.7, page %d, vector BPMN with %d captions'%(f+1,len(labels)))
print('PASS pages, text bounds, all chapter and appendix headings, and',len(outline),'linked contents entries')
print('PASS %d pages, %d main pages, %d diagrams, %d tables, %d appendices and %d references'%tuple(stats))
print('PASS cover and both abstracts. Report is an unsigned working copy.')

