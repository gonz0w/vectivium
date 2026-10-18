#!/bin/sh
# Future exact RAMDISK phase only. Source-only until a fresh packet is approved.
set -eu
umask 077
PATH=/bin:/sbin:/usr/bin:/usr/sbin
export PATH LC_ALL=C
fail() { print -r -- "N2_BOOTSTRAP_FAIL $*"; exit 1; }
CTX=${1-}
case $CTX in ''|*[!a-f0-9]*) fail context;; esac
test ${#CTX} = 64 || fail context-size
test "$(sha256 -q /bin/sh)" = 1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c || fail ramdisk-identity
mount | grep -Eq '^/dev/rd0a on / type ffs \(' || fail ramdisk-root
mount | grep -Eq '^/dev/sd0a( \([a-f0-9]+\.a\))? on /mnt type ffs \(' || fail installed-target
if mount | grep -Eq '^/dev/sd0a( \([a-f0-9]+\.a\))? on /mnt type ffs \([^)]*read-only'; then fail target-readonly; fi
mount | grep -Eq '^/dev/cd1c on /probe type cd9660 \(read-only,' || fail payload-source
test "$(cat /probe/context.txt)" = "$CTX" || fail payload-context
D=/mnt/etc/.vectivium-n2-bootstrap
mkdir "$D" || fail reused-staging
cat > "$D/rc.conf.local" <<'EOF'
sshd_flags=NO
ntpd_flags=NO
smtpd_flags=NO
unwind_flags=NO
sndiod_flags=NO
EOF
cat > "$D/installurl" <<'EOF'
file:///mnt/probe
EOF
# These independently fixed digests include each final newline.
test "$(sha256 -q "$D/rc.conf.local")" = ef92e108a2675ef12007d0b7dec21449f80352c6c772998c9207a83b109cc3b1 || fail rc-stage-readback
test "$(sha256 -q "$D/installurl")" = 0efdba4e3e52893d63a012753c613aada98873d5d36a255adef29f3961efa0dd || fail url-stage-readback
# Sequential file replacement, not a cross-file or cross-daemon transaction.
mv "$D/rc.conf.local" /mnt/etc/rc.conf.local || fail rc-apply
mv "$D/installurl" /mnt/etc/installurl || fail url-apply
test "$(sha256 -q /mnt/etc/rc.conf.local)" = ef92e108a2675ef12007d0b7dec21449f80352c6c772998c9207a83b109cc3b1 || fail rc-final-readback
test "$(sha256 -q /mnt/etc/installurl)" = 0efdba4e3e52893d63a012753c613aada98873d5d36a255adef29f3961efa0dd || fail url-final-readback
sync
print -r -- "N2_BOOTSTRAP_READY $CTX ef92e108a2675ef12007d0b7dec21449f80352c6c772998c9207a83b109cc3b1 0efdba4e3e52893d63a012753c613aada98873d5d36a255adef29f3961efa0dd"
# No reboot here. The serial controller admits it only after this receipt + prompt.
