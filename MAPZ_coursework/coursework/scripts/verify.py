"""Offline consistency checks. These do not replace VDMJ, Alloy, Maven, or CI."""
import sys,hashlib,json,re,csv,base64,xml.etree.ElementTree as ET
from pathlib import Path
sys.dont_write_bytecode=True
import metrics
if not __debug__:raise SystemExit("Run without -O")
cw=Path(__file__).resolve().parents[1]
root=cw.parent
m=cw/'models';ev=cw/'evidence'
def text(f):return f.read_text(encoding='utf-8-sig')
def data(f):return json.loads(text(f))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def rows(f):return list(csv.reader(text(m/f).splitlines(),delimiter=';'))
def ok(t):print('PASS',t)
report=text(cw/'coursework_report.md')
puml=set(p.name for p in m.glob('*.puml'))
manifest=data(ev/'render.json')['models']
assert puml==set(manifest)
for n in puml:
    svg=cw/'build/diagrams'/(Path(n).stem+'.svg')
    assert sha(m/n)==manifest[n]['puml'] and sha(svg)==manifest[n]['svg'],n
    assert ET.parse(svg).getroot().tag.endswith('svg')
sources=re.findall(r'<!-- source: models/(\w+\.puml) -->\n```plantuml\n(.*?)```\n\nРисунок ([0-9.]+) — ([^\n]+)',report,re.S)
assert len(sources)==report.count('```plantuml')==len(puml)-1
assert {n for n,_,_,_ in sources}==puml-{'lab10_states_numbered.puml'}
assert sha(m/'lab10_states_numbered.puml')==sha(m/'lab05_notification_state.puml')
for n,block,num,title in sources:assert block==text(m/n),n
assert [(f['name']+'.puml',f['number'],f['title']) for f in data(cw/'docs/figures.json')]==[(n,num,t) for n,_,num,t in sources]
assert len(re.findall(r'^### [1-4]\.\d+\.',report,re.M))==24
for file in [m/'lab07_spec_z.txt',m/'lab07_spec.vdmsl',*m.glob('*.als')]:
    assert text(file).strip() in report,file
ok(f'{len(puml)} rendered sources, {len(sources)} PlantUML blocks, T01-T12 alias, formal sources, 24 headings')
gallery=text(cw/'build/MAPZ_models.html')
entries=json.loads(gallery.split('const data=')[1].split(', el=id=>')[0])
assert len(entries)==len(sources)
for item,(n,_,num,title) in zip(entries,sources):
    assert (item['name']+'.puml',item['number'],item['title'])==(n,num,title)
    assert base64.b64decode(item['img'])==(cw/'build/diagrams'/(item['name']+'.svg')).read_bytes()
ok('17 local SVG images match the offline gallery')

plain=re.sub(r'```.*?```','',report,flags=re.S)
for caption in ('Рисунок','Таблиця'):
    ids=re.findall('^'+caption+r' (\S+) — ',plain,re.M)
    assert len(set(ids))==len(ids),caption
    for ch in range(1,5):
        seq=[int(x.split('.')[1]) for x in ids if x.startswith(str(ch)+'.')]
        assert seq==list(range(1,len(seq)+1)),(ch,caption,seq)
assert len(re.findall(r'^Рисунок [0-9.]+ — ',plain,re.M))==18
assert 'збігається з рисунком 2.11.' in plain and 'Рисунок 2.11 — Життєвий цикл сповіщення' in plain
assert len(re.findall(r'^## Додаток ',plain,re.M))==9
body,refs=plain.split('## Список використаних джерел\n')
refs=refs.split('## Додаток А.')[0]
expected=[int(x) for x in re.findall(r'^(\d+)\. ',refs,re.M)]
mentioned=[int(c) for x in re.findall(r'\[(\d+(?:, \d+)*)\]',body) for c in x.split(', ')]
assert expected==list(range(1,25))==list(dict.fromkeys(mentioned)),(expected,mentioned)
ok('numbered tables and figures, 9 appendices and 24 references in order of first use')

links=0
for f in [root/'README.md',root/'glossary.md',cw/'README.md',cw/'coursework_report.md',*m.glob('*.md'),*(cw/'docs').glob('*.md')]:
    for href in re.findall(r'\]\(([^)\n]+)\)',re.sub(r'```.*?```','',text(f),flags=re.S)):
        if href.startswith(('https://','http://','#')):continue
        target=f.parent/href.split('#')[0]
        if '--before-pdf' in sys.argv and target==cw/'build/coursework_report.pdf':continue
        assert target.exists(),(str(f),href)
        links+=1
ok(f'{links} local Markdown links')
uc=text(m/'lab01_usecase.puml')
ctx=text(m/'lab09_context.puml')
actors={i.replace('\\n',' ') for i in re.findall(r'^actor "([^"]+)"',uc,re.M)}
assert actors==set(re.findall(r'^(?:Person|System_Ext)\(\w+, "([^"]+)"',ctx,re.M)) and len(actors)==5
assert len(re.findall('usecase "UC',uc))==12
src=root/'src/main/java/ua/ztu/mapz/library'
tests=root/'src/test/java/ua/ztu/mapz/library'
assert len(list(src.rglob('*.java')))==29 and len(list(tests.glob('*.java')))==7
j={f.stem:text(f) for f in src.rglob('*.java')}
for name,body in re.findall(r'enum (\w+) \{([^}]*)\}',text(m/'lab02_enums.puml')):
    assert body.split()==re.search(r'enum \w+\s*\{([^}]+)',j[name])[1].replace(',',' ').split(),name
for name,item in metrics.classes(text(m/'lab02_classes.puml')+'\n'+text(m/'lab02_contracts.puml')).items():
    cls=j['NotificationWorker'] if name=='Waiter' else j['DeliveryAttempt'] if name=='Awaiter' else j[name]
    if item['kind']=='class':assert len(item['fields'])>=3 and len(item['ops'])>=2,name
    for op in item['ops']:
        assert re.search(r'\b'+op.split('(')[0]+r'\s*\(',cls),(name,op)
    for field in item['fields']:
        assert re.search(r'\b'+field.split(':')[0].lstrip('+-#~/')+r'\b',cls),(name,field)
inter=text(cw/'docs/interactions.md')
ids=re.findall(r'^\| ([ABC]\d\d) \|',inter,re.M)
seq='\n'.join(text(f) for f in sorted(m.glob('lab06_*.puml')))
assert sorted(ids)==sorted(re.findall(r' : ([ABC]\d\d) ',seq)) and len(set(ids))==32
ok('5 actors, 12 use cases, Java member names, enum literals, 32 sequence IDs')
g=metrics.compute()
assert json.loads(json.dumps(g))==data(ev/'metrics.json') and metrics.docs(g)==text(cw/'docs/metrics.md')
assert g['wmc']==39 and g['extended']==59 and not g['SDP']
for n in range(1,17):assert f'| У{n} |' in report
assert len(re.findall(r'^\| \d+ \|',text(cw/'docs/consistency.md'),re.M))==13
ok('WMC, DIT, NOC, CBO, RFC, four flow graphs, module metrics, 16 rules and 13 changes')
archive=data(ev/'lab08/lab08_results.json')
assert sha(m/'lab08_model_static.als')==sha(m/'lab08_static.als')
expect={}
for k,v in archive['models'].items():
    f=m/f'lab08_{k}.als'
    assert sha(f)==v['sha256']
    cmds=re.findall(r'^(?:run|check)\s+(\w+).*?\bexpect\s+([01])',text(f),re.M|re.S)
    assert len(cmds)==v['commands']==len(re.findall(r'^(?:run|check)\s+',text(f),re.M))
    for n,x in cmds:expect[k,n]=bool(int(x))
assert len(expect)==len(archive['results'])==27
for item in archive['results']:
    assert item['ok'] and expect[item['model'],item['name']]==item['expected_sat']==item['sat']
assert text(ev/'lab07/VDMJ_results.txt').count('PASS C')==17
ok('archived results only: Alloy 4 SHA-256 matches and 27 expected outcomes; VDMJ 17 recorded checks')
bn='{http://www.omg.org/spec/BPMN/20100524/MODEL}'
b=ET.parse(m/'lab10_reservation_process.bpmn')
objects={x.get('id'):x for x in b.iter() if x.get('id')}
assert len(objects)==sum(1 for x in b.iter() if x.get('id'))
for x in b.iter():
    for k in ('sourceRef','targetRef','bpmnElement','messageRef','processRef','default'):
        if x.get(k):assert x.get(k) in objects,(x.get('id'),k)
    if x.tag in {bn+'incoming',bn+'outgoing'}:assert x.text in objects
for tag,count in [('participant',4),('exclusiveGateway',10),('parallelGateway',2),('timerEventDefinition',2),('messageFlow',10)]:assert len(list(b.iter(bn+tag)))==count
assert sum(x.tag.startswith(bn) and x.tag.endswith('Task') for x in b.iter())==18
assert 'repeatCount < 2' in objects['f_retry_yes'].find(bn+'conditionExpression').text
guards={x.text for gw in b.iter(bn+'exclusiveGateway') for x in gw.findall(bn+'outgoing')}
trans=set(re.findall(r'\bT\d\d\b',text(m/'lab05_notification_state.puml')))
cases=data(m/'lab10_cases.json')
assert len(guards)==20 and len(trans)==12 and sum(x=='—' for row in rows('lab10_state_event.csv') for x in row)==28
assert sum(c['basis'] for c in cases['state_cases'])==g['flows']['Notification']['V']
for label,key,expected in [('gateway','bpmn_cases',guards),('transition','state_cases',trans)]:
    mat=rows('lab10_'+label+'_coverage.csv');heads=mat[0][1:]
    assert set(heads)==expected=={h for i,h in enumerate(heads,1) if any(r[i]=='1' for r in mat[1:])}
    listed={v['id']:v for v in cases[key]}
    assert set(listed)=={row[0] for row in mat[1:]}
    for row in mat[1:]:
        assert len(row)==len(heads)+1 and set(row[1:])<={'0','1'}
        if key=='state_cases':assert {h for h,x in zip(heads,row[1:]) if x=='1'}==set(listed[row[0]]['transitions'])
ok('BPMN references, 4 pools, 18 tasks, 12/12 transitions and 20/20 XOR outputs covered by matrices')
xml=ET.parse(ev/'lab11/lab11_junit.xml')
seen={(x.get('classname').split('.')[-1],x.get('name')) for x in xml.iter('testcase') if not any(x.find(q) is not None for q in ['error','failure','skipped'])}
assert len(seen)==len(list(xml.iter('testcase')))==94
trace=text(cw/'docs/traceability.md')
assert trace.count('| `test` |')==33
tc=[]
for cls in ['NotificationModelTest','BpmnScenarioTest']:
    for num,k,method in re.findall(r'@DisplayName\("ТК-(\d+) / ((?:SC|TC)-\d+)[^"]*"\)\s+void (\w+)\(\)',text(tests/(cls+'.java'))):
        assert (cls,method) in seen and 'ТК-'+num+' · '+k+' · `'+method+'`' in trace,(cls,k)
        tc.append(k)
assert len(tc)==30 and set(tc)=={x['id'] for x in cases['bpmn_cases']+cases['state_cases']}=={r[0] for r in rows('lab10_test_cases.csv')[1:]}
for method in ['concurrent','quota','atomicPair','rollback']:assert ('JdbcIntegrationTest',method) in seen
assert 'coursework/models' in text(root/'pom.xml') and 'coursework/models' in text(root/'Dockerfile')
assert 'mvn -B -ntp verify' in text(root/'.gitlab-ci.yml')
ET.parse(root/'pom.xml')
ok('33 traceability rows, 30 JUnit method mappings, 94 archived test cases, build paths')
print('Scope: static file and archived result checks. No CI, external solvers, Docker or Maven started.')
