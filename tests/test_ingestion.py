import json,zipfile
from src.ingestion.detect_updates import inspect_archive

def test_archive_inspection(tmp_path):
 p=tmp_path/'test.zip'; payload={'info':{'teams':['A','B']},'innings':[]}
 with zipfile.ZipFile(p,'w') as z: z.writestr('12345.json',json.dumps(payload))
 result=inspect_archive(p); assert list(result)==['12345']; assert len(result['12345']['sha256'])==64
