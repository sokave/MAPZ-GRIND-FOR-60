"""Recalculate Lab 09 metrics from the supplied model inventory.

Run: python3 lab09_calculate.py
Optional actual PlantUML validation: --plantuml /path/to/plantuml.jar
Only Python's standard library is needed for the calculations.
"""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def components(vertices, edges):
    adjacent = {v: set() for v in vertices}
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    seen = set()
    count = 0
    for v in vertices:
        if v in seen:
            continue
        count += 1
        stack = [v]
        while stack:
            u = stack.pop()
            if u not in seen:
                seen.add(u)
                stack.extend(adjacent[u] - seen)
    return count


def graph_metrics(graph):
    nodes = set(graph['nodes'])
    edges = [tuple(e) for e in graph['edges']]
    assert len(edges) == len(set(edges)), 'Duplicate unlabeled graph edge'
    assert all(a in nodes and b in nodes for a, b in edges)
    out = Counter(a for a, _ in edges)
    p = components(nodes, edges)
    decision_excess = sum(max(out[n] - 1, 0) for n in nodes
                          if n not in graph.get('forks', []))
    return {'N': len(nodes), 'E': len(edges), 'P': p,
            'vg_graph': len(edges) - len(nodes) + 2 * p,
            'd': decision_excess, 'vg_decisions': decision_excess + 1,
            'branching': {n: out[n] for n in sorted(nodes) if out[n] > 1}}


def stability(names, edges):
    names = set(names)
    assert all(a in names and b in names and a != b for a, b in edges)
    incoming = {n: {a for a, b in edges if b == n} for n in names}
    outgoing = {n: {b for a, b in edges if a == n} for n in names}
    degree = {n: len(incoming[n]) for n in names}
    todo = sorted(n for n, d in degree.items() if d == 0)
    order = []
    while todo:
        n = todo.pop(0)
        order.append(n)
        for b in sorted(outgoing[n]):
            degree[b] -= 1
            if degree[b] == 0:
                todo.append(b)
    rows = {}
    values = {}
    for n in sorted(names):
        ca, ce = len(incoming[n]), len(outgoing[n])
        values[n] = Fraction(ce, ca + ce) if ca + ce else Fraction(0)
        rows[n] = {'Ca': ca, 'Ce': ce, 'I': round(float(values[n]), 6),
                   'I_exact': str(values[n]), 'incoming': sorted(incoming[n]),
                   'outgoing': sorted(outgoing[n])}
    violations = [[a, b] for a, b in edges if values[a] < values[b]]
    assert sum(x['Ca'] for x in rows.values()) == len(set(map(tuple, edges)))
    assert sum(x['Ce'] for x in rows.values()) == len(set(map(tuple, edges)))
    return {'modules': rows, 'ADP': len(order) == len(names),
            'topological_order': order, 'SDP_violations': violations,
            'edges': edges}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--plantuml', type=Path)
    args = ap.parse_args()
    data = json.loads((ROOT / 'lab09_metrics_input.json').read_text(encoding='utf-8'))
    classes = data['classes']
    names = set(classes)
    edges = {tuple(sorted(e)) for e in data['associations']}
    dependency_reasons = defaultdict(list)
    for owner, info in classes.items():
        for signature in info['methods']:
            for other in names - {owner}:
                if re.search(r'\b' + re.escape(other) + r'\b', signature):
                    edge = tuple(sorted((owner, other)))
                    edges.add(edge)
                    dependency_reasons[' -- '.join(edge)].append(signature)
    rows = {}
    for name, info in classes.items():
        depth, parent, seen = 0, info.get('parent'), {name}
        while parent:
            assert parent not in seen, 'Inheritance cycle'
            seen.add(parent)
            depth += 1
            parent = classes[parent].get('parent')
        children = [n for n, i in classes.items() if i.get('parent') == name]
        if info.get('kind') == 'interface':
            children = [n for n, i in classes.items() if name in i.get('implements', [])]
        neighbours = sorted({b if a == name else a for a, b in edges if name in (a, b)})
        rows[name] = {'WMC': len(info['methods']), 'DIT': depth,
                      'NOC': len(children), 'CBO': len(neighbours),
                      'neighbours': neighbours}
    assert sum(r['CBO'] for r in rows.values()) == 2 * len(edges)
    assert len(rows) == 12 and sum(r['WMC'] for r in rows.values()) == 29
    # Independent manual checks based on the visible Lab 02 signatures.
    assert rows['Reader'] == {'WMC': 3, 'DIT': 1, 'NOC': 0, 'CBO': 7,
                             'neighbours': sorted(['LibraryCard','Reservation','Loan',
                                                  'Copy','Edition','Librarian','Administrator'])}
    assert rows['Reservation']['CBO'] == 4 and rows['Renewable']['NOC'] == 1
    rfc = {}
    for name, item in data['rfc'].items():
        own, remote = set(item['own_methods']), set(item['remote_methods'])
        rfc[name] = {'M': len(own), 'R': len(remote), 'RFC': len(own) + len(remote),
                     'own_methods': sorted(own), 'remote_methods': sorted(remote)}
    module_source = (ROOT / 'lab09_components.puml').read_text(encoding='utf-8')
    module_names = re.findall(r'^\s*Component\((\w+),', module_source, re.M)
    module_edges = [[a,b] for a,b in re.findall(r'^Rel\((\w+),\s*(\w+),', module_source, re.M)
                    if a in module_names and b in module_names]
    modules = stability(module_names, module_edges)
    before_wmc = sum(r['WMC'] for r in rows.values())
    after_wmc = before_wmc + (rfc['Notification']['M'] - rows['Notification']['WMC']) + (
        rfc['Reservation']['M'] - rows['Reservation']['WMC'])
    result = {'classes': rows, 'class_edges': sorted(edges),
              'signature_dependencies': dict(dependency_reasons),
              'wmc_total': before_wmc, 'cbo_total': 2 * len(edges),
              'rfc': rfc, 'activity': graph_metrics(data['activity']),
              'state': graph_metrics(data['state']), 'stability': modules,
              'refinement': {'Notification_WMC': [2, rfc['Notification']['M']],
                             'Reservation_WMC': [3, rfc['Reservation']['M']],
                             'total_WMC': [before_wmc, after_wmc]}}
    assert result['activity']['vg_graph'] == 9 and result['activity']['vg_decisions'] == 8
    assert result['state']['vg_graph'] == result['state']['vg_decisions'] == 6
    assert modules['ADP'] and not modules['SDP_violations']
    if args.plantuml:
        with tempfile.TemporaryDirectory(prefix='lab09_render_', dir=ROOT.parent) as temp:
            models = [ROOT / f'lab09_{n}.puml' for n in ('context','containers','components')]
            command = ['java', f'-Djava.io.tmpdir={temp}', '-Djava.awt.headless=true',
                       '-jar', str(args.plantuml.resolve()), '-charset', 'UTF-8',
                       '-failfast2', '-tsvg', '-o', temp, *map(str, models)]
            proc = subprocess.run(command, capture_output=True, text=True, timeout=120)
            if proc.returncode:
                raise SystemExit(proc.stdout + proc.stderr)
            svgs = sorted(Path(temp).glob('*.svg'))
            assert len(svgs) == 3
            assert all('Syntax Error' not in p.read_text() for p in svgs)
            # Retain exact render evidence as text; images are only temporary.
            result['plantuml'] = {'rendered_diagrams': 3, 'errors': 0}
    (ROOT / 'lab09_metrics.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'classes': len(rows), 'WMC_total': before_wmc, 'CBO_total': 2 * len(edges),
                      'RFC': {n:r['RFC'] for n,r in rfc.items()},
                      'activity':result['activity'], 'state':result['state'],
                      'modules': len(module_names), 'module_edges':len(module_edges),
                      'ADP':modules['ADP'],'SDP_violations':modules['SDP_violations'],
                      'refinement':result['refinement'],
                      'plantuml': result.get('plantuml')},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
