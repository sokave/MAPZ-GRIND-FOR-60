"""Compile the actual domain and application classes, then replay JSON with no external packages."""
from pathlib import Path
import tempfile, subprocess, json, csv, re, os

cw = Path(__file__).resolve().parents[1]
src = cw.parent / 'src'
model = cw / 'models'
cases = json.loads((model/'lab10_cases.json').read_text(encoding='utf-8'))
events = {'prepare':'PREPARE', 'send':'SEND', 'pause':'PAUSE', 'resume':'RESUME',
          'recordResult':'RECORD_RESULT','scheduleRetry':'SCHEDULE_RETRY'}
out = []
def quoted(v): return json.dumps(v,ensure_ascii=False)
def expect(d):
    for k,v in d.items():
        out.append(f'eq(field("{k}"), "{str(v).lower() if isinstance(v,bool) else str(v) if v is not None else "null"}");')
def step(a):
    if 'now' in a: out.append(f'clock.minute({int(a["now"])});')
    if a['event']=='register':
        out.append('register('+quoted(a.get('payload',True))+');')
    else:
        at = f'Instant.EPOCH.plusSeconds({int(a["at"])*60})' if 'at' in a else 'clock.instant().plusSeconds(600)'
        out.append(f'fire(NotificationEvent.{events[a["event"]]}, {int(a.get("a",1))}L, {quoted(a.get("ok",False))}, {at});')
    expect(a.get('expect',{}))
for case in cases['state_cases']:
    out.append('reset('+quoted(case['id'])+');')
    for a in case['setup']: step(a)
    out.append('if(n!=null)n.clearTrace();')
    for a in case['actions']: step(a)
    expect(case['expected'])
    out.append('eq(String.join(",",n.trace()),'+quoted(','.join(case['transitions']))+'); pass();')
def csvitems(v): return ','.join(quoted(i) for i in v)
for case in cases['bpmn_cases']:
    out.append('reset('+quoted(case['id'])+');')
    c=case['expected']
    args=[quoted(case.get(k,True)) for k in ['eligible','available','confirmed','workerReady']]
    args+=['List.of('+csvitems(case.get(k,default))+')' for k,default in [('commits',['SAVED']),('retryRequests',[True])]]
    args+=['List.of('+csvitems([str(x).lower() for x in case.get('responses',[True])])+')']
    args+=[quoted(str(c[k]).lower() if isinstance(c[k],bool) else 'null' if c[k] is None else str(c[k])) for k in ['booking','mainAttempts','reserved','worker','workerTries']]
    out.append('booking('+','.join(args)+'); pass();')
rows=list(csv.reader((model/'lab10_state_event.csv').read_text(encoding='utf-8-sig').splitlines(),delimiter=';'))
hidden=0
for row in rows[1:]:
    for j,value in enumerate(row[1:],1):
        if value=='—':
            phase=row[0]
            if not re.fullmatch('[a-zA-Z]+',phase): raise ValueError(phase)
            ev=events[rows[0][j].split('(')[0]]
            out.append(f'hidden(NotificationPhase.{phase},NotificationEvent.{ev});')
            hidden+=1
if hidden!=28:raise ValueError('state/event table')
out.append(f'System.out.println("PASS hidden pairs: {hidden} / {hidden}");')
out.append('exhaustive();')
code=(cw/'scripts/CoreCheck.java.in').read_text(encoding='utf-8').replace('// INSERT_CASES','\n        '.join(out))
base=src/'main/java/ua/ztu/mapz/library'
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'CoreCheck.java'
    f.write_text(code,encoding='utf-8')
    java=['java','-Dfile.encoding=UTF-8']
    files=[*sorted((base/'domain').glob('*.java')),*sorted((base/'application').glob('*.java')),src/'test/java/ua/ztu/mapz/library/MutableClock.java',f]
    subprocess.run([*java,'-m','jdk.compiler/com.sun.tools.javac.Main','-encoding','UTF-8','-d',tmp,*map(str,files)],check=True)
    subprocess.run([*java,'-cp',tmp,'CoreCheck'],check=True)
