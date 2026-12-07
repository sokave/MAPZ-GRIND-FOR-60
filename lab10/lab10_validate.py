"""Validate the lab models, replay model-derived cases and export coverage.

python3 lab10_validate.py
Optional: --xsd /path/to/BPMN20.xsd --plantuml /path/to/plantuml.jar
This is a reference-model check, not execution of a production library app.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import csv
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
B='http://www.omg.org/spec/BPMN/20100524/MODEL'
DI='http://www.omg.org/spec/BPMN/20100524/DI'
DC='http://www.omg.org/spec/DD/20100524/DC'
ED='http://www.omg.org/spec/DD/20100524/DI'
STATES=['Queued','Ready','Paused','WaitingResult','RetryWait','Sent']
EVENTS=['prepare','send','pause','resume','recordResult','scheduleRetry']
ALLOWED={'Queued':{'prepare','pause'},'Ready':{'send','pause'},'Paused':{'resume'},
         'WaitingResult':{'recordResult'},'RetryWait':{'send','scheduleRetry'},'Sent':set()}


class Notice:
    def __init__(self):
        self.phase=None;self.attempts=0;self.retryAt=None;self.resumeTo=None
        self.prepared=False;self.awaiting=False;self.finished=False;self.payload=True

    def snapshot(self):
        return {k:getattr(self,k) for k in ('phase','attempts','retryAt','resumeTo',
                                         'prepared','awaiting','finished','payload')}

    def step(self,a):
        event=a['event'];now=a.get('now',0);transitions=[];accepted=True
        before=self.snapshot()
        if event=='register' and self.phase is None:
            self.phase='Queued';self.payload=a.get('payload',True)
            transitions=['T01','T06']
        elif event=='prepare' and self.phase=='Queued' and self.payload:
            self.phase='Ready';self.prepared=True;transitions=['T02']
        elif event=='pause' and self.phase in ('Queued','Ready'):
            self.resumeTo=self.phase;self.phase='Paused';transitions=['T04']
        elif event=='resume' and self.phase=='Paused':
            self.phase=self.resumeTo;self.resumeTo=None;self.prepared=self.phase=='Ready'
            transitions=['T05']
        elif event=='send' and (self.phase=='Ready' or
              (self.phase=='RetryWait' and now>=self.retryAt)):
            transitions=['T03' if self.phase=='Ready' else 'T11']
            self.phase='WaitingResult';self.attempts+=1;self.retryAt=None;self.awaiting=True
        elif event=='recordResult' and self.phase=='WaitingResult':
            if a['a']!=self.attempts: transitions=['T09']
            elif a['ok']:
                self.phase='Sent';self.awaiting=False;self.finished=True;transitions=['T07','T12']
            else:
                self.phase='RetryWait';self.awaiting=False;self.retryAt=now+5;transitions=['T08']
        elif event=='scheduleRetry' and self.phase=='RetryWait' and a['at']>now:
            self.retryAt=a['at'];transitions=['T10']
        else: accepted=False
        after=self.snapshot()
        if not accepted or transitions==['T09']: assert after==before
        if transitions==['T10']:
            assert {k:v for k,v in before.items() if k!='retryAt'}=={
                k:v for k,v in after.items() if k!='retryAt'}
        assert (self.retryAt is not None)==(self.phase=='RetryWait')
        assert (self.resumeTo is not None)==(self.phase=='Paused')
        assert self.awaiting==(self.phase=='WaitingResult')
        if self.phase in ('Queued','Ready','Paused'): assert self.attempts==0
        if self.phase in ('WaitingResult','RetryWait','Sent'): assert self.attempts>0
        return {'accepted':accepted,'transitions':transitions,'before':before,'after':after}


def flat_edges(result):
    before=result['before'];out=[]
    for tid in result['transitions']:
        edge={'T01':('Start','Queued'),'T02':('Queued','Ready'),
              'T03':('Ready','WaitingResult'),'T07':('WaitingResult','Sent'),
              'T08':('WaitingResult','RetryWait'),'T09':('WaitingResult','WaitingResult'),
              'T10':('RetryWait','RetryWait'),'T11':('RetryWait','WaitingResult'),
              'T12':('Sent','End')}.get(tid)
        if tid=='T04': edge=(before['phase'],'Paused'+before['phase'])
        if tid=='T05': edge=('Paused'+before['resumeTo'],before['resumeTo'])
        # T06 is the initial default included in Start -> Queued after normalization.
        if edge: out.append(edge)
    return out


def rank(rows):
    a=[[Fraction(v) for v in row] for row in rows];r=0
    for col in range(len(a[0])):
        pivot=next((i for i in range(r,len(a)) if a[i][col]),None)
        if pivot is None: continue
        a[r],a[pivot]=a[pivot],a[r];factor=a[r][col]
        a[r]=[v/factor for v in a[r]]
        for i in range(len(a)):
            if i!=r and a[i][col]:
                factor=a[i][col];a[i]=[x-factor*y for x,y in zip(a[i],a[r])]
        r+=1
        if r==len(a): break
    return r


def booking_scenario(case):
    branches=[];timers=[];repeat=0;attempts=0;plan=case.get('commits',['SAVED'])
    while True:
        branches.append('f_entry');attempts+=1
        assert attempts<=3
        if not case.get('eligible',True):
            branches.append('f_eligible_no');return {'booking':'REFUSED','worker':None,
                'reserved':False,'mainAttempts':attempts,'workerTries':0},branches,timers
        branches.append('f_eligible_yes')
        if not case.get('available',True):
            branches.append('f_available_no');return {'booking':'REFUSED','worker':None,
                'reserved':False,'mainAttempts':attempts,'workerTries':0},branches,timers
        branches.append('f_available_yes')
        if not case.get('confirmed',True):
            branches.append('f_confirm_no');return {'booking':'CANCELLED','worker':None,
                'reserved':False,'mainAttempts':attempts,'workerTries':0},branches,timers
        branches.append('f_confirm_yes');commit=plan[attempts-1]
        assert commit in ('SAVED','CONFLICT','DENIED','ERROR')
        branches.append('f_commit_'+commit.lower())
        if commit=='SAVED': break
        if commit in ('DENIED','ERROR'):
            return {'booking':commit,'worker':None,'reserved':False,
                    'mainAttempts':attempts,'workerTries':0},branches,timers
        requested=case.get('retryRequests',[True]*3)[repeat]
        if requested and repeat<2:
            branches.append('f_retry_yes');repeat+=1
        else:
            branches.append('f_retry_no');return {'booking':'CANCELLED','worker':None,
                'reserved':False,'mainAttempts':attempts,'workerTries':0},branches,timers
    if not case.get('workerReady',True):
        branches.append('w_ready_no')
        return {'booking':'SAVED','worker':'NOT_READY','reserved':True,
                'mainAttempts':attempts,'workerTries':0},branches,timers
    branches.append('w_ready_yes')
    for i,result in enumerate(case.get('responses',[True]),1):
        assert i<=3
        if result is True:
            branches.append('w_result_yes')
            return {'booking':'SAVED','worker':'SENT','reserved':True,
                    'mainAttempts':attempts,'workerTries':i},branches,timers
        if result=='TIMEOUT': timers.append('w_timeout')
        else:
            assert result is False;branches.append('w_result_no')
        branches.append('w_failure_merge')
        if i<3:
            branches.append('w_budget_yes');timers.append('retry_timer')
        else:
            branches.append('w_budget_no')
            return {'booking':'SAVED','worker':'DEFERRED','reserved':True,
                    'mainAttempts':attempts,'workerTries':i},branches,timers
    raise AssertionError('Scenario must include a final worker outcome')


def describe(a):
    args=', '.join(f'{k}={v}' for k,v in a.items() if k not in ('event','expect'))
    return a['event']+'('+args+')'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--xsd',type=Path);parser.add_argument('--plantuml',type=Path)
    args=parser.parse_args()
    data=json.loads((ROOT/'lab10_cases.json').read_text(encoding='utf-8'))
    model=ET.parse(ROOT/'lab10_reservation_process.bpmn');root=model.getroot()
    elems={e.get('id'):e for e in root.iter() if e.get('id')}
    owner={};node_ids=set();flow_nodes=[];types=Counter();processes=root.findall('{'+B+'}process')
    for p in processes:
        for e in p:
            typ=e.tag.split('}')[-1]
            if typ.endswith('Task') or typ.endswith('Event') or typ.endswith('Gateway'):
                owner[e.get('id')]=p.get('id');node_ids.add(e.get('id'));flow_nodes.append(e);types[typ]+=1
    flows=root.findall('.//{'+B+'}sequenceFlow');messages=root.findall('.//{'+B+'}messageFlow')
    incoming=defaultdict(list);outgoing=defaultdict(list)
    for f in flows:
        a,b=f.get('sourceRef'),f.get('targetRef')
        assert owner[a]==owner[b]
        outgoing[a].append(f.get('id'));incoming[b].append(f.get('id'))
    pool_of={}
    for p in root.findall('.//{'+B+'}participant'):
        pool_of[p.get('id')]=p.get('id')
        if p.get('processRef'):
            for n,proc in owner.items():
                if proc==p.get('processRef'): pool_of[n]=p.get('id')
    for f in messages:
        assert pool_of[f.get('sourceRef')]!=pool_of[f.get('targetRef')]
    for n in flow_nodes:
        expected_in=set(incoming[n.get('id')]);expected_out=set(outgoing[n.get('id')])
        assert expected_in=={c.text for c in n.findall('{'+B+'}incoming')}
        assert expected_out=={c.text for c in n.findall('{'+B+'}outgoing')}
    assert len(outgoing['and_fork'])==2 and len(incoming['and_join'])==2
    # Both local branches reach the join without waiting on the provider process.
    for first in outgoing['and_fork']:
        node=elems[first].get('targetRef');seen=set()
        while node!='and_join':
            assert node not in seen;seen.add(node)
            assert owner[node]=='booking_process'
            assert elems[node].tag.split('}')[-1] not in ('receiveTask','endEvent')
            assert len(outgoing[node])==1
            node=elems[outgoing[node][0]].get('targetRef')
    diagram_shapes={e.get('bpmnElement') for e in root.findall('.//{'+DI+'}BPMNShape')}
    assert node_ids<=diagram_shapes
    for edge in root.findall('.//{'+DI+'}BPMNEdge'):
        assert edge.get('bpmnElement') in elems
        assert len(edge.findall('{'+ED+'}waypoint'))>=2
    assert all(e.get('bpmnElement') in elems for e in root.findall('.//{'+DI+'}BPMNShape'))
    task_count=sum(n for typ,n in types.items() if typ.endswith('Task'))
    assert task_count>=8 and len([t for t in types if t.endswith('Task')])>=3
    xor={e.get('id'):outgoing[e.get('id')] for e in flow_nodes if e.tag.endswith('exclusiveGateway')}
    target_branches={f for fs in xor.values() for f in fs}
    transition_ids=[f'T{i:02}' for i in range(1,13)]
    covered=set();vectors=[];rows=[];results=[];negative_cells=set()
    edges=[tuple(e) for e in data['flat_edges']]
    for case in data['state_cases']:
        n=Notice()
        for action in case.get('setup',[]): n.step(action)
        fixture=n.snapshot();actual=[];projected=[];last=None
        for action in case['actions']:
            last=n.step(action);actual.extend(last['transitions']);projected.extend(flat_edges(last))
            for k,v in action.get('expect',{}).items():
                if k=='accepted': assert last['accepted']==v,(case['id'],k)
                else: assert n.snapshot()[k]==v,(case['id'],k,n.snapshot())
        assert actual==case['transitions'],(case['id'],actual,case['transitions'])
        for k,v in case['expected'].items():
            val=last['accepted'] if k=='accepted' else n.snapshot()[k]
            assert val==v,(case['id'],k,val,v)
        covered.update(actual)
        if case.get('basis'):
            assert all(e in edges for e in projected)
            vector=Counter(projected);vectors.append([vector[e] for e in edges])
        if case['kind']=='Прихований шлях':
            event=case['actions'][0]['event'];state=fixture['phase']
            assert event not in ALLOWED[state] and not last['accepted'];negative_cells.add((state,event))
        expectation='; '.join(f'{k}={v}' for k,v in case['expected'].items())
        rows.append([case['id'],case['name'],case['kind'],case['precondition'],
                     '; '.join(describe(a) for a in case['actions']),expectation,
                     ', '.join(actual) or case.get('target','Відмова без переходу')])
        results.append({'id':case['id'],'kind':'state','ok':True,'transitions':actual,
                        'final':n.snapshot(),'accepted':last['accepted']})
    assert covered==set(transition_ids)
    assert len(vectors)>=6 and rank(vectors)>=6
    assert len(negative_cells)>=4
    scenario_coverage={};all_branches=set()
    for case in data['bpmn_cases']:
        outcome,branches,timers=booking_scenario(case)
        assert outcome==case['expected'],(case['id'],outcome,case['expected'])
        assert set(branches)<=target_branches
        all_branches.update(branches);scenario_coverage[case['id']]=sorted(set(branches))
        rows.append([case['id'],case['name'],'Сценарний BPMN',case['given'],case['when'],
                     case['then'],', '.join(sorted(set(branches)))])
        results.append({'id':case['id'],'kind':'bpmn','ok':True,'outcome':outcome,
                        'gateway_flows':branches,'timer_paths':timers})
    assert all_branches==target_branches,(target_branches-all_branches)
    def write_csv(name,header,body):
        with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter=';');writer.writerow(header);writer.writerows(body)
    write_csv('lab10_test_cases.csv',['ID','Назва','Вид','Передумова','Кроки (події)',
        'Очікуваний результат','Що покриває'],rows)
    state_results=[r for r in results if r['kind']=='state']
    write_csv('lab10_transition_coverage.csv',['Тест-кейс']+transition_ids,
              [[r['id']]+[int(t in r['transitions']) for t in transition_ids] for r in state_results])
    branch_ids=sorted(target_branches)
    write_csv('lab10_gateway_coverage.csv',['Сценарій']+branch_ids,
              [[id_]+[int(b in covered_) for b in branch_ids] for id_,covered_ in scenario_coverage.items()])
    cell_count=len(STATES)*len(EVENTS);allowed_cells=sum(len(v) for v in ALLOWED.values())
    report={'test_cases':len(rows),'state_cases':len(state_results),'bpmn_cases':len(scenario_coverage),
            'passed_model_replays':len(results),'transitions':len(covered),
            'basis_sequences':len(vectors),'basis_rank':rank(vectors),'basis_required':6,
            'negative_cells_tested':len(negative_cells),'state_event_cells':cell_count,
            'hidden_cells':cell_count-allowed_cells,'pools':len(pool_of)-len(owner),
            'lanes':len(root.findall('.//{'+B+'}lane')),'tasks':task_count,
            'task_types':{k:v for k,v in types.items() if k.endswith('Task')},
            'xor_gateways':len(xor),'xor_outgoing_covered':len(all_branches),
            'xor_outgoing_total':len(target_branches),'message_flows':len(messages),
            'timer_definitions':len(root.findall('.//{'+B+'}timerEventDefinition')),
            'diagram_shapes':len(diagram_shapes),'diagram_edges':len(root.findall('.//{'+DI+'}BPMNEdge')),
            'results':results,'scope':'Reference-model replay and document checks; not production application execution.'}
    assert report['pools']==4 and report['lanes']==2
    if args.xsd:
        from lxml import etree
        schema=etree.XMLSchema(etree.parse(str(args.xsd)))
        schema.assertValid(etree.parse(str(ROOT/'lab10_reservation_process.bpmn')))
        report['official_bpmn_xsd']='PASS'
    if args.plantuml:
        with tempfile.TemporaryDirectory(prefix='lab10_uml_',dir=ROOT.parent) as temp:
            proc=subprocess.run(['java',f'-Djava.io.tmpdir={temp}','-Djava.awt.headless=true',
                '-jar',str(args.plantuml.resolve()),'-charset','UTF-8','-failfast2','-tsvg',
                '-o',temp,str(ROOT/'lab10_notification_state.puml')],
                capture_output=True,text=True,timeout=90)
            if proc.returncode: raise SystemExit(proc.stdout+proc.stderr)
            images=list(Path(temp).glob('*.svg'));assert len(images)==1
            assert 'Syntax Error' not in images[0].read_text()
            report['plantuml']='PASS'
    (ROOT/'lab10_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False,indent=2))


if __name__=='__main__': main()
