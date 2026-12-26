"""Render local PlantUML, with a writable private Java temporary directory."""
import argparse, tempfile, subprocess, xml.etree.ElementTree as ET
from pathlib import Path
from hashlib import sha256
import json
cw=Path(__file__).resolve().parents[1]
arg=argparse.ArgumentParser()
arg.add_argument('jar',type=Path)
o=arg.parse_args()
jar=o.jar.resolve(strict=True)
svg=cw/'build/diagrams'
svg.mkdir(exist_ok=True,parents=True)
inputs=sorted((cw/'models').glob('*.puml'))
manifest={}
with tempfile.TemporaryDirectory(dir=cw) as working:
    scratch=Path(working)
    java=['java',f'-Djava.io.tmpdir={working}','-Djava.awt.headless=true','-jar',str(jar)]
    version=subprocess.check_output([*java,'-version'],encoding='utf-8').splitlines()[0]
    print(version)
    subprocess.run([*java,'-charset','UTF-8','-tsvg','-nometadata','-o',working,*map(str,inputs)],check=True)
    for f in inputs:
        path=scratch/(f.stem+'.svg')
        tree=ET.parse(path)
        message=' '.join(tree.getroot().itertext()).lower()
        if 'syntax error' in message or 'cannot include' in message or 'welcome to plantuml' in message:
            raise ValueError(f.name)
        manifest[f.name]={'puml':sha256(f.read_bytes()).hexdigest(),'svg':sha256(path.read_bytes()).hexdigest()}
    for path in scratch.glob('*.svg'):
        (svg/path.name).write_bytes(path.read_bytes())
(cw/'evidence/render.json').write_text(json.dumps({'tool':version,'models':manifest},indent=2)+'\n',encoding='utf-8')
print(f'Validated {len(inputs)} PlantUML sources and SVGs')
