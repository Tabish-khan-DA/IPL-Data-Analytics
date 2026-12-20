import hashlib,json,zipfile
from pathlib import Path

def inspect_archive(archive_path):
    result={}
    with zipfile.ZipFile(archive_path) as z:
        for name in sorted(n for n in z.namelist() if n.lower().endswith('.json')):
            raw=z.read(name); payload=json.loads(raw.decode('utf-8-sig'))
            if isinstance(payload,dict) and isinstance(payload.get('info'),dict):
                result[Path(name).stem]={'name':name,'sha256':hashlib.sha256(raw).hexdigest(),'payload':payload}
    return result
