"""Recompute diagram metrics, using only the Python standard library."""
from collections import Counter
import json,re,graphlib
from pathlib import Path
C=Path(__file__).resolve().parents[1]
M=C/'models'
def read(p):return p.read_text(encoding='utf-8')
def table(head,rows):
    return '\n'.join('| '+' | '.join(map(str,row))+' |' for row in [head,['---']*len(head),*rows])
def classes(txt):
    parts=re.findall(r'^(?:abstract )?(class|interface) (\w+) \{\n(.*?)^\}',txt,re.S|re.M)
    return {k:dict(kind=t,ops=re.findall(r'^  [+#~-](\w+\(.*)$',b,re.M),fields=[l.strip() for l in b.splitlines() if ':' in l and '(' not in l]) for t,k,b in parts}
def ck(src):
    model=classes(src)
    edges=set()
    for line in src.splitlines():
        if re.search(r' (\*--|o--|--|-->) ',line):
            a,b=line.split()[0],line.split()[-1]
            if {a,b}<=model.keys():edges.add(tuple(sorted((a,b))))
    for n,v in model.items():
        for op in v['ops']:
            for other in set(re.findall(r'\w+',op))&model.keys()-{n}:
                edges.add(tuple(sorted([n,other])))
    parents={b:a for a,b in re.findall(r'(\w+) <\|-- (\w+)',src)}
    direct=Counter(re.findall(r'^(\w+) <\|(?:--|\.\.) ',src,re.M))
    rows=[]
    for n,v in model.items():
        d=0;p=n
        while p in parents:
            d+=1;p=parents[p]
            if d>len(model):raise ValueError(n)
        neighbours=sorted({b if a==n else a for a,b in edges if n in (a,b)})
        rows.append([n,len(v['ops']),d,direct[n],len(neighbours),', '.join(neighbours) or '—'])
    return rows
def flow(e,forks=()):
    nodes=set(sum((list(pair) for pair in e),[]))
    out=Counter(a for a,b in e)
    reachable={'Start'}
    for _ in nodes:reachable.update(b for a,b in e if a in reachable)
    if reachable!=nodes or nodes-set(out)!={'End'}:raise ValueError('disconnected flow')
    v=len(e)-len(nodes)+2
    v2=1+sum(k-1 for k in out.values())
    if v!=v2:raise ValueError('cyclomatic')
    return dict(N=len(nodes),E=len(e),V=v,V2=v2,choices=v2-sum(out[f]-1 for f in forks),edges=e)
def graph(text):
    return flow([edge.split('>') for edge in text.split()])
def compute():
    dom=read(M/'lab02_classes.puml');interfaces=read(M/'lab02_contracts.puml')
    a=ck(dom);b=ck(dom+'\n'+interfaces)
    old=ck(read(C/'evidence/baseline/lab02_classes_baseline.puml'))
    base=json.loads(read(C/'evidence/baseline/lab09_metrics_input.json'))
    edges=[list(x) for x in base['activity']['edges']]
    for a0,b0,k in [('Start','M0','Init'),('D5','M0','Increment')]:
        edges.remove([a0,b0]);edges.extend([[a0,k],[k,b0]])
    graphs={'UC03':flow(edges,['F1']),
            'A03–A04':graph('Start>A03 A03>R1 R1>A04 R1>No A04>R2 R2>No R2>R3 R3>No R3>Yes No>End Yes>End'),
            'A09':graph('Start>LockReader LockReader>C1 C1>Denied C1>LockCopy LockCopy>C2 C2>Conflict C2>C3 C3>Denied C3>Reserve Reserve>Notice Notice>C4 C4>Saved C4>Conflict C4>Error Saved>End Conflict>End Denied>End Error>End'),
            'Notification':flow(json.loads(read(M/'lab10_cases.json'))['flat_edges'])}
    c4=read(M/'lab09_modules.puml')
    modules=re.findall(r'^\s*Component\((\w+),',c4,re.M)
    arcs=[(x,y) for x,y in re.findall(r'Rel\((\w+), *(\w+),',c4) if x in modules and y in modules]
    deps={k:{y for x,y in arcs if x==k} for k in modules}
    order=list(graphlib.TopologicalSorter({k:sorted(v) for k,v in deps.items()}).static_order())
    count={k:(sum(y==k for x,y in arcs),len(deps[k])) for k in modules}
    I={k:ce/(ce+ca) for k,(ca,ce) in count.items()}
    violations=[(x,y) for x,y in arcs if I[x]<I[y]]
    def wmc(t):return sum(r[1] for r in t)
    seq='\n'.join(read(f) for f in sorted(M.glob('lab06_*.puml')))
    rfc={}
    for typ,tag in [('Notification','N'),('DeliveryAttempt','T')]:
        calls=set()
        scope=seq if tag=='N' else read(M/'lab06_sequence_c.puml')
        for rec,method in re.findall(r'^\s*'+tag+r' -> (\w+)(?: \+\+)? : [ABC]\d+ (\w+)\(',scope,re.M):
            if rec!=tag: calls.add(rec+'.'+method)
        own=len(classes(dom+'\n'+interfaces)[typ]['ops'])
        rfc[typ]=[own,sorted(calls),own+len(calls)]
    return dict(domain=a,all_types=b,baseline=wmc(old),wmc=wmc(a),extended=wmc(b),rfc=rfc,flows=graphs,arcs=arcs,modules=[[n,ca,ce,round(I[n],3)] for n,(ca,ce) in count.items()],SDP=violations,ADP_order=order)
def docs(result):
    R=result
    head=['Тип','WMC','DIT','NOC','CBO','Пов’язані типи']
    g=table(['Граф','N','E','E − N + 2','1 + Σ(d⁺ − 1)','Лише вибори'],[[n,*[v[k] for k in ['N','E','V','V2','choices']]] for n,v in R['flows'].items()])
    rfc=table(['Клас','Власні','Прямі зовнішні повідомлення','RFC'],[[t,v[0],', '.join(v[1]),v[2]] for t,v in R['rfc'].items()])
    sdp='Усі залежності прямують до модулів із меншим або рівним I.' if not R['SDP'] else 'Порушення SDP — '+str(R['SDP'])
    return f"""# Метрики остаточних моделей

Повні вхідні ребра, склад типів і результати доступні у [metrics.json](../evidence/metrics.json). Для порівняння з №9 спочатку збережено ту саму множину з 12 типів. Другий зріз додає 8 типів технічної діаграми.

## Предметна модель

Вага кожної власної операції дорівнює одиниці, включно з приватними. Перевантаження рахуються окремо. WMC не охоплює приховані методи Java. DIT — глибина успадкування від явно зображеного класу. NOC враховує безпосередніх нащадків, для інтерфейсу — реалізації. CBO рахує різних сусідів у зв’язках і сигнатурах операцій у межах зрізу. Успадкування, реалізація та переліки виключені зі зчеплення.

{table(head,R['domain'])}

Вихідна сума WMC становила {R['baseline']}, у №11 вона дорівнювала 35, у поточному файлі — **{R['wmc']}**. У №9 сподівалися отримати 36. До моделі №11 додано чотири наявні операції Notification — validPayload, finish, bindDispatcher та phase. Клас Reservation зберігає fulfill. Скасування у вебадаптері читає рядок через SQL.

## Розширена модель

{table(head,R['all_types'])}

Сума WMC за обома діаграмами — **{R['extended']}**. Зміна CBO в ширшому зрізі показує зв’язки серверної реалізації з предметними об’єктами.

## Набір відповідей за послідовностями

RFC тут дорівнює кількості оголошених операцій плюс кількість різних прямих викликів інших отримувачів на діаграмах. Ураховано виклики, які ініціює об’єкт. Повернення, самовиклики та транзитивні залежності повторно не додаються. N означає Notification, Sink — Consumer, Wait — Awaiter. T на діаграмі C означає DeliveryAttempt.

{rfc}

Для Notification це верхня межа за оголошеним інтерфейсом у змодельованих взаємодіях, а не перелік усіх методів JVM.

## Цикломатична складність

{g}

P = 1. У другій формулі сума охоплює вершини з вихідними ребрами. F1 додає одиницю до зв’язності, хоча запускає обидві гілки без вибору. У UC03 всі кінці зведені до End, два зображення A05 — до спільної дії після злиття, D4 — до чотирьох виходів. Об’єктні потоки не враховано. Уточнення R1–R3 і C1–C4 рахуються окремо. Однакові результати транзакції зведені до одного виходу. Помилка виконання показана в C4 незалежно від місця винятку. У станах початкові T01 і T06 становлять одне ребро. Пауза має два варіанти пам’яті, T09 і T10 — петлі.

## Залежності модулів

Ураховано внутрішні стрілки Rel з C4. Ca означає кількість вхідних залежностей, Ce — вихідних. I = Ce / (Ca + Ce). Базу даних винесено за межі JAR.

{table(['Модуль','Ca','Ce','I'],R['modules'])}

ADP виконується. Порядок від залежностей до клієнтів — {', '.join(R['ADP_order'])}. {sdp}

## Перевірка трьох пропозицій №9

| Пропозиція | Вихідна оцінка | За фактичною моделлю | Як тлумачити |
| --- | --- | --- | --- |
| П1. Звузити доступ до сховища | 7 модулів, 14 ребер, Ca(DataAccess) = 4 | {len(R['modules'])} модулів, {len(R['arcs'])} ребер, Ca(DataAccess) = {dict((x[0],x[1]) for x in R['modules'])['DataAccess']} | Виділено контракт BookingProcess.Port із сімома операціями, одна з них commit. Замість чотирьох запропонованих інтерфейсів зберігання залишаються два JDBC-класи. Межі модулів змінилися, тому зменшення Ca саме по собі не доводить покращення. |
| П2. Відобразити фактичні операції | Notification 2, Reservation 3, сума 29 | Notification 11, Reservation 4, сума {R['wmc']} | Зросла повнота опису для тих самих 12 типів. |
| П3. Винести деталі бронювання | N = 29, E = 36, V = 9, дочірніх графів немає | N = 31, E = 38, V = 9. Дочірні графи мають V = 4 та V = 6 | Ініціалізація та інкремент не утворюють нових розгалужень. Дочірні графи деталізують перевірки й транзакцію без подвійного підрахунку. |
"""
if __name__=='__main__':
    data=compute()
    (C/'evidence/metrics.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (C/'docs/metrics.md').write_text(docs(data),encoding='utf-8')
