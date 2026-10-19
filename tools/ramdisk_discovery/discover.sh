#!/bin/sh
# Read-only metadata in RAMDISK. Never starts installed programs or writes /mnt.
set -eu
umask 077
PATH=/bin:/sbin:/usr/bin:/usr/sbin
export PATH LC_ALL=C
fail() { print -r -- "D1_FAIL $*"; exit 1; }
CTX=${1-}
case $CTX in ''|*[!a-f0-9]*) fail context;; esac
test ${#CTX} = 64 || fail context-size
. /probe/bootstrap_checks.sh
print -r -- "D1_OBSERVATIONS_BEGIN $CTX"
SHELL_HASH=$(sha256 -q /bin/sh) || fail shell-hash-command
print -r -- "D1_SHELL_SHA256 $SHELL_HASH"
test "$SHELL_HASH" = 1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c || fail shell-identity
vx_mount_snapshot || fail mount-observation
vx_mount_require /dev/rd0a / ffs rw || fail ramdisk-root
print -r -- 'D1_REQUIRED ramdisk-root=matched'
vx_mount_require /dev/sd0a /mnt ffs rw || fail installed-target
print -r -- 'D1_REQUIRED installed-target=matched'
vx_mount_require /dev/cd1c /probe cd9660 ro || fail payload-source
print -r -- 'D1_REQUIRED payload-readonly=matched'
MEDIA_CONTEXT=$(cat /probe/context.txt) || fail media-context-command
test "$MEDIA_CONTEXT" = "$CTX" || fail media-context
# Fixed public paths only: never master.passwd, random.seed or private keys.
for P in /mnt /mnt/etc /mnt/etc/signify /mnt/bsd /mnt/bsd.rd /mnt/etc/rc.conf.local /mnt/etc/installurl /mnt/etc/fstab /mnt/etc/myname; do
    S=0; D=$(ls -ldn "$P" 2>&1) || S=$?
    print -r -- "D1_METADATA_BEGIN path=$P status=$S bytes=${#D}"
    print -r -- "$D" | dd bs=1 count=1024 2>/dev/null || fail metadata-export
    print -r -- ''; print -r -- D1_METADATA_END
    test ${#D} -le 1024 || fail metadata-bound
    # Missing optional rc.conf.local/installurl is an observation, not success.
done
test -d /mnt/etc && test -f /mnt/bsd || fail installed-shape
for P in /mnt/etc/rc.conf.local /mnt/etc/installurl /mnt/etc/fstab /mnt/etc/myname; do
    S=0
    if test -L "$P"; then S=126; D=symlink;
    elif test -f "$P"; then D=$(cat "$P" 2>&1) || S=$?;
    elif test -e "$P"; then S=126; D=nonregular;
    else S=127; D=absent-or-unstatable; fi
    print -r -- "D1_PUBLIC_FILE_BEGIN path=$P status=$S bytes=${#D}"
    print -r -- "$D" | dd bs=1 count=2048 2>/dev/null || fail public-file-export
    print -r -- ''; print -r -- D1_PUBLIC_FILE_END
    test ${#D} -le 2048 || fail public-file-bound
done
for KIND in base pkg syspatch; do
    P=/mnt/etc/signify/openbsd-79-$KIND.pub
    S=0
    if test -L "$P"; then S=126; D=symlink;
    elif test -f "$P"; then D=$(sed -n '1,2p' "$P" 2>&1) || S=$?;
    elif test -e "$P"; then S=126; D=nonregular;
    else S=127; D=absent-or-unstatable; fi
    print -r -- "D1_PUBLIC_KEY_BEGIN kind=$KIND status=$S bytes=${#D}"
    print -r -- "$D" | dd bs=1 count=512 2>/dev/null || fail key-export
    print -r -- ''; print -r -- D1_PUBLIC_KEY_END
    test ${#D} -le 512 || fail public-key-bound
done
for P in /mnt/etc/rc.conf.local /mnt/etc/installurl /mnt/etc/fstab /mnt/etc/myname /mnt/etc/signify/openbsd-79-base.pub /mnt/etc/signify/openbsd-79-pkg.pub /mnt/etc/signify/openbsd-79-syspatch.pub; do
    S=0
    if test -L "$P"; then S=126; D=symlink;
    elif test -f "$P"; then D=$(sha256 -q "$P" 2>&1) || S=$?;
    elif test -e "$P"; then S=126; D=nonregular;
    else S=127; D=absent-or-unstatable; fi
    print -r -- "D1_PUBLIC_HASH_BEGIN path=$P status=$S bytes=${#D}"
    print -r -- "$D" | dd bs=1 count=512 2>/dev/null || fail public-hash-export
    print -r -- ''; print -r -- D1_PUBLIC_HASH_END
    test ${#D} -le 512 || fail public-hash-bound
done
print -r -- D1_OBSERVATIONS_END
print -r -- "D1_COMPLETE $CTX"
# Return to the installer shell. Host validates receipt+prompt, then stops QEMU.
