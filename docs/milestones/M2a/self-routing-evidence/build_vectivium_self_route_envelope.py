"""Prepare, never execute, a one-worker deny-network portable Go envelope."""
from pathlib import Path

base = Path(__file__).resolve().parent
source = (base / 'verify_bootweave_verifier_material.py').read_text()
source = source.replace("import signal\n", "import signal\nimport shutil\n")
source = source.replace("SOURCE = BASE / 'bootweave-verifier-material'", "SOURCE = BASE / 'vectivium-self-routing'\nMODE = sys.argv[1]\nassert MODE in ('red', 'green')")
source = source.replace("JOB = BASE / 'bootweave-verifier-material-check'", "JOB = BASE / ('vectivium-self-routing-' + MODE)")
source = source.replace("    resource.setrlimit(resource.RLIMIT_FSIZE, (134217728, 134217728))", "    resource.setrlimit(resource.RLIMIT_FSIZE, (67108864, 67108864))")
setup = """
GO = Path('/opt/homebrew/Cellar/go/1.27.0/libexec/bin/go')
FROZEN = JOB / 'frozen'
assert all(not p.is_symlink() for p in SOURCE.rglob('*') if '.git' not in p.relative_to(SOURCE).parts)
shutil.copytree(SOURCE, FROZEN, ignore=shutil.ignore_patterns('.git', '.tools', '__pycache__'))
assert sum(p.stat().st_size for p in FROZEN.rglob('*') if p.is_file()) < 20*1024*1024
for name in ('cache', 'gopath', 'output'):
    (JOB / 'tmp' / name).mkdir(mode=0o700)
ENV.update(PATH=str(GO.parent)+':/usr/bin:/bin', GOROOT=str(GO.parent.parent),
           GOCACHE=str(JOB/'tmp/cache'), GOPATH=str(JOB/'tmp/gopath'),
           GOTOOLCHAIN='local', GOPROXY='off', GOSUMDB='off', GOENV='off', GOWORK='off',
           CGO_ENABLED='0', GOMAXPROCS='1')
outside = JOB / 'outside-canary'
outside.write_text('synthetic forbidden value\\n')
canary = JOB / 'boundary_canary.go'
worker = JOB / 'worker.sh'
profile = JOB / 'profile.sb'
substitutions = {'@GO@':str(GO), '@GOFMT@':str(GO.parent/'gofmt'), '@JOB@':str(JOB),
                 '@OUTSIDE@':str(outside), '@FROZEN@':str(FROZEN), '@WORKER@':str(worker), '@CANARY@':str(canary)}
for target, template in [(canary,'vectivium-self-route-canary.go.in'), (worker,'vectivium-self-route-worker.sh.in'), (profile,'vectivium-self-route-profile.sb.in')]:
    value = (BASE/template).read_text()
    for old,new in substitutions.items(): value = value.replace(old,new)
    assert '@' not in value
    target.write_text(value)
COMMAND = ['/usr/bin/sandbox-exec', '-f', str(profile), '/bin/sh', str(worker), MODE]
def frozen_snapshot():
    return {str(p.relative_to(FROZEN)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in FROZEN.rglob('*') if p.is_file()}
frozen_before = frozen_snapshot()
"""
source = source.replace("\n\nassert signal.getsignal(signal.SIGCHLD)", setup + "\n\nassert signal.getsignal(signal.SIGCHLD)")
source = source.replace("'command': ['make', 'verify']", "'command': COMMAND, 'mode': MODE, 'frozen_before': frozen_before, 'profile_sha256': hashlib.sha256(profile.read_bytes()).hexdigest(), 'go_sha256': hashlib.sha256(GO.read_bytes()).hexdigest(), 'worker_sha256': hashlib.sha256(worker.read_bytes()).hexdigest(), 'environment': ENV")
source = source.replace("subprocess.Popen(['make', 'verify'], cwd=SOURCE", "subprocess.Popen(COMMAND, cwd=FROZEN")
source = source.replace("for root in (JOB / 'tmp', (SOURCE / '.tools').resolve()):", "for root in (JOB / 'tmp', JOB / 'home'):")
source = source.replace("start = time.monotonic()", "assert record['source_before'] == frozen_before\nstart = time.monotonic()", 1)
source = source.replace("record['source_unchanged'] =", "record['frozen_after'] = frozen_snapshot()\n    record['frozen_unchanged'] = record['frozen_before'] == record['frozen_after']\n    record['outside_canary_unchanged'] = outside.read_text() == 'synthetic forbidden value\\n'\n    record['worker_output_hashes'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (JOB/'tmp/output').iterdir() if p.is_file()}\n    record['source_unchanged'] =")
source = source.replace("if k not in ('source_before', 'source_after')", "if k not in ('source_before', 'source_after', 'frozen_before', 'frozen_after')")
source = source.replace("and record['source_unchanged'] else 1", "and record['source_unchanged'] and record['frozen_unchanged'] and record['outside_canary_unchanged'] else 1")
out = base / 'verify_vectivium_self_route.py'
assert not out.exists()
out.write_text(source)
print(out)
