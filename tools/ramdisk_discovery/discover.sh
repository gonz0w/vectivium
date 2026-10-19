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
mount_check() {
    M=0; vx_mount_require "$2" "$3" "$4" "$5" || M=$?
    case $M in
    0) print -r -- "D1_REQUIRED $1=matched";;
    2) print -r -- "D1_REQUIRED $1=inconclusive";;
    *) fail "$1-unsafe";;
    esac
}
mount_check ramdisk-root /dev/rd0a / ffs read
mount_check installed-target /dev/sd0a /mnt ffs read
mount_check payload-readonly /dev/cd1c /probe cd9660 ro
MEDIA_CONTEXT=$(cat /probe/context.txt) || fail media-context-command
test "$MEDIA_CONTEXT" = "$CTX" || fail media-context
# Fixed public paths only: never master.passwd, random.seed or private keys.
public_parent() {
    test ! -L /mnt && test -d /mnt || return 1
    case $1 in
    /mnt/etc/*)
        test ! -L /mnt/etc && test -d /mnt/etc || return 1
        ;;
    esac
    # Only an overlay on this fixed path or its ancestors blocks this record.
    print -r -- "$VX_MOUNTS" | {
        while IFS= read -r VX_ENTRY; do
            case $VX_ENTRY in *" on /mnt/etc"*" type "*)
                VX_NODE=${VX_ENTRY#*" on "}; VX_NODE=${VX_NODE%%" type "*}
                case $1 in "$VX_NODE"|"$VX_NODE"/*) return 1;; esac;;
            esac
        done
    } || return 1
    case $1 in /mnt/etc/signify/*)
        test ! -L /mnt/etc/signify && test -d /mnt/etc/signify || return 1;; esac
}
for P in /mnt /mnt/etc /mnt/etc/signify /mnt/bsd /mnt/bsd.rd /mnt/etc/rc.conf.local /mnt/etc/installurl /mnt/etc/fstab /mnt/etc/myname; do
    S=0
    if public_parent "$P"; then D=$(ls -ldn "$P" 2>&1) || S=$?;
    else S=125; D=unsafe-or-unavailable-parent; fi
    print -r -- "D1_METADATA_BEGIN path=$P status=$S bytes=${#D}"
    print -r -- "$D" | dd bs=1 count=1024 2>/dev/null || fail metadata-export
    print -r -- ''; print -r -- D1_METADATA_END
    test ${#D} -le 1024 || fail metadata-bound
    # Missing optional rc.conf.local/installurl is an observation, not success.
done
# Completeness of installed state is an observation, never a read prerequisite.
if test ! -L /mnt/etc && test -d /mnt/etc && test ! -L /mnt/bsd && test -f /mnt/bsd; then
    print -r -- 'D1_INSTALLED_SHAPE observed'
else print -r -- 'D1_INSTALLED_SHAPE inconclusive'; fi
for P in /mnt/etc/rc.conf.local /mnt/etc/installurl /mnt/etc/fstab /mnt/etc/myname; do
    S=0
    if ! public_parent "$P"; then S=125; D=unsafe-or-unavailable-parent;
    elif test -L "$P"; then S=126; D=symlink;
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
    if ! public_parent "$P"; then S=125; D=unsafe-or-unavailable-parent;
    elif test -L "$P"; then S=126; D=symlink;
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
    if ! public_parent "$P"; then S=125; D=unsafe-or-unavailable-parent;
    elif test -L "$P"; then S=126; D=symlink;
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
