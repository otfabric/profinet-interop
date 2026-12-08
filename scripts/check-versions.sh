#!/bin/sh
# Fails when versions.yaml and the Dockerfiles disagree on a pin.
set -eu
cd "$(dirname "$0")/.."
fail=0
check() { # file pattern value
	if ! grep -qx "ARG $2=$3" "$1"; then echo "$1: $2 is not $3 (versions.yaml)"; fail=1; fi
}
yaml() { awk -v impl="$1" -v key="$2" '
	$1 == impl":" { inside = 1; next }
	inside && /^  [a-z]/ { inside = 0 }
	inside && $1 == key":" { gsub(/"/, "", $2); print $2; exit }' versions.yaml; }
# Every Dockerfile names its upstream UPSTREAM_VERSION (a release) and/or
# UPSTREAM_SHA (a commit); "make candidate-<adapter>" overrides them.
check adapters/pnet/Dockerfile UPSTREAM_SHA "$(yaml pnet revision)"
check adapters/pnio-rs/Dockerfile UPSTREAM_VERSION "$(yaml pnio-rs version)"
check adapters/pnio-rs/Dockerfile UPSTREAM_SHA "$(yaml pnio-rs revision)"
check adapters/profinet-py/Dockerfile UPSTREAM_VERSION "$(yaml profinet-py version)"
check adapters/profinet-rs/Dockerfile UPSTREAM_VERSION "$(yaml profinet-rs version)"
check adapters/profinet-rs/Dockerfile UPSTREAM_SHA "$(yaml profinet-rs revision)"
check adapters/pnio-dcp/Dockerfile UPSTREAM_VERSION "$(yaml pnio-dcp version)"
check adapters/pnio-dcp/Dockerfile UPSTREAM_SHA256 "$(yaml pnio-dcp sha256)"
check adapters/scapy/Dockerfile UPSTREAM_VERSION "$(yaml scapy version)"
check adapters/tshark/Dockerfile UPSTREAM_VERSION "$(yaml tshark version)"
check adapters/umrp/Dockerfile UPSTREAM_VERSION "$(yaml umrp version)"
check adapters/umrp/Dockerfile UPSTREAM_SHA "$(yaml umrp revision)"
check adapters/umrp/Dockerfile CFM_SHA "$(yaml umrp cfm_revision)"
check adapters/mrp/Dockerfile UPSTREAM_VERSION "$(yaml mrp version)"
check adapters/mrp/Dockerfile UPSTREAM_SHA "$(yaml mrp revision)"
check adapters/mrp/Dockerfile CFM_SHA "$(yaml mrp cfm_revision)"
# Every base image is pinned by a digest that versions.yaml lists.
for f in adapters/*/Dockerfile; do
	refs=$(sed -nE 's/^(FROM|ARG (DEBIAN|RUST)=)[[:space:]]*//p' "$f" | awk '{print $1}' | grep -v '^debian:\$' | grep -v '^rust:\$' || true)
	# A here-document, not a pipe: the loop sets fail in this shell.
	while read -r ref; do
		[ -n "$ref" ] || continue
		digest=${ref##*@}
		case "$digest" in
		sha256:*) grep -q "$digest" versions.yaml || { echo "$f: $ref is not in versions.yaml"; fail=1; } ;;
		*) echo "$f: $ref is not pinned by digest"; fail=1 ;;
		esac
	done <<EOF
$refs
EOF
done
# own/: the *_DIGEST build arguments of OT Fabric's own image.
for f in own/*/Dockerfile; do
	digests=$(sed -nE 's/^ARG [A-Z]+_DIGEST=(sha256:[0-9a-f]{64})$/\1/p' "$f")
	while read -r digest; do
		[ -n "$digest" ] || continue
		grep -q "$digest" versions.yaml || { echo "$f: $digest is not in versions.yaml"; fail=1; }
	done <<EOF
$digests
EOF
done
[ "$fail" = 0 ] && echo "versions.yaml agrees with the Dockerfiles"
exit "$fail"
