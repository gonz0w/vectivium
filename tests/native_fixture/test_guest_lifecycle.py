import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[2]/'tools/native_fixture/guest_lifecycle.sh'


class GuestLifecycleTests(unittest.TestCase):
    def run_case(self,mode):
        with tempfile.TemporaryDirectory(prefix='n2guest-') as directory:
            root=Path(directory);(root/'phase').write_text('0\n')
            script='''. "$SOURCE"
phase() { /bin/cat "$ROOT/phase"; }
birth() { if test "$(phase)" = 2; then echo -; elif test "$MODE" = reused; then echo reused; else echo recorded; fi; }
comm() {
    if test "$MODE" = wrong; then echo unrelated
    elif test "$(phase)" = 0; then echo ksh
    elif test "$(phase)" = 1; then echo haproxy
    else echo defunct; fi
}
state() {
    if test "$MODE" = unknown; then return 1
    elif test "$MODE" = plausible-error; then echo S; return 1
    elif test "$(phase)" = 2; then echo Z
    else echo S; fi
}
sleep() { if test "$(phase)" = 0; then echo 1 > "$ROOT/phase"; fi; }
kill() {
    echo "$*" >> "$ROOT/events"
    if test "$1" = -0; then test "$(phase)" != 3
    else echo 2 > "$ROOT/phase"; fi
}
wait() { echo wait >> "$ROOT/events"; if test "$MODE" != recycled-zombie; then echo 3 > "$ROOT/phase"; else return 127; fi; }
if test "$MODE" = success; then
    capture_owner 123 haproxy || exit 11
    test "$OWNER_BIRTH" = recorded && test "$OWNER_COMM" = haproxy || exit 12
    owned_stop 123 "$OWNER_BIRTH" "$OWNER_COMM"
else
    if test "$MODE" = recycled-zombie; then echo 2 > "$ROOT/phase"; else echo 1 > "$ROOT/phase"; fi
    owned_stop 123 recorded haproxy
fi
'''
            path=root/'case.sh';path.write_text(script)
            result=subprocess.run(['/bin/sh',str(path)],env={'SOURCE':str(SOURCE),'ROOT':str(root),'MODE':mode,
                'PATH':'/usr/bin:/bin','HOME':str(root),'TMPDIR':str(root),'LC_ALL':'C'},capture_output=True,timeout=5)
            return result,(root/'events').read_text() if (root/'events').exists() else ''

    def test_pre_exec_shell_then_expected_binary_then_zombie_reap(self):
        result,events=self.run_case('success')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('123\n',events)
        self.assertIn('wait\n',events)
        self.assertNotIn('-KILL',events)

    def test_live_reuse_changed_command_and_unknown_ps_never_signalled(self):
        for mode in ['reused','wrong','unknown','plausible-error']:
            with self.subTest(mode=mode):
                result,events=self.run_case(mode)
                self.assertNotEqual(result.returncode,0)
                self.assertEqual(events,'-0 123\n')

    def test_recycled_zombie_is_never_signalled_or_claimed_absent(self):
        result,events=self.run_case('recycled-zombie')
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(events,'-0 123\nwait\n-0 123\n')

    def test_actual_ps_adapter_rejects_plausible_output_with_failure_status(self):
        with tempfile.TemporaryDirectory(prefix='n3ps-') as directory:
            root=Path(directory)
            script=root/'case.sh'
            script.write_text('. "$SOURCE"\nps() { echo "  plausible  "; return 1; }\nprocess_field 123 lstart\n')
            result=subprocess.run(['/bin/sh',str(script)],env={'SOURCE':str(SOURCE),'PATH':'/usr/bin:/bin',
                'HOME':str(root),'TMPDIR':str(root),'LC_ALL':'C'},capture_output=True,timeout=5)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(result.stdout,b'')


if __name__ == '__main__':unittest.main()
