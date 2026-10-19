# Installed OpenBSD base only; sourced, never an independent executable entry.
# Every diagnostic is public platform/configuration metadata, not TLS material.
vx_installed_preflight() {
    VX_PHASE=$1 VX_MEDIA=$2 VX_EXPECTED_CONTEXT=$3
    case $VX_PHASE in patch) VX_KERNEL=GENERIC#211;; all) VX_KERNEL=GENERIC#16;; *) return 1;; esac
    VX_UNAME=$(uname -a) || return 1
    test ${#VX_UNAME} -le 256 || return 1
    print -r -- "N3_PLATFORM $VX_PHASE $VX_UNAME"
    print -r -- "$VX_UNAME" | {
    IFS=' ' read -r VX_SYSTEM VX_HOST VX_RELEASE VX_BUILD VX_ARCH VX_EXTRA
    test -z "$VX_EXTRA" && test -n "$VX_HOST" && test "$VX_SYSTEM" = OpenBSD && test "$VX_RELEASE" = 7.9 &&
        test "$VX_BUILD" = "$VX_KERNEL" && test "$VX_ARCH" = arm64
    } || return 1
    VX_UID=$(id -u) || return 1
    test ${#VX_UID} -le 16 || return 1
    print -r -- "N3_UID $VX_UID"
    test "$VX_UID" = 0 || return 1
    vx_mount_snapshot || return 1
    vx_mount_require /dev/sd0a / ffs rw || return 1
    vx_mount_require /dev/cd1c "$VX_MEDIA" cd9660 ro || return 1
    VX_CONTEXT=$(cat "$VX_MEDIA/context.txt") || return 1
    test ${#VX_CONTEXT} = 64 || return 1
    case $VX_CONTEXT in *[!a-f0-9]*) return 1;; esac
    print -r -- "N3_MEDIA_CONTEXT $VX_CONTEXT"
    test "$VX_CONTEXT" = "$VX_EXPECTED_CONTEXT" || return 1
    # This happens on BOTH boots and BEFORE any source/config/package mutation.
    vx_bootstrap_files /etc || return 1
    for VX_KIND in base pkg syspatch; do
        VX_KEY_PATH=/etc/signify/openbsd-79-$VX_KIND.pub
        VX_REFERENCE=$VX_MEDIA/openbsd-79-$VX_KIND-reference.pub
        VX_KEY_HASH=$(sha256 -q "$VX_KEY_PATH") || return 1
        print -r -- "N3_PUBLIC_KEY_SHA256 $VX_KIND $VX_KEY_HASH"
        vx_public_key_equal "$VX_KEY_PATH" "$VX_REFERENCE" || return 1
    done
    VX_IFACES=$(ifconfig -a 2>&1) || return 1
    test ${#VX_IFACES} -le 4096 || return 1
    print -r -- 'N3_INTERFACES_BEGIN'
    print -r -- "$VX_IFACES"
    print -r -- 'N3_INTERFACES_END'
    print -r -- "$VX_IFACES" | {
    VX_NAMES=' '
    while IFS= read -r VX_LINE; do
        case $VX_LINE in
        [a-zA-Z0-9]*:*)
            VX_NAME=${VX_LINE%%:*}
            case $VX_NAME in lo0|enc0|pflog0) ;; *) return 1;; esac
            case $VX_NAMES in *" $VX_NAME "*) return 1;; esac
            VX_NAMES="$VX_NAMES$VX_NAME ";;
        esac
    done
    case $VX_NAMES in *' lo0 '*) ;; *) return 1;; esac
    case $VX_NAMES in *' enc0 '*) ;; *) return 1;; esac
    case $VX_NAMES in *' pflog0 '*) ;; *) return 1;; esac
    } || return 1
    print -r -- "N3_INSTALLED_READY $VX_PHASE $VX_CONTEXT $VX_KERNEL"
}

vx_inventory() {
    # Do not hide a producer failure behind sort/cmp. Preserve bounded actual
    # inventory BEFORE comparison; caller paths are fixed public metadata files.
    VX_KIND=$1 VX_ACTUAL=$2 VX_EXPECTED=$3
    VX_INVENTORY_STATUS=0
    case $VX_KIND in
    patches) VX_INVENTORY=$(syspatch -l 2>&1) || VX_INVENTORY_STATUS=$?;;
    packages) VX_INVENTORY=$(pkg_info -q 2>&1) || VX_INVENTORY_STATUS=$?;;
    *) return 1;;
    esac
    print -r -- "N3_INVENTORY_BEGIN $VX_KIND status=$VX_INVENTORY_STATUS bytes=${#VX_INVENTORY}"
    print -r -- "$VX_INVENTORY" | dd bs=1 count=4096 2>/dev/null || return 1
    print -r -- ''
    print -r -- "N3_INVENTORY_END $VX_KIND"
    test "$VX_INVENTORY_STATUS" = 0 && test -n "$VX_INVENTORY" && test ${#VX_INVENTORY} -le 4096 || return 1
    print -r -- "$VX_INVENTORY" > "$VX_ACTUAL.raw" || return 1
    sort "$VX_ACTUAL.raw" > "$VX_ACTUAL" || return 1
    cmp -s "$VX_ACTUAL" "$VX_EXPECTED"
}

# Exercise the actual fixed file:// consumer identity before any patch mutation.
# The argument is checked, never interpolated into the fixed trusted command.
vx_syspatch_access() {
    test "$1" = /mnt/probe || return 1
    su -m _syspatch -c 'for archive in /mnt/probe/syspatch/7.9/arm64/*.tgz; do test -r "$archive" || exit 1; done; /usr/bin/ftp -V -o /dev/null file:///mnt/probe/syspatch/7.9/arm64/SHA256.sig' || return 1
    print -r -- 'B1_SYSPATCH_CONSUMER_READABLE'
}
