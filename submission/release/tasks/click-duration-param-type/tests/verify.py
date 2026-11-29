import json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'/tests')
from pytest_score import score_reports
logs=Path('/logs/verifier')
logs.mkdir(parents=True,exist_ok=True)
reward=logs/'reward.txt'
reward.unlink(missing_ok=True)
inventory=json.loads(Path('/tests/inventory.json').read_text())
reports={}
for phase in ('regression','requirements'):
    output=logs/(phase+'.json')
    command=[sys.executable,'-I','/tests/pytest_driver.py','--installed','--repo','/app','--report',str(output)]
    command += ['--discover','tests'] if phase=='regression' else ['--file','/tests/feature_checks.py']
    result=subprocess.run(command,cwd='/app',timeout=120)
    if result.returncode not in (0,1):
        raise RuntimeError('test process did not complete normally')
    reports[phase]=json.loads(output.read_text())
value=score_reports(reports['regression'],reports['requirements'],inventory)
reward.write_text(str(value)+'\n')
