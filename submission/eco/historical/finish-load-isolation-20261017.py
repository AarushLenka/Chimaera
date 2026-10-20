import datetime
import json
from pathlib import Path
import sys
root=Path('/home/aarushlenka/GitRepos/Chimaera')
tag=sys.argv[3] if len(sys.argv)>3 else 'cmos5l-load-isolation-decap-slots-20261017'
now=datetime.datetime.now().astimezone().isoformat()
result={'finished_at':now,'flow_exit_code':int(sys.argv[1]),'precheck_exit_code':int(sys.argv[2])}
result['precheck_ran']=(root/'runs'/tag/'precheck-work/PROVENANCE.json').is_file()
(root/'.local-cmos5l'/f'{tag}.exit').write_text(sys.argv[1]+'\n')
(root/'.local-cmos5l'/f'{tag}.finished-at').write_text(now+'\n')
(root/'runs'/tag/'COMPLETION.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result),flush=True)
