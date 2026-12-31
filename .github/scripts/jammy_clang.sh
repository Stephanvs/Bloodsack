#!/bin/sh
# Install only the Jammy LLVM toolchain, leaving the system's glibc ABI at 2.35.
set -eu
export LC_ALL=C
die() { echo "Jammy toolchain: $*" >&2; exit 1; }
check_libc() {
    actual=$(getconf GNU_LIBC_VERSION)
    [ "$actual" = 'glibc 2.35' ] || die "expected glibc 2.35, found $actual"
    for package in libc6 libc6-dev; do
        version=$(dpkg-query -W -f='${Version}' "$package")
        case "$version" in 2.35-*) ;; *) die "$package has unexpected version $version" ;; esac
        echo "$package=$version"
    done
}
select_compiler() {
    cc=$(command -v clang-18 || true)
    cxx=$(command -v clang++-18 || true)
    ld=$(command -v ld.lld-18 || true)
    [ -n "$cc" ] && [ -n "$cxx" ] && [ -n "$ld" ] || die 'looked for clang-18, clang++-18 and ld.lld-18 in PATH; run the --install step first'
    "$cc" --version
    "$ld" --version
    if [ -n "${GITHUB_ENV:-}" ]; then
        printf 'BLOOD_CC=%s\nCC=%s\nCXX=%s\n' "$cc" "$cc" "$cxx" >> "$GITHUB_ENV"
    fi
}
case "${1:-}" in
    --check) check_libc; select_compiler; exit ;;
    --install) ;;
    *) die 'usage: sh .github/scripts/jammy_clang.sh --install|--check' ;;
esac
[ "${GITHUB_ACTIONS:-}" = true ] && [ "${RUNNER_ENVIRONMENT:-}" = github-hosted ] || die '--install is restricted to a disposable GitHub-hosted runner'
check_libc
root=${RUNNER_TEMP:?}/jammy-llvm
mkdir -p "$root/gnupg"
chmod 700 "$root/gnupg"
export GNUPGHOME="$root/gnupg"
curl --fail --location --silent --show-error https://apt.llvm.org/llvm-snapshot.gpg.key -o "$root/key.asc"
gpg --batch --with-colons --show-keys "$root/key.asc" > "$root/key.txt"
# The official Debian LLVM archive key. Do not trust a replacement key from the download alone.
fingerprint=6084F3CF814B57C1CF12EFD515CF4D18AF4F7421
actual=$(awk -F: '$1 == "fpr" { print $10; exit }' "$root/key.txt")
pubs=$(awk -F: '$1 == "pub" { n++ } END { print n+0 }' "$root/key.txt")
[ "$actual" = "$fingerprint" ] && [ "$pubs" = 1 ] || die "LLVM signing-key fingerprint mismatch: $actual"
gpg --batch --yes --dearmor -o "$root/key.gpg" "$root/key.asc"
sudo install -m 644 "$root/key.gpg" /usr/share/keyrings/bloodsack-llvm.gpg
printf '%s\n' 'deb [signed-by=/usr/share/keyrings/bloodsack-llvm.gpg] https://apt.llvm.org/jammy/ llvm-toolchain-jammy-18 main' > "$root/source.list"
sudo install -m 644 "$root/source.list" /etc/apt/sources.list.d/bloodsack-llvm.list
sudo apt-get update -qq
# Refuse a foreign distribution's libc candidate before installing any compiler packages.
candidates=$(apt-cache policy libc6 libc6-dev libc-bin libc-dev-bin | awk '/Candidate:/ { print $2 }')
[ "$(printf '%s\n' "$candidates" | wc -l)" -eq 4 ] || die 'could not identify all four system libc candidates'
for version in $candidates; do
    case "$version" in 2.35-*) ;; *) die "refusing libc candidate $version; only Jammy 2.35 is allowed" ;; esac
done
sudo apt-get install -y --no-install-recommends clang-18 lld-18
check_libc
select_compiler
