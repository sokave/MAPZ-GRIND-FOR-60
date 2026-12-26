"""Create a local Compose secret once, without printing it."""
from pathlib import Path
import os,secrets
p=Path(__file__).resolve().parents[1]/'.env'
if not p.exists():
    p.write_text('DB_PASSWORD='+secrets.token_hex(24)+'\n',encoding='utf-8')
    os.chmod(p,0o600)
    print('Local .env prepared. Secret is not displayed.')
else:
    print('Existing .env retained.')
