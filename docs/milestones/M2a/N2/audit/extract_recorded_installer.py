import ast,hashlib,json,re
from pathlib import Path
root=Path('/Users/cam/Documents/Codex/2026-10-18/task-2')
source=root/'probe-arm64-m2a-n1-v3/evidence/qemu.log';raw=source.read_bytes()
text=raw.decode('ascii').replace('\r','')
text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',text)
text=''.join(c for c in text if c in '\n\t' or 32<=ord(c)<127)
# The failed historical attempt had one unanswered repeated Install prompt.
# Retain this explicit normalization rather than claiming it was driver behavior.
duplicate='(I)nstall, (U)pgrade, (A)utoinstall or (S)hell? \n'
assert text.count(duplicate)==1
text=text.replace(duplicate,'',1)
tree=ast.parse((root/'n1-fix-candidate/tools/native_fixture/serial_driver.py').read_text())
node=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='s' for t in n.targets))
prompts=[ast.literal_eval(n.elts[0]) for n in node.value.elts[:22]]+['vectivium-n1# ']
frames=[];offset=0
for prompt in prompts:
    end=text.index(prompt,offset)+len(prompt)
    frames.append(text[offset:end]);offset=end
result={'source_console_sha256':hashlib.sha256(raw).hexdigest(),'source':'historical N1/evidence/qemu.log',
        'method':'Actual retained console sliced at first 23 observed prompts; CR/ANSI/control normalization; remove exactly one unanswered duplicate Install prompt; prior answer echoes remain in next frame',
        'frames':frames}
p=root/'n1-fix-candidate/tests/native_fixture/recorded-installer.json';p.write_text(json.dumps(result,indent=2)+'\n')
