from pathlib import Path
import re
cw=Path(__file__).resolve().parents[1]
report=cw/'coursework_report.md'
m=cw/'models'
(m/'lab10_states_numbered.puml').write_bytes((m/'lab05_notification_state.puml').read_bytes())
def replace(match):
    p=m/match.group(2)
    return match.group(1)+p.read_text(encoding='utf-8').rstrip()+'\n```'
source,count=re.subn(r'(<!-- source: models/([\w]+\.puml) -->\n```plantuml\n).*?\n```',replace,report.read_text(encoding='utf-8'),flags=re.S)
if count!=len(list(m.glob('*.puml')))-1:raise ValueError('Check model references before synchronization')
report.write_text(source,encoding='utf-8')
print('Updated',count,'diagrams and state alias')
