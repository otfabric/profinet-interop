# Third-party notices

This repository contains no code of the implementations below (one file
written for umrp is GPL-2.0: see the end). No reference image is
published (the one published image, OT Fabric's own, is below): every user builds them (`make images`); the last column says
whether the licences would allow it. Its images
obtain them at build time from their upstream, by pinned commit or by
version and hash (see [versions.yaml](versions.yaml)), and keep their
licence files under `/licenses/` in the image.

| Implementation | Licence | Obtained from | Image publishable |
|----------------|---------|---------------|-----------------|
| rt-labs p-net `ea5e5540b2be55c4dfadffda39b948632c104daa`, with cmake-tools `5f104ff` and osal `e960068` (BSD-3-Clause) | GPL-3.0-only, or a commercial licence from rt-labs | https://github.com/rtlabs-com/p-net | no: build it locally (`make image-pnet`) |
| pnio-rs v0.2.0 `60ac7651495c10dc68a69c1680535ad868f83e94` | MIT OR Apache-2.0 | https://github.com/core-engineering/pnio-rs | yes (none is published) |
| profinet-py 0.6.6 | GPL-3.0-only, or a commercial licence | PyPI | no |
| profinet-rs 0.6.0 `c9b6f155338941d2c88710f99aa5e381c393229c` (Roman Passler; a port of profinet-py) | GPL-3.0-only | https://github.com/pasrom/profinet-rs | no: build it locally (`make image-profinet-rs`) |
| pnio-dcp 1.2.0 | MIT, © 2020-2023 Codewerk GmbH | PyPI (sha256 pinned) | yes (none is published) |
| scapy 2.8.0 | GPL-2.0-only | PyPI | no |
| tshark (Wireshark) 4.4.19 | GPL-2.0-or-later | Debian trixie (4.4.19-0+deb13u1) | no |
| Net-SNMP 5.9.3 (Debian bookworm package `snmp` 5.9.3+dfsg-2+deb12u1) | Net-SNMP's BSD-style licences (CMU/UCD, Networks Associates, Sun, Sparta, Cisco, Fabasoft, ...: `/licenses/net-snmp/copyright`) | Debian bookworm | yes (none is published) |
| umrp v4.0 `fb193eac1a2df51fe42e19d4ea36bb0157bda09f` (Rodolfo Giometti; a fork of microchip-ung/mrp) | GPL-2.0 | https://github.com/giometti/umrp | no: build it locally (`make image-umrp`) |
| microchip-ung/mrp `177717ee893d5ccc6e31147b1b8a720c9b798b81` (after v1.2), with the fix `ee224a15af9c715fab2103c6089c371c219d7ad1` of boeboe/mrp (the patch is in the image: `/licenses/mrp/fix.patch`) | GPL-2.0 | https://github.com/microchip-ung/mrp, https://github.com/boeboe/mrp | no: build it locally (`make image-mrp`) |
| microchip-ung/cfm `7a50f4adcccf2d2e910816ea6d78446fea8fe7d8` (libcfm_netlink, linked by umrp and mrp) | GPL-2.0 | https://github.com/microchip-ung/cfm | no |
| Debian, Python and Rust base images | their respective licences | Docker Hub | — |

## Image `profinet-interop-otfabric`

OT Fabric's own stack (`own/go-profinet/`), the one image this repository
publishes. It contains no third-party PROFINET code.

| Component | Version | Licence | Source |
|-----------|---------|---------|--------|
| go-profinet | latest release when built | MIT | https://github.com/otfabric/go-profinet |
| Go standard library | the Go toolchain of the build (`golang:1.27.2-trixie`) | BSD-3-Clause | https://go.dev |
| iproute2 | Debian trixie package | GPL-2.0 | Debian trixie |
| Debian trixie base image | its respective licences | Docker Hub | — |

Every Go module's licence is under `/licenses/` in the image
(`/licenses/BUNDLED-MODULES.txt` lists them); iproute2's under
`/usr/share/doc/iproute2/`.

The p-net build patches two lines of the p-net sources inside the image
(the Ethernet speed check of Connect, `-Werror`); the patched source is not
distributed. GPL images are not published so that nobody receives GPL
binaries from this project without the corresponding source offer; each
user builds them from the upstream source.

`adapters/umrp/ifdriver_bridge.c` is an exception to this repository's MIT
licence: it is GPL-2.0 (its SPDX header says so), written for this project
as a driver of umrp's `ifdriver` interface and compiled only into the umrp
image. It applies umrp's ring port states to a Linux bridge without the
kernel's MRP support. No upstream file of umrp is changed. It is never part
of go-profinet, which tests against the image only over the network.
