# syntax=docker/dockerfile:1
# tshark (Wireshark, GPL-2.0-or-later) from Debian: a passive oracle. Its
# PROFINET dissectors (PN-DCP, PN-RT, PN-IO, PNIO-CM, LLDP) decode a
# capture; the adapter reports malformed frames and expert warnings.
#
# The Debian trixie (13) package, Wireshark's 4.4 branch, pinned by its
# exact Debian version: the build fails when the archive no longer has it
# (a security update replaced it), and the pin then moves in
# versions.yaml and here together. Debian's security team supports the
# package in trixie. Wireshark 4.4 decodes the SNMP control block of the CIM
# records (pn_io.snmp_control and the community names), which bookworm's
# 4.0.17 did not.
FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
ARG UPSTREAM_VERSION=4.4.19-0+deb13u1
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        "tshark=${UPSTREAM_VERSION}" "wireshark-common=${UPSTREAM_VERSION}" "libwireshark18=${UPSTREAM_VERSION}" jq \
    && rm -rf /var/lib/apt/lists/* \
    && test "$(dpkg-query -W -f='${Version}' tshark)" = "${UPSTREAM_VERSION}" \
    && mkdir -p /licenses/tshark && cp /usr/share/doc/tshark/copyright /licenses/tshark/copyright \
    && printf '%s\n' "${UPSTREAM_VERSION}" > /licenses/tshark/VERSION \
    && tshark --version | head -1
COPY check.sh /usr/local/bin/profinet-interop
RUN chmod +x /usr/local/bin/profinet-interop
ENTRYPOINT ["/usr/local/bin/profinet-interop"]
CMD ["print-capabilities"]
