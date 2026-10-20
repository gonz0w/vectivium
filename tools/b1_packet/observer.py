"""Independent finite B1 observer. Read-only effects; receipts never grant authority."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shutil
import stat
import struct
import tempfile
import time
import zlib

import common
import media
import runtime
from handles import RAW_CAP, parse_fields
from observation import Identity, ObservationLedger


PS = ['/bin/ps', '-ww', '-axo', 'pid=,lstart=,pgid=,rss=,stat=,command=']
ACTIONS = ('prepare', 'run', 'finish')
GLOBAL_RAW_CAP = 33554432


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def environment_hash(env):
    return digest(json.dumps(env, sort_keys=True, separators=(',', ':')).encode())


def action_argv(spec, action, key='commands'):
    require(action in ACTIONS, 'Unknown coordinator action')
    value = spec[key]
    argv = value[action] if isinstance(value, dict) else value[ACTIONS.index(action)]
    require(isinstance(argv, list) and argv and all(type(x) is str and x for x in argv),
            'Malformed frozen argv')
    return argv


def command_matches(row, argv):
    # Framework Python is the one retained alternate ps rendering, never a shell parse.
    framework = str(Path(argv[0]).parent.parent / 'Resources/Python.app/Contents/MacOS/Python')
    return row['full_ps_command'] in (' '.join(argv), ' '.join([framework, *argv[1:]]))


def checked_query(ctx, argv, timeout=5, stdout_cap=1048576, retain_raw=True):
    raw, receipt = runtime.query(ctx, argv, timeout=timeout, stdout_cap=stdout_cap,
                                 stderr_cap=65536, retain_raw=retain_raw)
    require(receipt['complete'] and not receipt['timeout'] and receipt['exit_code'] == 0
            and receipt['stderr_bytes'] == 0, 'Read-only producer failed/incomplete')
    require(receipt['stdout_bytes'] == len(raw) and receipt['stdout_sha256'] == digest(raw),
            'Read-only producer byte binding')
    return raw, receipt


def parse_processes(raw):
    require(raw and raw.endswith(b'\n'), 'Incomplete process snapshot')
    result = {}
    for line in raw[:-1].split(b'\n'):
        require(line and all(32 <= byte < 127 for byte in line), 'Nonliteral process row')
        fields = line.decode('ascii').split(None, 9)
        require(len(fields) == 10, 'Malformed process row')
        pid, pgid, rss = int(fields[0]), int(fields[6]), int(fields[7])
        require(pid > 0 and pgid > 0 and rss >= 0 and pid not in result,
                'Ambiguous process snapshot')
        result[pid] = dict(pid=pid, birth=' '.join(fields[1:6]), actual_pgid=pgid,
                           rss_kib=rss, state=fields[8], full_ps_command=fields[9])
    return result


def processes(ctx, retain_raw=False):
    raw, receipt = checked_query(ctx, PS, stdout_cap=4194304, retain_raw=retain_raw)
    return parse_processes(raw), receipt


def identity_dict(identity):
    return dict(pid=identity.pid, birth=identity.birth, actual_pgid=identity.pgid)


class ProcessLedger:
    """Use the canonical triple ledger; aliases never create a live incarnation."""
    def __init__(self):
        self.policy = ObservationLedger()
        self.roles = set()
        self.pending = {}
        self.known = {}
        self.coordinators = {}
        self.sample_started = None
        self.declared_at = {}

    def declare(self, role, pid, birth=None, pgid=None):
        self.policy.declare(role, pid, birth, pgid)
        self.roles.add(role)
        self.declared_at.setdefault(role, time.time())

    def ingest(self, name, record, source_sha, rows):
        require(isinstance(record, dict), 'Malformed atomic process record')
        for field, pid in record.items():
            if field != 'pid' and not field.endswith('_pid'):
                continue
            require(type(pid) is int and pid > 0, 'Malformed declared PID')
            birth = record.get('birth' if field == 'pid' else field[:-3] + 'birth')
            require(birth is None or type(birth) is str and birth.strip(), 'Malformed declared birth')
            role = name + ':' + field
            pgid = record.get('pgid') if field in ('pid', 'owner_pid') else None
            if birth is not None and pgid is None:
                prior = [i for i in self.policy.explicit if i.pid == pid and i.birth == birth]
                row = rows.get(pid)
                if len(prior) == 1:
                    pgid = prior[0].pgid
                elif row is not None and row['birth'] == birth:
                    pgid = row['actual_pgid']  # actual complete ps producer, not PID inference
                else:
                    old = self.pending.get(role)
                    require(old is None or (old['pid'], old['birth']) == (pid, birth),
                            'Pending role rebound to a different incarnation')
                    self.pending[role] = dict(pid=pid, birth=birth, source_sha256=source_sha,
                                             first_read_unix=(old or {}).get('first_read_unix', time.time()))
                    continue
            if role in self.pending:
                del self.pending[role]
            self.declare(role, pid, birth, pgid)

    def observe(self, rows):
        self.policy.observe([dict(pid=r['pid'], birth=r['birth'], pgid=r['actual_pgid'])
                             for r in rows.values()])
        for role in self.roles:
            status = self.policy.role(role)
            identity = status['identity']
            if status['positively_observed']:
                row = rows.get(identity.pid)
                old = self.known.get(identity)
                if row is not None and (row['birth'], row['actual_pgid']) == (identity.birth, identity.pgid):
                    self.known[identity] = {**row, 'kind': ('external-role' if role.startswith('external:')
                                                          else 'job-producer'),
                                            'first_observed_unix': (old or {}).get('first_observed_unix', time.time()),
                                            'last_observed_unix': time.time()}

    def snapshot(self, rows):
        roles, errors, reused, awaiting = {}, [], [], []
        for role in sorted(self.roles):
            item = self.policy.role(role)
            roles[role] = dict(identity=None if item['identity'] is None else identity_dict(item['identity']),
                               positively_observed=item['positively_observed'], uncertainty=item['uncertainty'])
            if item['uncertainty']:
                if self.sample_started is not None and self.sample_started < self.declared_at[role]:
                    awaiting.append(role)
                else:
                    errors.append(role + ':' + item['uncertainty'])
            elif item['identity'] is not None:
                identity, current = item['identity'], rows.get(item['identity'].pid)
                if current is not None and current['birth'] == identity.birth:
                    if current['actual_pgid'] != identity.pgid:
                        errors.append(role + ':actual-group-changed')
                elif current is not None:
                    reused.append(dict(original=identity_dict(identity), current=dict(current),
                                       observer_signal_authority=False))
        for role in sorted(self.pending):
            if self.sample_started is not None and self.sample_started < self.pending[role]['first_read_unix']:
                awaiting.append(role)
            else:
                errors.append(role + ':explicit-incarnation-not-observed')
        known = [dict(value) for _, value in sorted(self.known.items(),
                 key=lambda pair: (pair[0].pid, pair[0].birth, pair[0].pgid))]
        groups = {str(i.pgid): [dict(r) for r in rows.values() if r['actual_pgid'] == i.pgid]
                  for i in self.known}
        return dict(roles=roles, pending=dict(self.pending), observed_owned_identities=known,
                    actual_group_memberships=groups, errors=errors,
                    reused_pid_witnesses=reused,
                    awaiting_next_complete_snapshot=awaiting,
                    identity_ledger_complete=not errors and not awaiting,
                    observation_grants_signal_rights=False)

    def coordinator(self, action, gate):
        """Only a separately witnessed fixed action may version mutable state ownership."""
        require(action in ACTIONS, 'Coordinator action')
        self.declare('coordinator:' + action, gate['pid'], gate['birth'], gate['actual_pgid'])
        key = (gate['pid'], gate['birth'])
        require(key not in self.coordinators or self.coordinators[key] == action,
                'Coordinator incarnation cannot change action')
        self.coordinators[key] = action


def receipt(ctx, phase, commands=None):
    return dict(phase=phase, packet_manifest_sha256=ctx.digest,
                source_commit=ctx.manifest['source_commit'], source_tree=ctx.manifest['source_tree'],
                human_approval_sha256=ctx.approval_sha, finished_unix=time.time(),
                finished_monotonic=time.monotonic(), commands=commands or [], errors=[],
                conclusion={'pass_admission': False}, no_observer_signals_or_delete=True)


def check_window(ctx, recovery=False):
    approval = common.read_json(ctx.approval_path)
    require(common.sha_file(ctx.approval_path) == ctx.approval_sha, 'Approval changed')
    require(common.sha_file(ctx.packet / 'MANIFEST.json') == ctx.digest, 'Packet manifest changed')
    require(approval['approved'] is True and approval['single_use'] is True
            and type(approval['attempts_authorized']) is int and approval['attempts_authorized'] == 1,
            'Fresh single-attempt authority required')
    start, end = approval['approved_at_unix'], approval['launch_not_after_unix']
    require(type(start) in (int, float) and type(end) in (int, float)
            and 0 <= start <= time.time() and 0 < end - start <= 604800
            and (recovery or time.time() < end),
            'Approval launch window')
    require(approval['packet_manifest_sha256'] == ctx.digest
            and approval['source_commit'] == ctx.manifest['source_commit']
            and approval['source_tree'] == ctx.manifest['source_tree']
            and approval['job_path'] == str(ctx.job), 'Approval identity mismatch')
    if recovery:
        state = common.read_json(ctx.job / 'state.json')
        require(state['packet_manifest_sha256'] == ctx.digest
                and time.time() < state['deadline_unix']
                and time.monotonic() < state['deadline_monotonic'], 'Original recovery deadline')


def verify_source_tools(ctx):
    """Independent actual reads; no acquisition or invocation of product code."""
    check_window(ctx)
    commands = []
    source = ctx.manifest['source_clone']
    for field, expected in (('HEAD', ctx.manifest['source_commit']),
                            ('HEAD^{tree}', ctx.manifest['source_tree'])):
        raw, command = checked_query(ctx, ['/usr/bin/git', '--no-optional-locks', '-C', source,
                                            'rev-parse', field])
        require(raw.decode('ascii').strip() == expected, 'Canonical source identity')
        commands.append(command)
    raw, command = checked_query(ctx, ['/usr/bin/git', '--no-optional-locks', '-C', source,
                                        'status', '--porcelain=v1'])
    require(not raw, 'Canonical source dirty')
    commands.append(command)
    for item in ctx.manifest['files']:
        relative = Path(item['path'])
        require(not relative.is_absolute() and '..' not in relative.parts, 'Packet inventory path')
        path = ctx.packet / relative
        require(path.stat().st_size == item['bytes'] and common.sha_file(path) == item['sha256'],
                'Packet file drift')
    pins = common.read_json(ctx.packet / 'inputs.json')
    tools = list(pins['tools'].values())
    tools += [common.read_json(ctx.packet / 'verification.json')['existing_host_primitive']]
    tools += common.read_json(ctx.packet / 'observer/TOOLS.json')['tools']
    for item in tools:
        require(common.sha_file(Path(item.get('path', item.get('source')))) == item['sha256'],
                'Pinned tool drift')
    return commands, len(tools)


def capacity(ctx):
    raw, cpu_command = checked_query(ctx, ['/usr/sbin/sysctl', '-n', 'hw.ncpu'])
    cpus = int(raw)
    raw, memory_command = checked_query(ctx, ['/usr/bin/vm_stat'])
    text = raw.decode('ascii')
    page = int(re.search(r'page size of (\d+) bytes', text)[1])
    counts = {key: int(value) for key, value in re.findall(r'^([^:]+):\s+(\d+)\.', text, re.M)}
    keys = ('Pages free', 'Pages inactive', 'Pages speculative')
    require(all(key in counts for key in keys), 'Incomplete memory producer')
    result = dict(cpus=cpus, load=list(os.getloadavg()),
                  available_bytes=page * sum(counts[key] for key in keys),
                  disk_free=shutil.disk_usage(ctx.base).free, observed_at_unix=time.time())
    require(cpus >= 4 and result['load'][0] < cpus - 2 and result['available_bytes'] >= 8 * 1024**3
            and result['disk_free'] >= 12 * 1024**3, 'Insufficient foreground capacity')
    return result, [cpu_command, memory_command]


def observe_handles(ctx, before, after=None):
    raw, command = runtime.query(ctx, ['/usr/sbin/lsof', '-nP', '-F', 'pftDin'],
                                 timeout=5, stdout_cap=33554432, stderr_cap=65536, retain_raw=False)
    require(command['complete'] and not command['timeout'], 'Incomplete handle producer')
    require(command['stdout_bytes'] == len(raw) and command['stdout_sha256'] == digest(raw),
            'Handle producer byte binding')
    require(command['exit_code'] == 0 and command['stderr_bytes'] == 0
            and command['stderr_sha256'] == digest(b''), 'Failed typed handle observation')
    if after is None:
        after, process_command = processes(ctx)
    else:
        process_command = None
    policy = global_handles(raw, command, before, after, ctx.job)
    return policy, process_command


def global_handles(raw, command, before, after, job):
    """Finite global adapter: canonical field grammar, bounded lossless raw bytes.

    The unchanged canonical parser's 256KiB bound applies to each process block.
    Global fields historically exceeded 2.9MiB; compressing their exact bytes
    preserves the witness within the existing observer quota without retaining
    every unrelated descriptor as an expanded JSON object.
    """
    require(type(raw) is bytes and len(raw) <= GLOBAL_RAW_CAP and (not raw or raw.endswith(b'\n')),
            'Incomplete/oversized global handle stream')
    compressed = zlib.compress(raw, 6)
    require(len(compressed) <= 786432, 'Lossless global handle witness budget')
    policy = dict(argv=command['argv'], exit_code=command['exit_code'], stdout_bytes=len(raw),
        stdout_sha256=digest(raw), stderr_bytes=0, stderr_sha256=digest(b''),
        stdout_zlib_base64=base64.b64encode(compressed).decode('ascii'), raw_encoding='zlib+base64',
        compressed_stdout_bytes=len(compressed), compressed_stdout_sha256=digest(compressed),
        raw_complete=True, selector_scope='available-reported-global-fields',
        available_no_match=False, global_coverage_claimed=False,
        historical_object_custody_claimed=False, command=command,
        descriptors=[], matching_disposable_handles=[], unnamed_or_incomplete_descriptors=0,
        descriptor_count=0, process_block_count=0, matching_disposable_handle_count=0,
        missing_name_count=0, missing_type_count=0, missing_filesystem_identity_count=0,
        uncertain_process_incarnation_count=0, retained_examples_per_class=16)
    roots = [str(job / name) for name in ('inputs', 'work', 'run')]
    seen, chunk = set(), bytearray()

    def consume():
        fields = parse_fields(bytes(chunk))  # Unchanged strict pure policy, no native import.
        pid = int(bytes(chunk).split(b'\n', 1)[0][1:])
        require(pid > 0 and pid not in seen, 'Duplicate global handle process block')
        seen.add(pid); policy['process_block_count'] += 1
        for descriptor in fields:
            pid = descriptor['pid']
            identities = []
            for rows in (before, after):
                item = rows.get(pid)
                identities.append(None if item is None else dict(pid=pid, birth=item['birth'],
                                                                 pgid=item['actual_pgid']))
            old, new = identities
            descriptor.update(process_before=old, process_after=new,
                              same_process_incarnation=old is not None and old == new,
                              filesystem_identity_fields_present=bool(
                                  descriptor.get('t') in ('REG', 'DIR', 'VREG', 'VDIR')
                                  and descriptor.get('D') and descriptor.get('i') and descriptor.get('n')))
            incomplete = (not descriptor['same_process_incarnation']
                          or not descriptor['filesystem_identity_fields_present'])
            name = descriptor.get('n', '').removesuffix(' (deleted)')
            matching = any(name == root or name.startswith(root + '/') for root in roots)
            policy['descriptor_count'] += 1
            policy['unnamed_or_incomplete_descriptors'] += int(incomplete)
            policy['missing_name_count'] += int(not descriptor.get('n'))
            policy['missing_type_count'] += int(not descriptor.get('t'))
            policy['missing_filesystem_identity_count'] += int(
                not descriptor['filesystem_identity_fields_present'])
            policy['uncertain_process_incarnation_count'] += int(not descriptor['same_process_incarnation'])
            if incomplete and len(policy['descriptors']) < 16:
                policy['descriptors'].append(descriptor)
            if matching:
                policy['matching_disposable_handle_count'] += 1
                if len(policy['matching_disposable_handles']) < 16:
                    policy['matching_disposable_handles'].append(descriptor)

    for line in raw.splitlines(keepends=True):
        if line.startswith(b'p') and chunk:
            consume(); chunk.clear()
        chunk.extend(line)
        require(len(chunk) <= RAW_CAP, 'Global process field block exceeds pure parser bound')
    if chunk:
        consume()
    policy['visibility_uncertain'] = bool(policy['unnamed_or_incomplete_descriptors'])
    require(len(json.dumps(policy, sort_keys=True).encode()) <= 1572864,
            'Complete typed handle receipt budget')
    return policy


def decode_global_raw(value):
    """Independent lossless witness reader with a hard output bound and exact EOF."""
    require(value['raw_complete'] is True and value['raw_encoding'] == 'zlib+base64'
            and type(value['stdout_bytes']) is int and 0 <= value['stdout_bytes'] <= GLOBAL_RAW_CAP
            and type(value['stdout_zlib_base64']) is str
            and len(value['stdout_zlib_base64']) <= 1048576, 'Global raw witness header/bound')
    compressed = base64.b64decode(value['stdout_zlib_base64'], validate=True)
    require(len(compressed) <= 786432 and len(compressed) == value['compressed_stdout_bytes']
            and digest(compressed) == value['compressed_stdout_sha256'], 'Compressed witness binding')
    reader = zlib.decompressobj()
    raw = reader.decompress(compressed, GLOBAL_RAW_CAP + 1)
    require(len(raw) <= GLOBAL_RAW_CAP and len(raw) == value['stdout_bytes']
            and reader.eof and not reader.unused_data and not reader.unconsumed_tail
            and digest(raw) == value['stdout_sha256'], 'Incomplete/trailing/oversized global witness')
    return raw


def baseline(ctx):
    require(not ctx.job.exists() and not ctx.job.is_symlink(), 'Fresh job already exists')
    commands, count = verify_source_tools(ctx)
    rows, command = processes(ctx); commands.append(command)
    require(os.getpid() in rows, 'Observer identity not positively observed')
    handles, after = observe_handles(ctx, rows)
    require(not handles['matching_disposable_handles'], 'Reported disposable handle before prepare')
    commands.extend([handles['command'], after])
    if handles['visibility_uncertain']:
        blocked = receipt(ctx, 'baseline', commands)
        blocked.update(observer_identity=rows[os.getpid()], handle_observation=handles,
            admission_pass=False, errors=['Required terminal handle visibility already uncertain'],
            conclusion={'pass_admission': False, 'global_handle_absence_claimed': False,
                        'native_attempt_not_started': True})
        common.put_receipt(ctx, 'baseline.json', blocked)
        raise ValueError('Required terminal handle visibility already uncertain; admission withheld')
    limits, extra = capacity(ctx); commands.extend(extra)
    result = receipt(ctx, 'baseline', commands)
    result.update(observer_identity=rows[os.getpid()], approval_fresh_unused=True,
                  job_previously_absent=True, source_clean_exact=True, all_tools_rehashed=count,
                  capacity=limits, unrelated_vm_identities=[r for r in rows.values()
                    if 'qemu-system-' in r['full_ps_command'] and str(ctx.job) not in r['full_ps_command']],
                  handle_observation=handles, admission_pass=True,
                  conclusion={'pass_admission': True, 'global_handle_absence_claimed': False})
    heartbeat(ctx, rows)
    common.append_journal(ctx, 'continuous.jsonl', dict(phase='baseline',
        observed_unix=time.time(), process_snapshot_sha256=command['stdout_sha256'],
        observer_identity=rows[os.getpid()]))
    common.put_receipt(ctx, 'baseline.json', result)
    return result


def fresh_admission(ctx, name):
    item = common.read_json(ctx.obs / name)
    require(item['admission_pass'] is True and item['conclusion']['pass_admission'] is True
            and not item['errors'] and item['packet_manifest_sha256'] == ctx.digest
            and item['human_approval_sha256'] == ctx.approval_sha
            and 0 <= time.time() - item['finished_unix'] < 30, 'Admission absent/stale/mismatched')
    return item


def capture_gate(ctx, action, rows, query_receipt):
    """Independently observe the direct gate/controller before the one-byte release."""
    check_window(ctx, recovery=action == 'finish')
    fresh_admission(ctx, {'prepare': 'baseline.json', 'run': 'prelaunch.json', 'finish': 'prefinish.json'}[action])
    spec = common.read_json(ctx.packet / 'COMMANDS.json')
    launch_path = ctx.obs / ('controller-launch-' + action + '.json')
    launch = common.read_json(launch_path)
    require(launch['action'] == action and launch['packet_manifest_sha256'] == ctx.digest
            and launch['human_approval_sha256'] == ctx.approval_sha
            and launch['argv'] == action_argv(spec, action)
            and launch['cwd'] == str(ctx.base) and launch['environment'] == ctx.env
            and launch['exact_environment_sha256'] == environment_hash(ctx.env),
            'Controller launch binding')
    require(0 <= time.time() - launch['started_unix'] < 4.5, 'Coordinator gate deadline')
    gate, controller = rows.get(launch['pid']), rows.get(launch['controller_pid'])
    require(gate is not None and controller is not None and gate['pid'] != controller['pid'],
            'Gate/controller not positively present in one complete snapshot')
    require(gate['actual_pgid'] == gate['pid'] and controller['actual_pgid'] == controller['pid']
            and not gate['state'].startswith(('Z', 'T'))
            and not controller['state'].startswith(('Z', 'T'))
            and command_matches(gate, action_argv(spec, action))
            and command_matches(controller, action_argv(spec, action, 'controller_argv')),
            'Gate/controller actual identity or argv mismatch')
    require(launch['started_unix'] <= query_receipt['finished_unix'] <= time.time(),
            'Process snapshot predates controller launch')
    result = receipt(ctx, action + '-gate', [query_receipt])
    result.update(action=action, pid=gate['pid'], birth=gate['birth'], actual_pgid=gate['actual_pgid'],
                  full_ps_command=gate['full_ps_command'], controller_identity=controller,
                  observed_at_unix=time.time(), launch_record_sha256=common.sha_file(launch_path),
                  exact_expected_exec_argv=action_argv(spec, action, 'coordinator_after_gate_argv'),
                  admission_pass=True, conclusion={'pass_admission': True},
                  observation_grants_signal_rights=False)
    common.put_receipt(ctx, action + '-gate.json', result)
    return result


def walk(root):
    inventory, aliases = {}, set()
    for path in [root, *sorted(root.rglob('*'))]:
        require(not any(item.is_symlink() for item in [path, *path.parents]), 'Inventory symlink')
        mode = path.lstat().st_mode
        directory = stat.S_ISDIR(mode)
        name = media.canonical_name('.' if path == root else str(path.relative_to(root)), directory)
        require(name.casefold() not in aliases, 'Inventory alias')
        aliases.add(name.casefold())
        if directory:
            inventory[name] = dict(kind='directory', mode=stat.S_IMODE(mode))
        else:
            require(stat.S_ISREG(mode) and path.lstat().st_nlink == 1, 'Nonregular/linked inventory node')
            before = path.lstat()
            hashed = common.sha_file(path)
            after = path.lstat()
            require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_nlink)
                    == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_nlink),
                    'Inventory file changed')
            inventory[name] = dict(kind='file', mode=stat.S_IMODE(mode),
                                   bytes=before.st_size, sha256=hashed)
    return inventory


def expected_payload(ctx, binary):
    spec = common.read_json(ctx.packet / 'observer/EXPECTED-PAYLOAD.json')
    require(spec['directories'] == ['.', 'packages', 'syspatch', 'syspatch/7.9',
                                    'syspatch/7.9/arm64'] and len(spec['files']) == 61,
            'Fixed B1 payload shape')
    result = {name: dict(kind='directory', mode=0o755) for name in spec['directories']}
    for name, item in spec['files'].items():
        require(media.canonical_name(name) == name and name not in result, 'Payload map alias')
        if name == 'vectivium':
            raw = binary
        elif name == 'binary.sha256':
            raw = (digest(binary) + '\n').encode()
        elif name == 'context.txt':
            raw = (ctx.digest + '\n').encode()
        elif 'packet_source' in item:
            relative = Path(item['packet_source'])
            require(not relative.is_absolute() and '..' not in relative.parts, 'Payload source path')
            raw = common.read_regular(ctx.packet / relative)
        elif 'literal_utf8' in item:
            raw = item['literal_utf8'].encode()
        else:
            result[name] = dict(kind='file', mode=0o644, bytes=item['bytes'], sha256=item['sha256'])
            continue
        require(('bytes' not in item or len(raw) == item['bytes'])
                and ('sha256' not in item or digest(raw) == item['sha256']), 'Frozen payload bytes')
        result[name] = dict(kind='file', mode=0o755 if name == 'vectivium' else 0o644,
                            bytes=len(raw), sha256=digest(raw))
    require(len({name.casefold() for name in result}) == len(result), 'Payload map casefold alias')
    return result


def prelaunch(ctx):
    commands, count = verify_source_tools(ctx)
    state_raw = common.read_regular(ctx.job / 'state.json'); state = json.loads(state_raw)
    require(state['prepared'] is True and state['launched'] is False and state['finished'] is False
            and state['phase'] == 'prepared' and state['packet_manifest_sha256'] == ctx.digest
            and state['source_commit'] == ctx.manifest['source_commit'], 'Prepared state binding')
    require(time.time() < state['deadline_unix'] - 900
            and time.monotonic() < state['deadline_monotonic'] - 900, 'Original work cutoff')
    for path in (ctx.job / 'cancel.json', ctx.job / 'evidence/quarantine.json',
                 ctx.job / 'control/one-guest.lock', ctx.obs / 'admission-revoked.json',
                 ctx.obs / 'observer-failed.json'):
        require(not path.exists() and not path.is_symlink(), 'Cancelled/quarantined/used run')
    rows, command = processes(ctx); commands.append(command)
    guardian = rows.get(state['job_guardian_pid'])
    require(guardian is not None and guardian['birth'] == state['job_guardian_birth']
            and not guardian['state'].startswith(('Z', 'T'))
            and str(ctx.packet / 'executor/host.py') + ' _jobwatch ' + str(ctx.job)
                in guardian['full_ps_command'], 'Job guardian not independently present')
    inventory = walk(ctx.job / 'inputs')
    hashes = {name: item['sha256'] for name, item in inventory.items() if item['kind'] == 'file'}
    require(hashes == state['input_hashes'], 'Actual complete input hashes differ from state')
    binary_path = ctx.job / 'inputs/payload/vectivium'
    binary = common.read_regular(binary_path)
    require(len(binary) >= 64 and binary[:6] == b'\x7fELF\x02\x01' and binary[7] == 12
            and struct.unpack_from('<H', binary, 18)[0] == 183, 'ELF OpenBSD/AArch64 format')
    build = common.read_json(ctx.job / 'evidence/build.json')
    require(build['binary_sha256'] == digest(binary) and build['bytes'] == len(binary)
            and build['OSABI'] == 12 and build['source_commit'] == ctx.manifest['source_commit'],
            'Build receipt differs from independently read binary/source')
    expected = expected_payload(ctx, binary)
    require(walk(ctx.job / 'inputs/payload') == expected, 'Independent complete staging payload')
    expected_inputs = {'payload/' + name for name, item in expected.items() if item['kind'] == 'file'}
    expected_inputs.update(('install79.iso', 'payload.iso', 'edk2-aarch64-code.fd', 'edk2-arm-vars.fd'))
    require(set(hashes) == expected_inputs, 'Missing/extra input file')
    expected_dirs = {'.', 'payload'} | {'payload/' + n for n, item in expected.items()
                                     if n != '.' and item['kind'] == 'directory'}
    require({n for n, item in inventory.items() if item['kind'] == 'directory'} == expected_dirs,
            'Missing/extra input directory')
    pins = common.read_json(ctx.packet / 'inputs.json')
    for item in pins['objects']:
        name = item['url'].rsplit('/', 1)[1]
        name = ('payload/packages/' + name if 'packet_path' in item else
                'install79.iso' if name == 'install79.iso' else 'payload/syspatch/7.9/arm64/' + name)
        require(inventory[name]['bytes'] == item['bytes'] and hashes[name] == item['sha256'],
                'Independent pinned object mismatch')
    for name in ('edk2-aarch64-code.fd', 'edk2-arm-vars.fd'):
        require(hashes[name] == pins['tools'][name]['sha256'], 'Firmware hash mismatch')
    require(list(walk(ctx.job / 'work')) == ['.'], 'Unexpected build scratch retained')
    size = sum(item.get('bytes', 0) for inv in (walk(ctx.packet), inventory, walk(ctx.job / 'work'))
               for item in inv.values())
    require(size <= 1073741824, 'Aggregate staging bound')
    read_commands = ctx.spec['observer_read_commands']
    raw, command = checked_query(ctx, read_commands['build_metadata'], timeout=10)
    commands.append(command)
    text = raw.decode('utf-8', 'strict')
    require(text.splitlines()[0] == str(binary_path) + ': go1.27.0', 'Pinned Go build metadata')
    settings = dict(re.findall(r'^\s*build\s+(\S+?)=(.*)$', text, re.M))
    for key, value in {'GOOS': 'openbsd', 'GOARCH': 'arm64', 'CGO_ENABLED': '0',
                       '-trimpath': 'true', '-buildmode': 'exe', '-compiler': 'gc', 'GOARM64': 'v8.0'}.items():
        require(settings.get(key) == value, 'Build setting mismatch: ' + key)
    require(not any(k == 'vcs' or k.startswith('vcs.') for k in settings), 'Unexpected VCS build metadata')
    control = common.read_json(ctx.job / 'control/cross-build.json')
    require(control['argv'] == ['/usr/bin/sandbox-exec', '-f', str(ctx.job / 'work/build.sb'),
        pins['tools']['go']['path'], 'build', '-p=1', '-trimpath', '-buildvcs=false',
        '-ldflags=-buildid=', '-o', str(ctx.job / 'work/build/output/vectivium'), './cmd/vectivium'],
        'Exact cross-build recipe differs')
    require(settings.get('-ldflags', '-buildid=') == '-buildid=', 'Build ID recipe mismatch')
    iso_hash = common.sha_file(ctx.job / 'inputs/payload.iso')
    raw, command = checked_query(ctx, read_commands['iso_to_pax_stdout'],
                                 timeout=90, stdout_cap=media.ARCHIVE_CAP, retain_raw=False)
    commands.append(command)
    archive = media.validate_archive(raw, expected)
    limits, extra = capacity(ctx); commands.extend(extra)
    require(common.read_regular(ctx.job / 'state.json') == state_raw, 'Prepared state changed')
    require(time.time() < state['deadline_unix'] - 900
            and time.monotonic() < state['deadline_monotonic'] - 900, 'Original work cutoff')
    result = receipt(ctx, 'prelaunch', commands)
    result.update(prepared_state_sha256=digest(state_raw), actual_input_hashes=hashes,
                  staging_bytes=size, binary_sha256=digest(binary), binary_bytes=len(binary),
                  elf_header_hex=binary[:64].hex(), iso_sha256=iso_hash, media=archive,
                  capacity=limits, all_tools_rehashed=count, admission_pass=True,
                  conclusion={'pass_admission': True})
    common.put_receipt(ctx, 'prelaunch.json', result)
    return result


def prefinish(ctx):
    # Recovery uses the same original deadline, never an approval-window renewal.
    state = common.read_json(ctx.job / 'state.json')
    require(state['packet_manifest_sha256'] == ctx.digest
            and time.time() < state['deadline_unix']
            and time.monotonic() < state['deadline_monotonic'], 'Original recovery deadline')
    result = receipt(ctx, 'prefinish')
    result.update(admission_pass=True, conclusion={'pass_admission': True},
                  recovery_only=True, work_authority_renewed=False)
    common.put_receipt(ctx, 'prefinish.json', result)
    return result


def collect_records(ctx, ledger, rows):
    changes, ready, state_record, jobwatch_ready = {}, [], None, False
    if ctx.job.exists():
        paths = [ctx.job / 'state.json', *sorted((ctx.job / 'control').glob('*.json')),
                 *sorted((ctx.job / 'control').glob('*.ready'))]
        require(len(paths) <= 256, 'Process record bound')
        for path in paths:
            if not path.is_file():
                continue
            raw = common.read_regular(path)
            require(len(raw) <= 1048576, 'Atomic control byte bound')
            name = str(path.relative_to(ctx.job))
            changes[name] = digest(raw)
            if name == 'control/jobwatch.ready':
                require(raw == b'ready\n', 'Exact jobwatch readiness literal required')
                jobwatch_ready = True
                continue
            record = json.loads(raw)
            if name == 'state.json':
                state_record = dict(record)
            if name == 'state.json' and 'coordinator_pid' in record:
                action = ledger.coordinators.get((record['coordinator_pid'], record['coordinator_birth']))
                require(action is not None, 'State coordinator lacks independent action gate')
                ledger.ingest('state-coordinator:' + action,
                    {key: record[key] for key in ('coordinator_pid', 'coordinator_birth')}, digest(raw), rows)
                record = {key: value for key, value in record.items()
                          if key not in ('coordinator_pid', 'coordinator_birth')}
            ledger.ingest(name, record, digest(raw), rows)
            if path.suffix == '.ready':
                ready.append((path, record))
    jobwatch_role = 'control/jobwatch.ready:guardian'
    if jobwatch_ready:
        if state_record is None or not all(key in state_record for key in
                                          ('job_guardian_pid', 'job_guardian_birth')):
            prior = ledger.pending.get(jobwatch_role, {})
            ledger.pending[jobwatch_role] = dict(reason='awaiting-state-job-guardian',
                first_read_unix=prior.get('first_read_unix', time.time()))
        else:
            ledger.pending.pop(jobwatch_role, None)
            pid, birth = state_record['job_guardian_pid'], state_record['job_guardian_birth']
            ledger.declare(jobwatch_role, pid, birth, pid)
    ledger.observe(rows)
    if jobwatch_ready and jobwatch_role in ledger.roles:
        identity = ledger.policy.role(jobwatch_role)['identity']
        actual = ledger.known.get(identity)
        if actual is not None:
            require(actual['actual_pgid'] == actual['pid'] and command_matches(actual,
                [ctx.spec['python'], str(ctx.packet / 'executor/host.py'), '_jobwatch', str(ctx.job)]),
                'Jobwatch readiness actual session/command mismatch')
        else:
            require(jobwatch_role in ledger.snapshot(rows)['awaiting_next_complete_snapshot'],
                    'Jobwatch readiness lacks positive actual identity')
    for path, record in ready:
        owner = common.read_json(path.with_suffix('.json'))
        require(record['pid'] == owner['guardian_pid']
                and record['birth'] == owner['guardian_birth']
                and record['owner_pid'] == owner['pid']
                and record['owner_birth'] == owner['birth']
                and record['pgid'] == owner['pid']
                and record['session_id'] == owner['session_id']
                and record['term_ignored'] is True, 'Guardian ready/owner binding')
        for pid, birth in ((owner['pid'], owner['birth']),
                           (owner['guardian_pid'], owner['guardian_birth'])):
            if Identity(pid, birth, record['pgid']) not in ledger.policy.observed:
                waiting = ledger.snapshot(rows)['awaiting_next_complete_snapshot']
                require(str(path.relative_to(ctx.job)) + (':pid' if pid == record['pid'] else ':owner_pid')
                        in waiting, 'Guardian readiness lacks actual group/identity observation')
    return changes


def heartbeat(ctx, rows):
    """Only this replaceable observer-owned file is mutable; history stays bounded."""
    owner = rows.get(os.getpid())
    require(owner is not None and not owner['state'].startswith(('Z', 'T')),
            'Observer not positively present')
    value = dict(packet_manifest_sha256=ctx.digest, human_approval_sha256=ctx.approval_sha,
                 observed_at_unix=time.time(), observer_identity=owner)
    raw = (json.dumps(value, sort_keys=True) + '\n').encode()
    total, job_bytes = common.evidence_size(ctx)
    require(total + len(raw) <= 4194304 - 32768 and total + job_bytes + len(raw) <= 67108864,
            'Heartbeat publication quota')
    target = ctx.obs / 'heartbeat.json'
    if target.exists() or target.is_symlink():
        prior = common.read_json(target)
        require(prior['packet_manifest_sha256'] == ctx.digest
                and prior['human_approval_sha256'] == ctx.approval_sha
                and all(prior['observer_identity'][key] == owner[key]
                        for key in ('pid', 'birth', 'actual_pgid', 'full_ps_command')),
                'Heartbeat owner rebound')
    fd, temporary = tempfile.mkstemp(prefix='.heartbeat-', suffix='.new', dir=ctx.obs)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, target)
        fd = os.open(ctx.obs, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return digest(raw)


def terminal_return(ctx, ledger, state):
    """A prior action's return cannot close a later coordinator's observation."""
    if state.get('finished') is not True:
        return False
    key = (state['coordinator_pid'], state['coordinator_birth'])
    action = ledger.coordinators.get(key)
    require(action is not None, 'Finished coordinator lacks independent gate')
    path = ctx.obs / ('controller-return-' + action + '.json')
    if not path.exists():
        return False
    value = common.read_json(path)
    require(value['action'] == action and value['pid'] == key[0]
            and value['packet_manifest_sha256'] == ctx.digest
            and value['human_approval_sha256'] == ctx.approval_sha
            and value['wait_consumed'] is True and value['wait_lost'] is False,
            'Finished action lacks actual matching born wait')
    return True


def run(ctx):
    ledger, rolling, changes, errors = ProcessLedger(), hashlib.sha256(), {}, []
    started, mono = time.time(), time.monotonic()
    deadline, monotonic_deadline = started + 30, mono + 30
    job_clock_seen = False
    samples, last, maximum_gap = 0, mono, 0
    finished_observed = False
    try:
        initial = baseline(ctx)
        own = initial['observer_identity']
        ledger.declare('external:observer', own['pid'], own['birth'], own['actual_pgid'])
        while time.time() < deadline and time.monotonic() < monotonic_deadline:
            tick = time.monotonic()
            try:
                rows, command = processes(ctx, retain_raw=False)
                rolling.update(command['stdout_sha256'].encode()); samples += 1
                maximum_gap = max(maximum_gap, tick - last); last = tick
                ledger.sample_started = command['started_unix']
                current = collect_records(ctx, ledger, rows)
                pulse = heartbeat(ctx, rows)
                changed = {key: value for key, value in current.items() if changes.get(key) != value}
                if changed:
                    common.append_journal(ctx, 'continuous.jsonl', dict(phase='control-transition',
                        observed_unix=time.time(), changed_record_hashes=changed, heartbeat_sha256=pulse,
                        process_snapshot_sha256=command['stdout_sha256']))
                    changes.update(changed)
                disposition = ledger.snapshot(rows)
                if disposition['errors']:
                    raise ValueError('Unresolved process declarations: ' + ';'.join(disposition['errors'][:8]))
                for action in ACTIONS:
                    launch = ctx.obs / ('controller-launch-' + action + '.json')
                    if (launch.exists() and not (ctx.obs / (action + '-gate.json')).exists()
                            and not errors and not disposition['awaiting_next_complete_snapshot']):
                        pending_launch = common.read_json(launch)
                        if command['started_unix'] < pending_launch['started_unix']:
                            continue  # Publication can postdate this complete process snapshot.
                        gate = capture_gate(ctx, action, rows, command)
                        controller = gate['controller_identity']
                        ledger.declare('external:controller:' + str(controller['pid']), controller['pid'],
                                       controller['birth'], controller['actual_pgid'])
                        ledger.coordinator(action, gate)
                        ledger.observe(rows)
                state = common.read_json(ctx.job / 'state.json') if (ctx.job / 'state.json').exists() else None
                if state is not None:
                    if not job_clock_seen:
                        deadline = min(started + 3600, state['deadline_unix'])
                        monotonic_deadline = min(mono + 3600, state['deadline_monotonic'])
                        job_clock_seen = True
                    else:
                        deadline = min(deadline, state['deadline_unix'])
                        monotonic_deadline = min(monotonic_deadline, state['deadline_monotonic'])
                    if terminal_return(ctx, ledger, state):
                        finished_observed = True
                        break
                snapshot = ledger.snapshot(rows)
                if samples % 20 == 0:
                    common.append_journal(ctx, 'continuous.jsonl', dict(phase='continuous-sample',
                        observed_unix=time.time(), process_snapshot_sha256=command['stdout_sha256'],
                        observed_owned_identities=snapshot['observed_owned_identities'],
                        actual_group_memberships=snapshot['actual_group_memberships']))
            except BaseException as error:
                if not errors:
                    errors.append(type(error).__name__ + ': ' + str(error)[:2048])
                    failed = receipt(ctx, 'observer-failed', [getattr(error, 'receipt', {})])
                    failed.update(errors=list(errors), admission_pass=False,
                                  conclusion={'pass_admission': False, 'cleanup_confirmed': False})
                    published = runtime.finalize([
                        ('admission_revoked', lambda: common.put_receipt(
                            ctx, 'admission-revoked.json', failed, emergency=True)),
                        ('observer_failed', lambda: common.put_receipt(
                            ctx, 'observer-failed.json', failed, emergency=True))])
                    errors.extend('publication:' + item['stage'] for item in published['errors'])
            time.sleep(max(0, .25 - (time.monotonic() - tick)))
        require(finished_observed and time.time() < deadline
                and time.monotonic() < monotonic_deadline, 'Original observer deadline; no terminal proof')
        rows, command = processes(ctx)
        ledger.sample_started = command['started_unix']
        collect_records(ctx, ledger, rows)
        final = receipt(ctx, 'continuous-final', [command])
        snapshot = ledger.snapshot(rows)
        final.update(snapshot, errors=list(errors) + snapshot['errors'], samples=samples,
                     maximum_sampling_gap_seconds=maximum_gap,
                     rolling_full_ps_sha256=rolling.hexdigest(),
                     original_deadline_unix=deadline, original_deadline_monotonic=monotonic_deadline,
                     conclusion={'identity_ledger_complete': not errors and snapshot['identity_ledger_complete'],
                                 'cleanup_confirmed': False})
        common.put_receipt(ctx, 'continuous-final.json', final, emergency=bool(errors))
        return final
    except BaseException as error:
        failed = receipt(ctx, 'observer-failed', [getattr(error, 'receipt', {})])
        failed.update(errors=[type(error).__name__ + ': ' + str(error)[:2048]], admission_pass=False)
        if not (ctx.obs / 'observer-failed.json').exists():
            common.put_receipt(ctx, 'observer-failed.json', failed, emergency=True)
        return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('observe', 'baseline', 'prelaunch', 'prefinish'))
    args = parser.parse_args()
    ctx = common.load_context(recovery=args.action == 'prefinish')
    require(Path.cwd() == ctx.base, 'Exact observer cwd')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    if args.action == 'observe':
        require(ctx.obs.parent == ctx.base and not any(p.is_symlink() for p in [ctx.obs, *ctx.obs.parents])
                and not ctx.obs.exists(), 'Fresh observer namespace required')
        ctx.obs.mkdir(mode=0o700)
        result = run(ctx)
    elif args.action == 'baseline':
        # Only the continuous role owns baseline publication/heartbeat. A phase
        # helper can check that admission but cannot reset it or claim its role.
        result = fresh_admission(ctx, 'baseline.json')
    else:
        result = {'prelaunch': prelaunch, 'prefinish': prefinish}[args.action](ctx)
    return 1 if result.get('errors') else 0


if __name__ == '__main__':
    raise SystemExit(main())
