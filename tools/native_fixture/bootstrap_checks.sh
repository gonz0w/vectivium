# Shared RAMDISK/installed-base checks. Only audited SMALL-ksh/base commands.
# No mount operation, repair, alias resolution or discovery fallback occurs here.

vx_mount_snapshot() {
    VX_MOUNT_STATUS=0
    VX_MOUNTS=$(mount 2>&1) || VX_MOUNT_STATUS=$?
    # The fixed fixture has no secret mount names. Retain what was actually read,
    # even on failure, before the caller emits its terminal failure marker.
    print -r -- "N3_MOUNT_DIAG_BEGIN status=$VX_MOUNT_STATUS bytes=${#VX_MOUNTS}"
    print -r -- "$VX_MOUNTS" | dd bs=1 count=4096 2>/dev/null || return 1
    print -r -- ''
    print -r -- 'N3_MOUNT_DIAG_END'
    test "$VX_MOUNT_STATUS" = 0 && test -n "$VX_MOUNTS" &&
        test ${#VX_MOUNTS} -le 4096
}

vx_mount_require() {
    # Check one exact target and source/type, then tokenize a SET of flags.
    # The optional disklabel annotation is metadata on the exact /dev/sd0a
    # source; a DUID alone, raw device, different source or duplicate target
    # never substitutes for that source. No symlink/alias is followed.
    VX_SOURCE=$1 VX_TARGET=$2 VX_TYPE=$3 VX_MODE=$4
    VX_COUNT=0
    print -r -- "$VX_MOUNTS" | {
    while IFS= read -r VX_LINE; do
        case $VX_LINE in *" on $VX_TARGET type "*) ;; *) continue;; esac
        VX_COUNT=$((VX_COUNT + 1))
        test "$VX_COUNT" = 1 || return 1
        case $VX_LINE in
        "$VX_SOURCE on $VX_TARGET type $VX_TYPE ("*")") ;;
        "$VX_SOURCE ("*") on $VX_TARGET type $VX_TYPE ("*")")
            test "$VX_SOURCE" = /dev/sd0a || return 1
            VX_ALIAS=${VX_LINE#"$VX_SOURCE ("}
            VX_ALIAS=${VX_ALIAS%%") on "*}
            case $VX_ALIAS in *.a) ;; *) return 1;; esac
            VX_ALIAS=${VX_ALIAS%.a}
            test ${#VX_ALIAS} = 16 || return 1
            case $VX_ALIAS in *[!a-f0-9]*) return 1;; esac;;
        *) return 1;;
        esac
        VX_FLAGS=${VX_LINE##*" type $VX_TYPE ("}
        VX_FLAGS=${VX_FLAGS%")"}
        case $VX_FLAGS in ''|,*|*,|*,,*) return 1;; esac
        VX_SEEN=' ' VX_RO=0 VX_RW=0 VX_LOCAL=0
        VX_REST=$VX_FLAGS
        while :; do
            VX_FLAG=${VX_REST%%,*}
            # mount.c uses comma+space. Permit only that grammar, not arbitrary
            # whitespace/substrings that could turn "not-read-only" into ro.
            case $VX_FLAG in ' '*) VX_FLAG=${VX_FLAG#' '};; esac
            case $VX_FLAG in
            read-only) VX_RO=1;; rw) VX_RW=1;; local) VX_LOCAL=1;;
            norrip) test "$VX_TYPE" = cd9660 || return 1;;
            asynchronous|synchronous|nodev|nosuid|noexec|noatime|wxallowed|softdep) ;;
            *) return 1;;
            esac
            case $VX_SEEN in *" $VX_FLAG "*) return 1;; esac
            VX_SEEN="$VX_SEEN$VX_FLAG "
            case $VX_REST in *,*) VX_REST=${VX_REST#*,};; *) break;; esac
        done
        test "$VX_LOCAL" = 1 || return 1
        case $VX_MODE in
        ro) test "$VX_RO" = 1 && test "$VX_RW" = 0 || return 1;;
        rw) test "$VX_RO" = 0 || return 1;;
        *) return 1;;
        esac
    done
    test "$VX_COUNT" = 1
    }
}

vx_bootstrap_files() {
    # Exact bytes include trailing newlines; this is readback, never repair.
    VX_RC_HASH=$(sha256 -q "$1/rc.conf.local") || return 1
    VX_URL_HASH=$(sha256 -q "$1/installurl") || return 1
    print -r -- "N3_CONFIG_HASHES $VX_RC_HASH $VX_URL_HASH"
    test "$VX_RC_HASH" = ef92e108a2675ef12007d0b7dec21449f80352c6c772998c9207a83b109cc3b1 &&
        test "$VX_URL_HASH" = 0efdba4e3e52893d63a012753c613aada98873d5d36a255adef29f3961efa0dd
}

vx_public_key_equal() {
    # Signify release public keys have one comment and a 56-character Ed25519
    # public payload. Comments may differ; empty/malformed equal lines must fail.
    VX_KEY_LEFT=$(sed -n '2p' "$1") || return 1
    VX_KEY_RIGHT=$(sed -n '2p' "$2") || return 1
    test ${#VX_KEY_LEFT} = 56 && test ${#VX_KEY_RIGHT} = 56 || return 1
    case $VX_KEY_LEFT in *[!A-Za-z0-9+/]*) return 1;; esac
    case $VX_KEY_RIGHT in *[!A-Za-z0-9+/]*) return 1;; esac
    print -r -- "N3_PUBLIC_KEY_PAYLOAD $VX_KEY_LEFT reference=$VX_KEY_RIGHT"
    test "$VX_KEY_LEFT" = "$VX_KEY_RIGHT" || return 1
    VX_KEY_TAIL_LEFT=$(sed -n '3,$p' "$1") || return 1
    VX_KEY_TAIL_RIGHT=$(sed -n '3,$p' "$2") || return 1
    test "$VX_KEY_TAIL_LEFT" = '' && test "$VX_KEY_TAIL_RIGHT" = ''
}

# Before persistent bootstrap effects, validate the fixed directory ancestry and
# every permitted installed submount; no optional diagnostic interpretation here.
vx_bootstrap_target() {
    for VX_PATH in /mnt /mnt/etc /mnt/etc/signify; do
        test -d "$VX_PATH" && test ! -L "$VX_PATH" || return 1
    done
    print -r -- "$VX_MOUNTS" | {
    while IFS= read -r VX_ROW; do
        case $VX_ROW in
        *' on /mnt type '*) ;;
        *' on /mnt/usr type '*) ;;
        *' on /mnt/home type '*) ;;
        *' on /mnt/'*) return 1;;
        esac
    done
    } || return 1
    vx_mount_require /dev/sd0d /mnt/usr ffs rw || return 1
    vx_mount_require /dev/sd0e /mnt/home ffs rw || return 1
}

vx_bootstrap_keys() {
    for VX_KIND in base pkg syspatch; do
        VX_KEY=/mnt/etc/signify/openbsd-79-$VX_KIND.pub
        test -f "$VX_KEY" && test ! -L "$VX_KEY" || return 1
        VX_HASH=$(sha256 -q "$VX_KEY") || return 1
        case $VX_KIND in
        base) VX_EXPECTED=b7ee8e7981549a1f707a4ed05115a99959a5f9e34b9bed9f9a098be17dd7e4b1;;
        pkg) VX_EXPECTED=d130d7a56d927974194c71b0e25f5929c6e11dca73fb604cfccca64c6ae1d85c;;
        syspatch) VX_EXPECTED=68aa67092732966f152fb832d2f34a256e4b0bc4759d5b74a79ead8eb8435fed;;
        esac
        print -r -- "B1_RAMDISK_KEY $VX_KIND $VX_HASH"
        test "$VX_HASH" = "$VX_EXPECTED" || return 1
    done
}
