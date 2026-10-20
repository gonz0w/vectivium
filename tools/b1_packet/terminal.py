"""Independent post-return B1 observations. No signal, repair or deletion authority."""
import base64
import json
from pathlib import Path
import time
from types import SimpleNamespace

import common
import observer
import runtime
from handles import handle_receipt, process_identities


def absent_paths(ctx):
    result = []
    for name in ('inputs', 'work', 'run'):
        path = ctx.job / name
        observer.require(not any(p.is_symlink() for p in [path, *path.parents]),
                         'Disposable path symlink/ancestry')
        try:
            value = path.lstat()
        except FileNotFoundError:
            result.append(dict(path=str(path), lstat='ENOENT'))
        else:
            result.append(dict(path=str(path), lstat='PRESENT', mode=value.st_mode))
    return result


def raw_result(receipt):
    observer.require(receipt['raw_complete'], 'Truncated retained handle witness')
    values = {}
    for name in ('stdout', 'stderr'):
        raw = base64.b64decode(receipt[name + '_base64'], validate=True)
        observer.require(len(raw) == receipt[name + '_bytes']
                         and observer.digest(raw) == receipt[name + '_sha256'],
                         'Retained raw handle byte binding')
        values[name] = raw
    return SimpleNamespace(returncode=receipt['exit_code'], **values)


def cleanup_witness(ctx, cleanup):
    """Re-evaluate the current executor's typed available-subtree witnesses."""
    name = cleanup['handle_receipt']
    observer.require(Path(name).name == name, 'Handle receipt path')
    value = common.read_json(ctx.job / 'evidence' / name)
    observer.require(not value['errors'] and value['global_coverage_claimed'] is False,
                     'Executor handle uncertainty/global claim')
    queries = value['queries']
    observer.require(len(queries) == 5, 'Complete before/three selectors/after witnesses required')
    expected_ps = ['/bin/ps', '-axo', 'pid=,lstart=,pgid=']
    observer.require(queries[0]['argv'] == expected_ps and queries[-1]['argv'] == expected_ps,
                     'Exact handle process selectors')
    snapshots = []
    for query in (queries[0], queries[-1]):
        result = raw_result(query)
        observer.require(result.returncode == 0 and not result.stderr
                         and not query.get('timed_out', False), 'Handle identity producer failed')
        snapshots.append(process_identities(result.stdout))
    expected = {tuple(['/usr/sbin/lsof', '-nP', '-F', 'pftDin', '+D', str(ctx.job / name)])
                for name in ('inputs', 'work', 'run')}
    seen, replayed = set(), []
    observer.require(len(value['selectors']) == 3, 'Missing/extra subtree witness')
    for index, selector in enumerate(value['selectors'], 1):
        argv = tuple(selector['argv'])
        observer.require(argv in expected and argv not in seen
                         and queries[index]['argv'] == list(argv), 'Subtree selector drift/alias')
        seen.add(argv)
        result = raw_result(selector)
        producer = raw_result(queries[index])
        observer.require((result.returncode, result.stdout, result.stderr)
                         == (producer.returncode, producer.stdout, producer.stderr)
                         and not queries[index].get('timed_out', False), 'Subtree producer mismatch')
        item = handle_receipt(result, list(argv), *snapshots)
        observer.require(item['available_no_match'] and not item['global_coverage_claimed'],
                         'Available subtree no-match not established')
        replayed.append(item)
    observer.require(seen == expected, 'Incomplete subtree selectors')
    return dict(receipt_sha256=common.sha_file(ctx.job / 'evidence' / name),
                selectors=replayed, available_subtree_no_match=True,
                global_handle_absence_claimed=False)


def process_disposition(ledger, rows):
    """Fresh actual group membership, including reused numeric-group uncertainty."""
    identities = ledger['observed_owned_identities']
    observer.require(identities, 'No independently observed producer history')
    remaining, reused, groups = [], [], {}
    unique = set()
    for identity in identities:
        key = (identity['pid'], identity['birth'], identity['actual_pgid'])
        observer.require(key not in unique, 'Duplicate terminal incarnation')
        unique.add(key)
        current = rows.get(identity['pid'])
        external = identity['kind'] == 'external-role'
        if current is not None and current['birth'] == identity['birth']:
            if not external:
                remaining.append(current)
        elif current is not None:
            reused.append(dict(original=identity, reused_not_owned=current, signals_sent=False))
        if not external:
            pgid = identity['actual_pgid']
            groups[str(pgid)] = [row for row in rows.values() if row['actual_pgid'] == pgid]
    return dict(remaining_job_identities=remaining, actual_group_memberships=groups,
                reused_pid_witnesses=reused, groups_and_identities_absent=
                not remaining and not any(groups.values()), sampled_group_reuse_never_signalled=True)


def check(ctx):
    """Attempt independent observations even when an earlier proof is incomplete."""
    result = observer.receipt(ctx, 'terminal')
    data, errors = {}, []

    def step(name, operation):
        try:
            data[name] = operation()
        except BaseException as error:
            errors.append(dict(stage=name, type=type(error).__name__, error=str(error)[:1024],
                               command_receipt=getattr(error, 'receipt', None)))
        return data.get(name)

    before = step('processes_before', lambda: observer.processes(ctx))
    step('paths', lambda: absent_paths(ctx))
    step('handles', lambda: observer.observe_handles(ctx, before[0]) if before is not None
         else (_ for _ in ()).throw(ValueError('No complete before-handle snapshot')))
    after = step('processes_after', lambda: observer.processes(ctx))
    state = step('state', lambda: common.read_json(ctx.job / 'state.json'))
    cleanup = step('cleanup', lambda: common.read_json(ctx.job / 'evidence/cleanup.json'))
    baseline = step('baseline', lambda: common.read_json(ctx.obs / 'baseline.json'))
    ledger = step('ledger', lambda: common.read_json(ctx.obs / 'continuous-final.json'))
    step('cancel', lambda: common.read_json(ctx.job / 'cancel.json'))
    if cleanup is not None:
        step('typed_cleanup_witness', lambda: cleanup_witness(ctx, cleanup))
    if after is not None and ledger is not None:
        step('process_disposition', lambda: process_disposition(ledger, after[0]))

    def retained_bindings():
        observer.check_window(ctx, recovery=True)
        observer.require(state['finished'] is True and state['phase'] == 'finished'
                         and state['packet_manifest_sha256'] == ctx.digest
                         and state['source_commit'] == ctx.manifest['source_commit'], 'Final state binding')
        observer.require(cleanup['observed_absent'] is True and cleanup['deadline_met'] is True
                         and cleanup['global_handle_absence_claimed'] is False
                         and cleanup['available_subtree_no_match_before_removal'] is True,
                         'Executor cleanup did not establish scoped observations')
        observer.require(set(cleanup['removed_paths']) == {str(ctx.job / name)
                         for name in ('inputs', 'work', 'run')}, 'Cleanup path scope mismatch')
        observer.require(data['cancel']['reason'], 'Durable cancellation missing')
        for record in (baseline, ledger):
            observer.require(record['packet_manifest_sha256'] == ctx.digest
                             and record['human_approval_sha256'] == ctx.approval_sha,
                             'Independent receipt identity drift')
        observer.require(not ledger['errors'] and ledger['conclusion']['identity_ledger_complete'],
                         'Independent identity ledger incomplete')
        observer.require(all(item['lstat'] == 'ENOENT' for item in data['paths']),
                         'Disposable path remains')
        disposition = data['process_disposition']
        observer.require(disposition['groups_and_identities_absent'], 'Actual job identity/group remains')
        handles = data['handles'][0]
        observer.require(not handles['matching_disposable_handles'] and not handles['visibility_uncertain'],
                         'Reported handle or missing-name/incarnation uncertainty')
        continuity = []
        for old in baseline['unrelated_vm_identities']:
            current = after[0].get(old['pid'])
            same = current is not None and all(current[key] == old[key]
                    for key in ('pid', 'birth', 'actual_pgid', 'full_ps_command'))
            continuity.append(dict(original=old, current=current, same_identity=same))
        observer.require(all(item['same_identity'] for item in continuity), 'Unrelated VM continuity uncertain')
        returns = {}
        for action in observer.ACTIONS:
            path = ctx.obs / ('controller-return-' + action + '.json')
            if not path.exists():
                continue
            value = common.read_json(path)
            launch = common.read_json(ctx.obs / ('controller-launch-' + action + '.json'))
            gate = common.read_json(ctx.obs / (action + '-gate.json'))
            observer.require(value['pid'] == launch['pid'] == gate['pid']
                             and value['controller_pid'] == launch['controller_pid']
                             and value['packet_manifest_sha256'] == ctx.digest
                             and value['human_approval_sha256'] == ctx.approval_sha
                             and value['wait_consumed'] is True and value['wait_lost'] is False
                             and not value['cleanup']['errors'] and not value.get('publication_errors')
                             and value['released_G'] is True
                             and value['gate_sha256'] == common.sha_file(ctx.obs / (action + '-gate.json')),
                             'Controller return lacks actual born wait/gate binding')
            returns[action] = dict(exit_code=value['exit_code'],
                                   return_sha256=common.sha_file(path), wait_consumed=True)
        observer.require('prepare' in returns, 'Prepare controller terminal receipt missing')
        # Re-read the retained values used by this conclusion. A later write is
        # uncertainty even if every individual regular-file read was stable.
        for path, value in ((ctx.job / 'state.json', state),
                            (ctx.job / 'evidence/cleanup.json', cleanup),
                            (ctx.obs / 'baseline.json', baseline),
                            (ctx.obs / 'continuous-final.json', ledger),
                            (ctx.job / 'cancel.json', data['cancel'])):
            observer.require(common.read_json(path) == value, 'Terminal retained record changed')
        return dict(unrelated_vm_continuity=continuity, controller_returns=returns,
                    state_sha256=common.sha_file(ctx.job / 'state.json'),
                    cleanup_sha256=common.sha_file(ctx.job / 'evidence/cleanup.json'),
                    independent_ledger_sha256=common.sha_file(ctx.obs / 'continuous-final.json'),
                    journal_sha256=common.sha_file(ctx.obs / 'continuous.jsonl'))

    step('bindings', retained_bindings)
    # Complete global snapshots remain only in memory for the proof above.
    # Persist the producer hashes/counts and the finite relevant identities.
    history = ledger.get('observed_owned_identities', []) if isinstance(ledger, dict) else []
    known_pids = {item['pid'] for item in history if isinstance(item, dict)
                  and type(item.get('pid')) is int} if isinstance(history, list) else set()
    for name in ('processes_before', 'processes_after'):
        value = data.get(name)
        if value is not None:
            rows, command = value
            data[name] = dict(command=command, complete_row_count=len(rows),
                relevant_rows=[item for item in rows.values() if item['pid'] in known_pids
                               or 'qemu-system-' in item['full_ps_command']])
    result.update(observations=data, errors=errors,
                  conclusion={'cleanup_confirmed': not errors,
                              'product_qualification_not_claimed': True,
                              'global_handle_absence_claimed': False},
                  no_observer_signals_or_mount_or_delete=True)
    published = runtime.finalize([('terminal_receipt', lambda: common.put_receipt(
        ctx, 'terminal.json', result, emergency=False))])
    if published['errors']:
        result['publication_errors'] = published['errors']
        result['conclusion']['cleanup_confirmed'] = False
    return result


def main():
    ctx = common.load_context(recovery=True)
    observer.require(Path.cwd() == ctx.base, 'Exact terminal cwd')
    result = check(ctx)
    print(json.dumps(dict(phase='terminal', conclusion=result['conclusion'],
                         errors=result['errors'], publication_errors=result.get('publication_errors', []))))
    return 0 if result['conclusion']['cleanup_confirmed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
