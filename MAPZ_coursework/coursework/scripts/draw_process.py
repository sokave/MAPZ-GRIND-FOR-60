"""Re-export the source BPMN with bpmn.io's bpmn-to-image CLI and validate the diagram."""
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
import argparse
import re
import shutil
import subprocess
import tempfile

cw = Path(__file__).resolve().parents[1]
MODEL = cw / 'models/lab10_reservation_process.bpmn'
SVG = cw / 'build/process.svg'


def compact(text):
    return re.sub(r'\s+', '', text)


def validate(model, image):
    xml = ET.parse(model).getroot()
    svg = ET.parse(image).getroot()
    if svg.tag != '{http://www.w3.org/2000/svg}svg':
        raise ValueError('Expected SVG')
    plane = xml.find('.//{*}BPMNPlane')
    source_ids = {e.attrib['bpmnElement'] for e in plane if e.get('bpmnElement')}
    ids = {e.get('data-element-id') for e in svg.iter() if e.get('data-element-id')}
    if ids and source_ids - ids:
        raise ValueError('Diagram elements missing in export: ' + str(sorted(source_ids - ids)))
    names = Counter(compact(o.get('name')) for o in xml.iter()
                    if (o.get('id') in source_ids or o.tag.endswith('}message')) and o.get('name'))
    labels = Counter(compact(''.join(t.itertext())) for t in svg.findall('.//{*}text'))
    if names - labels:
        raise ValueError('Missing labels: ' + str(names - labels))
    return len(source_ids), sum(names.values())


def export(model=MODEL, output=SVG):
    cli = shutil.which('bpmn-to-image')
    if not cli:
        raise SystemExit('Install bpmn-to-image or export the model as coursework/build/process.svg using bpmn.io.')
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / model.name
        shutil.copyfile(model, source)
        subprocess.run([cli, '--no-title', source.name + ':process.svg'], cwd=work, check=True)
        result = Path(work) / 'process.svg'
        n, m = validate(model, result)
        shutil.copyfile(result, output)
    print(f'BPMN export: {n} elements and {m} labels. {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check a saved export, without launching the converter.')
    args = parser.parse_args()
    if args.check:
        n, m = validate(MODEL, SVG)
        print(f'PASS BPMN: {n} elements, {m} labels')
    else:
        export()
