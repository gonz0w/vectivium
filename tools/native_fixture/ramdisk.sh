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
. /probe/bootstrap_checks.sh
SHELL_HASH=$(sha256 -q /bin/sh) || fail ramdisk-hash-command
test ${#SHELL_HASH} = 64 || fail ramdisk-hash-format
print -r -- "N3_RAMDISK_SHELL_SHA256 $SHELL_HASH"
test "$SHELL_HASH" = 1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c || fail ramdisk-identity
vx_mount_snapshot || fail mount-observation
vx_mount_require /dev/rd0a / ffs rw || fail ramdisk-root
vx_mount_require /dev/sd0a /mnt ffs rw || fail installed-target
vx_bootstrap_target || fail installed-ancestry
vx_bootstrap_keys || fail installed-key-identity
vx_mount_require /dev/cd1c /probe cd9660 ro || fail payload-source
MEDIA_CONTEXT=$(cat /probe/context.txt) || fail payload-context-command
test "$MEDIA_CONTEXT" = "$CTX" || fail payload-context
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
vx_bootstrap_files "$D" || fail staged-config-readback
# Sequential file replacement, not a cross-file or cross-daemon transaction.
mv "$D/rc.conf.local" /mnt/etc/rc.conf.local || fail rc-apply
mv "$D/installurl" /mnt/etc/installurl || fail url-apply
vx_bootstrap_files /mnt/etc || fail final-config-readback
sync
print -r -- "N2_BOOTSTRAP_READY $CTX ef92e108a2675ef12007d0b7dec21449f80352c6c772998c9207a83b109cc3b1 0efdba4e3e52893d63a012753c613aada98873d5d36a255adef29f3961efa0dd"
# No reboot here. The serial controller admits it only after this receipt + prompt.
