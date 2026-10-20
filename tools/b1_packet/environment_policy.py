"""Proposed external-helper boundary; no admission or process execution."""
import hashlib
import json


def frozen_launch_environment(expected, observed):
    """Separate the supplied launch map from one observed runtime addition.

    Never mutate os.environ or forward interpreter-added entries. Every frozen
    value must match. Only the exact diagnosed framework metadata value may be
    present in addition to the frozen map; every other difference refuses.
    """
    permitted_additions = {'__CF_USER_TEXT_ENCODING': '0x1F5:0x0:0x0'}
    missing = sorted(set(expected) - set(observed))
    changed = sorted(key for key in set(expected) & set(observed)
                     if expected[key] != observed[key])
    added = {key: observed[key] for key in set(observed) - set(expected)}
    unexpected = sorted(key for key, value in added.items()
                        if key not in permitted_additions or permitted_additions[key] != value)
    assert not missing and not changed and not unexpected, (
        'Helper runtime environment mismatch: missing=' + repr(missing)
        + ' changed=' + repr(changed) + ' unexpected_added_keys=' + repr(unexpected)
    )
    launch = dict(expected)
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    report = {
        'expected_launch_map_sha256': hashlib.sha256(canonical(launch)).hexdigest(),
        'observed_runtime_map_sha256': hashlib.sha256(canonical(observed)).hexdigest(),
        'runtime_only_additions': added,
        'all_frozen_values_match': True,
        'runtime_additions_forwarded_to_queries': False,
        'process_environment_mutated': False,
        'scope': 'External helper only; frozen native Popen environment remains unchanged',
    }
    return launch, report
