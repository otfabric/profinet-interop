# profinet-interop Releases

## How a release is made

1. Write the notes of the version below and set `interop_version` in
   `versions.yaml` to it, in the same change. CI fails when RELEASE.md has
   no notes for the version `versions.yaml` names.
2. CI is green on the commit to release; when the matrix changed, it is
   regenerated from go-profinet's Interop workflow (`make matrix
   RESULTS=dir SUT_VERSION=<go-profinet version>`).
3. Tag `vX.Y.Z` and push the tag. The release workflow
   (`.github/workflows/release.yml`) checks that the tag, `versions.yaml`
   and the notes agree, builds every image on amd64 and arm64 and checks it
   against the contract, then publishes the GitHub release with
   `versions.yaml`, the matrix results and their checksums. **No reference
   image is published**: p-net, profinet-py, umrp, mrp, Scapy and tshark are GPL, and every
   user builds the images from upstream (`make images`). OT Fabric's own image,
   `profinet-interop-otfabric`, is not part of a release: the **Own stack
   (go-profinet)** workflow publishes it by hand (own/go-profinet/README.md).
4. go-profinet pins the tag (`INTEROP_REF` in its Makefile and Interop
   workflow).

The notes are the body of the GitHub release: everything after the heading
`## vX.Y.Z` up to the next line that is exactly `---`
(`scripts/release-notes.sh vX.Y.Z` prints it). This is the format of every
otfabric repository and the rule of the shared release workflow, so: one
section per version, newest first, each ending with a `---` line, and no
`---` line inside a section.

Tags are immutable. A fix is a new version.

| What changed | Version |
|--------------|---------|
| Contract changed incompatibly | major |
| New adapter, operation, capability or matrix feature | minor |
| Upstream pin, base image, matrix regeneration or bug fix with unchanged contract | patch |

---

## v0.20.5

**Date:** 2026-12-24
**Previous release:** v0.20.4

## Summary

Two references move to newer upstream versions: Microchip's mrp, whose head
now has the fix this repository carried as a patch, and profinet-py 0.6.8.
The contract and the self-test are unchanged. The matrix is v0.20.4's: it is
regenerated from go-profinet's runs.

## Changes

### Changed

- **mrp `177717e` to `9ceb7fe`** (2026-12-16). Upstream merged
  [microchip-ung/mrp#4](https://github.com/microchip-ung/mrp/pull/4), so the
  image builds the upstream commit as it is: `patches` in versions.yaml, the
  `FIX_REPO` and `FIX_SHA` build arguments and `/licenses/mrp/fix.patch` are
  gone. The source that is compiled is the same as before.
- **profinet-py 0.6.6 to 0.6.8.** It now surfaces an AR abort of the device
  and pads odd DCP blocks and names without counting the pad octet in
  DCPDataLength. Its I&M1 block length (`tests/known-differences.tsv`) is as
  before.
- `debian:trixie-slim` (tshark, and the own image of go-profinet) is pinned
  to its current digest.

### Breaking

None.

---

## v0.20.4

**Date:** 2026-12-14
**Previous release:** v0.20.3

## Summary

The matrix is regenerated from go-profinet v0.34.1 with the images of
v0.20.3, so with pnio-rs v0.2.1: 402 checks, 383 pass, 0 fail, 5 n/a,
14 known differences (v0.20.3's, measured with pnio-rs v0.2.0: 401, 383,
0, 5, 13). The images are those of v0.20.3; no adapter changed.

## Changes

### Changed

- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated with `make matrix` from
  go-profinet v0.34.1 (`54eaa9c`) with the images of this repository's
  v0.20.3: Interop run 49230100233 and Kernel MRP run 49230104713 of
  go-profinet, both successful (48 result files; the Interop run's
  TestMRP*_mrp.json, n/a on a kernel without bridge MRP, left out, as
  go-profinet's Matrix step does).
- **versions.yaml**: `interop_version` 0.20.4.

Compared with v0.20.3's matrix by row, every check has the same outcome,
except:

- **Observed again (1)**: umrp's known difference "MRA: umrp MRA as a
  client keeps taking the manager role back" in
  `TestMRPAuto/umrp/peer-best`, which v0.20.2's run did not see within its
  3 s window (v0.20.2's notes). It is umrp's timing-dependent behaviour;
  the counts are v0.20.1's again.

The pnio-rs rows record v0.2.1. One detail changes with it: the legacy
RT_CLASS_1 Connect is rejected with `DB 81 02 09` (IOCRBlockReq, FrameID),
where v0.2.0 answered `DB 81 02 06`. The other detail changes are
addresses, counters and frame counts of the run.

### Breaking

None.

---

## v0.20.3

**Date:** 2026-12-14
**Previous release:** v0.20.2

## Summary

Upstream bump: pnio-rs v0.2.0 → v0.2.1 (issue #61). pnio-rs v0.2.1 counts
a Connect rejection's ErrorCode2 from the block header and reports
problems with the request as a whole under CMRPC; its default device, the
one the adapter runs, is otherwise unchanged. No contract or adapter
interface change.

## Changes

### Changed

- **pnio-rs** v0.2.0 (`60ac765`) → v0.2.1
  (`99ddf905f97ed4c8ea7474167648e1e66f8d66c2`): adapters/pnio-rs,
  versions.yaml, README.md, THIRD_PARTY_NOTICES.md. The daily candidate
  probe built and checked it (workflow run 49170980478: smoke test,
  capability document, contract, cross-stack self-test). go-profinet's
  pnio-rs tests (`TestPnioRsController`, `TestPnioRsDCP`,
  `TestPnioRsLLDP`, `TestPnioRsReparameterize`, `TestFirstOutputPnioRs`)
  pass against the v0.2.1 image in a local run, with the same outcomes as
  in the matrix. One detail differs: the legacy RT_CLASS_1 Connect that
  pnio-rs rejects is answered `DB 81 02 09` (IOCRBlockReq, FrameID) where
  v0.2.0 answered `DB 81 02 06`.
- **docs/INTEROPERABILITY.md**: pnio-rs's Connect rejection status since
  v0.2.1.
- **versions.yaml**: `interop_version` 0.20.3.

### Notes

- The matrix (docs/MATRIX.md) is v0.20.2's, generated with pnio-rs v0.2.0;
  it is regenerated when go-profinet runs against this release.

### Breaking

None.

---

## v0.20.2

**Date:** 2026-12-13
**Previous release:** v0.20.1

## Summary

The matrix is regenerated from go-profinet v0.34.0: 401 checks, 383 pass,
0 fail, 5 n/a, 13 known differences (v0.20.1's: 402, 383, 0, 5, 14). The
images are those of v0.20.1; no adapter changed.

## Changes

### Changed

- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated with `make matrix` from
  go-profinet v0.34.0 (`1cb1b9a`) with the images of this repository's
  v0.20.1: Interop run 49155680488 and Kernel MRP run 49155683584 of
  go-profinet, both successful (48 result files; the Interop run's
  TestMRP*_mrp.json, n/a on a kernel without bridge MRP, left out, as
  go-profinet's Matrix step does).
- **versions.yaml**: `interop_version` 0.20.2.

Compared with v0.20.1's matrix by row, every check has the same outcome,
except:

- **Not observed (1)**: umrp's known difference "MRA: umrp MRA as a client
  keeps taking the manager role back" in `TestMRPAuto/umrp/peer-best`.
  The check records it only when it sees the umrp client reclaim the
  manager role within a 3 s window of the settled ring; in this run it did
  not, while the same umrp behaviour was recorded in
  `TestMRPAuto/umrp/go-profinet-best`. It is umrp's behaviour, timing
  dependent, not a change of go-profinet or of the umrp image; its ID
  stays in matrix/ids.tsv.

### Breaking

None.

---

## v0.20.1

**Date:** 2026-12-08
**Previous release:** v0.20.0

## Summary

The matrix is regenerated with pnio-rs v0.2.0: 402 checks, 383 pass,
0 fail, 5 n/a, 14 known differences (v0.18.0's: 376, 355, 0, 7, 14).

## Changes

### Changed

- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated with `make matrix` from
  go-profinet v0.33.0 (`69e6470`) with the images of this repository's
  v0.20.0: Interop run 48169238210 and Kernel MRP run 48169245332 of
  go-profinet, both successful (49 result files; the Interop run's
  TestMRP*_mrp.json left out, as go-profinet's Matrix step does).
- **versions.yaml**: `interop_version` 0.20.1.

Compared with v0.18.0's matrix by stable ID:

- **Added (29, all pass)**: pnio-rs v0.2.0's DCP Get, Set NameOfStation
  and back, Signal and ResetToFactory (7), LLDP neighbor with the PNIO
  PortStatus and ChassisMAC TLVs (3), PDPortDataReal and PDRealData (2);
  the first-output campaign against p-net (6) and pnio-rs (7); p-net's
  0x8029 answer decoded; profinet-rs reading go-profinet's 0x8029 before
  its takeover, its safe shutdown without errors, and tshark decoding
  go-profinet's 0x8029 answer.
- **Changed (1)**: profinet-rs's safe output image read back (0x8029)
  goes from n/a to pass: go-profinet v0.33.0 serves 0x8029.
- **Removed (3)**: pnio-rs's n/a "DCP Get/Set NameOfStation/Signal/Reset",
  replaced by the seven DCP checks; profinet-rs's "safe shutdown: no error
  besides the 0x8029 reads answered with invalid index" and "ran its safe
  shutdown to the end and exited unverified", replaced by the 0x8029
  checks above (announced in v0.18.0's notes). Their IDs stay in
  matrix/ids.tsv for older results.

### Breaking

None.

---

## v0.20.0

**Date:** 2026-12-08
**Previous release:** v0.19.0

## Summary

pnio-rs v0.2.0's LLDP and PDEV records are tested: its capability
document declares `lldp`, and the matrix gets IDs for go-profinet's new
checks of them.

## Changes

### Added

- **matrix/ids.tsv**: `TestPnioRsLLDP` (LLDP neighbor, PNIO PortStatus
  TLV, PNIO ChassisMAC TLV) and two `TestPnioRsController` checks
  (PDPortDataReal 0x802A and PDRealData 0xF841 decoded). In a local run of
  go-profinet against the v0.19.0 images all pass: pnio-rs announces
  `port-001.pnio-dut` with its MAC as ChassisMAC, and both records decode
  with port 0x8001.

### Changed

- **adapters/pnio-rs**: the capability document declares `lldp: true`.
- **docs/INTEROPERABILITY.md**: pnio-rs's LLDP and PDEV records.
- **versions.yaml**: `interop_version` 0.20.0.

### Notes

- The matrix (docs/MATRIX.md) is still v0.18.0's; the new checks join it
  when it is regenerated from go-profinet's Interop workflow.

### Breaking

None.

---

## v0.19.0

**Date:** 2026-12-08
**Previous release:** v0.18.0

## Summary

Upstream bumps: pnio-rs v0.1.0 → v0.2.0 and the debian:trixie-slim digest.
pnio-rs v0.2.0 answers DCP Get, Set NameOfStation, Signal and
ResetToFactory; its capability document says so and the matrix gets IDs
for go-profinet's checks of them.

## Changes

### Changed

- **pnio-rs** v0.1.0 (`798500c`) → v0.2.0
  (`60ac7651495c10dc68a69c1680535ad868f83e94`): adapters/pnio-rs,
  versions.yaml, README.md, THIRD_PARTY_NOTICES.md. Its capability
  document declares `dcpGet`, `dcpSetName`, `dcpSignal` and `dcpReset`.
  go-profinet's pnio-rs tests (`TestPnioRsController`, `TestPnioRsDCP`,
  `TestPnioRsReparameterize`, `TestFirstOutputPnioRs`) pass against the
  v0.2.0 image in a local run; `TestPnioRsDCP` extended with Get, Set
  NameOfStation and back, Signal and ResetToFactory, all passing.
- **debian:trixie-slim** digest `a72b4433de1c` → `8aa5a7bf5a19`
  (adapters/tshark, own/go-profinet, versions.yaml); tshark stays
  4.4.19-0+deb13u1.
- **matrix/ids.tsv**: seven IDs `pniorsdcp.*` for the new DCP checks. The
  ID of the former n/a row stays for older results.
- **versions.yaml**: `interop_version` 0.19.0.

### Notes

- The matrix (docs/MATRIX.md) is v0.18.0's, generated with pnio-rs v0.1.0;
  it is not regenerated here.
- pnio-rs v0.2.0 also sends LLDP and serves PDEV records; not tested here,
  so `lldp` stays false.

### Breaking

None.

---

## v0.18.0

**Date:** 2026-12-08
**Previous release:** v0.17.0

## Summary

profinet-rs's quiet-network tick becomes an option that every result
reports (contract 1.8), its Control/Signal gets a waiver, and the matrix is
regenerated with profinet-rs: 376 checks, 355 pass, 0 fail, 7 n/a, 14
known differences. Compared with v0.16.2's matrix by stable ID, no outcome
changed and none was removed; the 38 added rows are profinet-rs's.

## Changes

### Added

- **Contract 1.8** (docs/CONTAINER_CONTRACT.md): `--capture-tick-ms N` for
  the profinet-rs `controller` and `dcp` (default 20, 0 turns the tick
  off), and `captureTick` (`active`, `intervalMs`, `frames`, `error`) in
  each of their documents. The tick is a compatibility measure of the
  adapter, not of profinet-rs: it does not reach the peer, but it wakes
  profinet-rs's libpcap reads, so quiet-network and startup-latency
  findings with profinet-rs are qualified by it.
- **tests/known-differences.tsv**: `profinet-rs-signal-value`. profinet-rs
  sends Control/Signal with BlockQualifier 0x0001 and a duration in 100 ms
  units as SignalValue (0x001E). Wireshark's dissector names one value,
  0x0100 "Flash Once", which profinet-py sends and calls the only value
  IEC 61158-6-10 defines. Likely a profinet-rs encoding defect; the
  standard is not public and was not read, so this is a waiver, not a
  verdict.

### Changed

- **matrix/ids.tsv**: go-profinet's profinet-rs checks are stricter. The
  device applies A5, then the safe image as its last output (ordered). The
  IOCARSingle closes by release after it. The only errors are the 0x8029
  reads answered with invalid index, and profinet-rs exits 1, not killed.
  The capture shows Connect < Write < PrmEnd with one ARUUID. The
  unordered output check and the bare 0x8029-error check are gone (never
  published). IDs for the checks of go-profinet's next release, which
  serves 0x8029: profinet-rs reads it before its takeover, a shutdown
  without errors, tshark decoding go-profinet's 0x8029 answers, and p-net's
  0x8029 answer decoded (`TestPnetController`).
- **matrix/ids.tsv**: IDs for go-profinet's first-output campaign,
  `TestFirstOutputPnet` and `TestFirstOutputPnioRs`. go-profinet's
  controller holds its outputs back 1 s, 3 s (with record reads) and 12 s
  after the ApplicationReady; the checks are named `firstoutputpnet.*` and
  `firstoutputpniors.*`. They are not in this matrix: the tests come with
  go-profinet's next release.
- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated with `make matrix` from
  go-profinet `ed3a01b` (v0.32.0 plus its profinet-rs tests; the library
  is v0.32.0's), dispatched with `interop_ref=fix/profinet-rs-evidence`
  (`e0a8cc8`, this release's images): Interop run 48075280222 and Kernel
  MRP run 48075286696, both successful (45 result files; the Interop run's
  TestMRP*_mrp.json left out as go-profinet's Matrix step does).
- **versions.yaml**: `interop_version` 0.18.0, `contract_version` 1.8.

### Notes

- The matrix's source line names the branch commit `e0a8cc8`: the images
  of this release are built from the same adapter sources; this release
  adds the matrix and these notes.
- go-profinet does not serve RecordOutputDataObjectElement (0x8029), so
  profinet-rs's safe shutdown stays unverified (n/a).

### Breaking

None. Contract 1.8 adds an option and a report member; a 1.7 consumer sees
no change.

---

## v0.17.0

**Date:** 2026-12-08
**Previous release:** v0.16.2

## Summary

A new adapter, `profinet-rs`: the IO-Controller and DCP tool of
[pasrom/profinet-rs](https://github.com/pasrom/profinet-rs), a Rust port of
profinet-py (GPL-3.0-only), built locally from a pinned commit of main.
It is **not an independent engine**: its wire behaviour follows profinet-py
and its golden vectors are generated with profinet-py. It is a peer for
what it does differently (docs/INTEROPERABILITY.md): one
ExpectedSubmoduleBlockReq per slot, a submodule without process data as a
zero-length input, IOCS placement, RejectDCPsetRequests in the IO AR and
the Device-Access AR, parameterisation records before PrmEnd. Contract
1.7 adds the adapter's `controller` and `dcp`, the capability
`upstream.derivedFrom` and the feature `rejectDCPSet`. The matrix is not
regenerated.

## Changes

### Added

- **adapters/profinet-rs**: profinet-rs 0.6.0 at
  `c9b6f155338941d2c88710f99aa5e381c393229c` (main, 2026-12-01, after the
  tag v0.6.0: the Connect and IOCR layout of IEC 61158-6-10 and
  RejectDCPsetRequests came after it), built with Rust 1.93.0 (its
  `rust-toolchain.toml`) on `rust:1.93.0-bookworm` pinned by digest. The
  adapter (Python) drives profinet-rs's `discover --json`, its `serve`
  line protocol (11) for records and the cyclic AR, `read --implicit`,
  and its DCP `--json` answers. It refuses no `serve` protocol silently: a
  hello line of another protocol fails the step.
- **Quiet-network tick**: profinet-rs's libpcap reads (immediate mode,
  1 ms timeout) returned only when a later frame arrived on the harness's
  veth network (Docker Desktop's linuxkit kernel 7.0; Debian's libpcap
  1.10.3 and 1.10.5), so a DCP Identify answered once waited for ever.
  The adapter sends a PROFINET frame (FrameID 0xFFFF) to its own MAC every
  20 ms; profinet-rs's capture sees it as outgoing, and a capture at the
  peer shows none of them.
- **Contract 1.7** (docs/CONTAINER_CONTRACT.md): sections `controller`
  (profinet-rs) and the `dcp` row of profinet-rs; `upstream.derivedFrom`;
  feature `rejectDCPSet`. schemas/capabilities.schema.json has both.
- **versions.yaml**: the `profinet-rs` entry (`independent_engine: false`,
  `derived_from: profinet-py`), the base image `rust-1.93`.
- **matrix/ids.tsv**: stable IDs for the checks of go-profinet's
  `TestProfinetRsController`, `TestProfinetRsRejectDCPSet` and
  `TestProfinetRsDCP`, so that the next matrix regeneration can take them.
- **scripts/latest-upstream.py**: profinet-rs is compared with the head of
  main (as mrp is).

### Changed

- **scripts/matrix-to-results.py**: an implementation whose versions.yaml
  entry says `independent_engine: false` is reported with
  `"independent": false` (profinet-rs), as OT Fabric's own image and the
  p-net profile variant are.
- Makefile (`ADAPTERS`, `COMMIT_PINNED`), scripts/check-versions.sh,
  scripts/check-contract.sh, the CI, Release and Upstream candidates
  workflows, README.md, AGENTS.md, THIRD_PARTY_NOTICES.md and
  docs/INTEROPERABILITY.md list the adapter.
- **versions.yaml**: `interop_version` 0.17.0, `contract_version` 1.7.

### Notes

- Evidence so far: go-profinet's three profinet-rs tests (a go-profinet
  branch, not yet on main) passed three times in a row against this image
  on Docker Desktop (arm64). The matrix is regenerated from a full
  go-profinet run once that branch is merged; that regeneration adds the
  waiver for profinet-rs's Control/Signal (BlockQualifier 0x0001,
  SignalValue 0x001E; profinet-py sends 0x0100) to
  tests/known-differences.tsv, which may list only waivers the committed
  matrix uses.
- profinet-rs reads RecordOutputDataObjectElement (0x8029) before it
  drives outputs and after its safe shutdown. A device that does not
  serve it makes profinet-rs refuse the takeover or report an unverified
  safe shutdown; `--tolerate-missing-io-records` lets it go on.

### Breaking

None. Contract 1.7 adds an adapter, a capability member and a feature; a
1.6 consumer sees no change.

---

## v0.16.2

**Date:** 2026-12-01
**Previous release:** v0.16.1

## Summary

The matrix is regenerated from a complete run against this harness's
images (v0.16.1, tshark 4.4.19), the run v0.16.1 deferred. No image,
adapter, contract (1.6) or scenario changes.

## Changes

### Changed

- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated with `make matrix` from
  go-profinet `main` at 580cbf1 (v0.28.1), dispatched with
  `interop_ref=v0.16.1`: the Interop workflow,
  [run 46638584797](https://github.com/otfabric/go-profinet/actions/runs/46638584797),
  and the Kernel MRP workflow,
  [run 46638590161](https://github.com/otfabric/go-profinet/actions/runs/46638590161),
  both successful. 42 result files: the Interop run's 41 without its 4
  `TestMRP*_mrp.json` (n/a on hosted runners), and the 5 of the Kernel MRP
  run. `sut` is v0.28.1 (580cbf1); `contractVersion` 1.6.
  - **Compared with v0.15.0's matrix** by stable ID (341 rows, now 338):
    no outcome changed, none added, 3 removed:
    `profinetpy{controller,reparameterize,api}.tshark-pnio-cm-trailing-stray-characters`,
    known differences that Wireshark 4.4.19 no longer reports (v0.16.1,
    Evidence). The deviation itself is still recorded by go-profinet's own
    I&M1 check (`profinet-py-im1-block-length`, unchanged). Now 319 pass,
    0 fail, 6 n/a, 13 peer deviations; profinet-py has 1 deviation (was 4).
  - The stable IDs of the three rows stay in matrix/ids.tsv (IDs are
    permanent).
- **versions.yaml**: `interop_version` 0.16.2.
- Includes own/go-profinet built against go-profinet v0.28.1 (#49); the
  own image is not part of a harness release.

### Breaking

None.

---

## v0.16.1

**Date:** 2026-12-01
**Previous release:** v0.16.0

## Summary

The tshark decoder moves from Wireshark 4.0.17 (Debian bookworm) to
4.4.19 (Debian trixie, `4.4.19-0+deb13u1`), now pinned by its exact Debian
version. The contract, the other adapters, the scenarios and the matrix
are unchanged. p-net gets no Security Class 1 peer: the only public tree
with it cannot be built (below).

## Changes

### Changed

- **tshark**: built on the `debian-trixie` base image
  (`debian:trixie-slim@sha256:a72b4433…b6b2`, already in `versions.yaml`)
  with `tshark`, `wireshark-common` and `libwireshark18` at exactly
  `ARG UPSTREAM_VERSION=4.4.19-0+deb13u1`; the build fails when the
  archive no longer has that version, and `scripts/check-versions.sh`
  compares it with `versions.yaml`. Before, the image installed whatever
  bookworm shipped. The image carries Debian's copyright file under
  `/licenses/tshark`. Wireshark 4.4 also decodes the SNMP control block of
  the CIM records (`pn_io.snmp_control`, `pn_io.snmp_read_community_name`,
  `pn_io.snmp_write_community_name`), which 4.0.17 did not.
- **tshark adapter**: 4.4 prints its version with a trailing period
  (`TShark (Wireshark) 4.4.19.`); `version` in `check`, `fields` and
  `print-capabilities` no longer includes it.
- `scripts/latest-upstream.py` looks tshark up in trixie and compares the
  whole Debian version; `make candidate-tshark`, the candidate workflow,
  README.md and THIRD_PARTY_NOTICES.md say how tshark is pinned now.

### Not added

- **p-net with Security Class 1.** The first public p-net tree with it is
  `public/v2.0.0` (`67301c5fc7cf2fb78aaf73ebd95ec2a89a3e7766`,
  2026-11-24): `PNET_OPTION_SECURITY_LEVEL_1`, RejectDCPsetRequests in
  `src/common/pf_dcp.c` and the CIM SNMP records in `src/device/pf_cim.c`
  and `src/common/pf_snmp.c`. It is an evaluation tree without CMake files,
  `src/ports` (the platform layer, including the `pnal_snmp_configure()`
  that the option needs) or `samples/pn_dev`, and its release has no
  evaluation binaries; `public/v1.0.4` has binaries but no Security
  Class 1. The p-net pin stays at `ea5e5540`; go-profinet's RejectDCPSet
  and CIM SNMP have no independent peer here (docs/INTEROPERABILITY.md).

## Evidence

- The 11 captures in go-profinet's `testdata/captures` (DCP, PNIO-CM,
  LLDP of real devices): `check` and `fields` give the same frames,
  protocols, malformed frames, expert infos and field values with 4.0.17
  and 4.4.19, except that one non-PROFINET UDP datagram is now labelled
  `UDP/XML`.
- go-profinet's Interop workflow (go-profinet `main` at `fdbf3c1`)
  dispatched against this tree (`0d4a44e`):
  [run 46535117518](https://github.com/otfabric/go-profinet/actions/runs/46535117518),
  success; the image build logged `TShark (Wireshark) 4.4.19.`. Its
  matrix has no tshark failure: 19 tshark rows pass (the 3 others of the
  committed matrix are the MRP captures of the Kernel MRP workflow, which
  hosted runners do not run), the 10 tshark/scapy rows pass with 2 known
  differences, every `fields` row passes.
- Two decoder differences in that run: the DHCP option 12 deviation
  (`tshark-dhcp-option-12`) is unchanged in 4.4.19, and
  `tests/known-differences.tsv` now cites 4.4.19's source
  (`packet-pn-dcp.c` at `bb1640e3`, lines 1277-1335, the `default` case);
  4.4.19 no longer reports "Trailing stray characters" for profinet-py's
  58-octet I&M1 block (the three PNIO-CM rows of `TestProfinetPyController`,
  `TestProfinetPyReparameterize` and `TestProfinetPyAPI`). The deviation
  itself is still recorded, by go-profinet's own I&M1 check
  (`profinet-py-im1-block-length`, unchanged). docs/MATRIX.md is not
  regenerated here: the next matrix run (with Kernel MRP) does that.

---

## v0.16.0

**Date:** 2026-11-30
**Previous release:** v0.15.1

## Summary

OT Fabric's own image, `profinet-interop-otfabric` (own/go-profinet), is
brought back in line with go-profinet's interop node (`interop/otfnode`)
of v0.26.0: its controller reads and writes records of any API and
reports how many distinct input data it saw. Contract 1.6 adds both to
the section `otfabric`. No reference image, adapter, scenario or matrix
row changes; the own image is not part of a harness release and is
published by hand afterwards.

## Changes

### Added

- **Contract 1.6** (docs/CONTAINER_CONTRACT.md, section `otfabric`): the
  controller's `--read`, `--write` and `--implicit` take `API@` before the
  record address (`0x4E01@1:1:0x7000`; API 0 without it), and the
  entries of `records` and `implicit` name `api` when it is not 0; each
  entry of `inputs` has `values`, the distinct input data seen while the
  AR ran (sampled every 50 ms). The section now also lists `implicit` in
  the report and documents the entries of `records`, `implicit` and
  `inputs`.

### Changed

- **own/go-profinet**: `main.go` and `flags_test.go` are copied again from
  `interop/otfnode` of go-profinet v0.26.0, which took the `API@` prefix
  and `values` in go-profinet #115 (v0.23.0); the adapter had stayed at
  the node of v0.22. `diff` against v0.26.0 now shows only the documented
  differences: the package comment, the command dispatch (`contract.go`,
  without the node's `mrp` command) and `notify`. `TestParseRecord` (from
  the node) runs in the image build.
- **own/go-profinet/README.md**: names the copied files, the release they
  come from and every difference, so that its claim "copied unchanged
  apart from" is true (it named only `notify`).
- **Policy 1.7** (`.otfabric/policy.yaml`, AGENTS.md): from 1.6. Policy
  1.7 adds only the review rules SEC-R02 and OBS-R02, which the
  interoperability profile does not apply (n/a in otfabric/engineering
  profiles/interoperability.yaml); `otfabric-policy` v1.7.0 reports the
  repository compliant. The Policy workflow runs the checker at v1.7.0
  (was v1.6.1).
- **versions.yaml**: `interop_version` 0.16.0, `contract_version` 1.6.
- The matrix is not regenerated: `matrix/interop-result-v1.json` keeps
  `contractVersion` 1.5, the contract of the images it was produced with.

### Breaking

None. Contract 1.6 adds options and report fields; a 1.5 consumer sees no
change, and a record address without `API@` means what it did.

---

## v0.15.1

**Date:** 2026-11-30
**Previous release:** v0.15.0

## Summary

OT Fabric's own image, `profinet-interop-otfabric` (own/go-profinet),
builds against go-profinet v0.26.0 (go.mod was at v0.14.1). The image is
not part of a harness release and no reference image, adapter, contract
(1.5), scenario or matrix row changes; this release records the move.

## Changes

### Changed

- **own/go-profinet**: go.mod and go.sum require go-profinet v0.26.0
  (was v0.14.1), the version the Own stack workflow builds as the latest
  release; the adapter's sources are unchanged and build, vet and test
  against it. What the go-profinet releases mean for the image's roles:
  - `device`: still accepts any IO-Controller, DCP Set and Reset (it sets
    neither `device.Config.Authorize` nor a DCP `Policy.Authorize`, which
    go-profinet v0.26.0 added for policy 1.7). Its LLDP TTL is 21 s (was
    20 s, v0.25.0); a repeated identical diagnosis raises no second alarm
    and a maintenance diagnosis' AlarmSpecifier advertises no fault
    (v0.25.0); a DCP Set of an IP parameter longer than 12 octets is
    refused (v0.25.0); fragmented RPC calls in mixed byte order are
    refused (v0.25.0).
  - `controller`: `OnAlarm` and `OnState` run guarded (v0.26.0): a
    callback that panics is logged and the alarm acknowledged, instead of
    ending the process. `notify` still wakes the alarm wait without
    blocking, as `OnAlarm` must not block.
  - Alarm endpoints (both roles, v0.25.0): a DATA PDU that never left
    gives its sequence number back, and none is sent after a timed-out
    one.
- **versions.yaml**: `interop_version` 0.15.1.

### Breaking

None.

---

## v0.15.0

**Date:** 2026-11-24
**Previous release:** v0.14.0

## Summary

A separately identified p-net variant for controller-side profile
records: `make image-pnet-profile` builds `profinet-interop-pnet-profile`,
p-net extended by OT Fabric so that its stack gives the subslot profile
indexes 0xB000-0xBFFF to the application and its sample keeps a 16-octet
record 0xB600. Unmodified p-net refuses them, so the variant is not the
reference and is not counted as independent: results against it show that
a controller exchanges profile records with this extended stack, not how
p-net handles them. The default p-net image and `make images` are
unchanged. The matrix is regenerated from go-profinet's run with the new
scenario: 341 rows, 319 pass, 0 fail, 6 n/a, 16 peer deviations.

## Changes

### Added

- **Image variant** `profinet-interop-pnet-profile` (`make
  image-pnet-profile`, adapters/pnet with `--build-arg
  PROFILE_RECORDS=1`): `adapters/pnet/profile-records.sh` changes five
  lines of the stack (`pf_cmrpc.c`, `pf_cmwrr.c`, `pf_fspm.c` twice,
  `pf_cmrdr.c`; a Read Implicit, which has no AR, is not changed) and 19
  of the sample; every substitution must match once or the build fails.
  `PF_IDX_USER_MAX` and the other index classes are unchanged. Every p-net
  image records `/licenses/p-net/VARIANT` and `CHANGES.diff` (the full
  local diff of the tree).
- **versions.yaml**: implementation `pnet-profile` (same tree as `pnet`).
  `scripts/matrix-to-results.py` maps the peer "p-net, profile-records
  variant" to it and marks it `independent: false`.
- **Stable IDs** (matrix/ids.tsv): 18, for go-profinet's `TestPnetProfile`
  (suite `pnetprofile`): 0xB600 written before PrmEnd and in Data in API
  0x4E01 and read back; undeclared profile indexes 0xB000 and 0xBFFF and
  a write of the wrong length refused by the application; 0x7FFF and
  0xAFFF answered as unmodified p-net answers them; a Read Implicit of
  0xB600 refused; tshark's addressing fields and payloads of every 0xB600
  request and answer.

### Changed

- docs/INTEROPERABILITY.md: the variant and its evidence; the pinned tree
  crashes on a Read Implicit of a user record (fixed upstream after it:
  rtlabs-com/p-net #594, c752521) and of 0xC000.
- **versions.yaml**: `interop_version` 0.15.0 (#40 left it at 0.14.0, and
  the first Release run stopped at that check; nothing was tagged).
- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated from the Interop and Kernel
  MRP workflows of go-profinet run 45319782558 (2026-11-24), on PR #122
  at d3fc3c9, against this release's images (7453c49, the tree of
  fa732df). `sut` is v0.22.1-8-gd3fc3c9.
  - **Compared with v0.14.0's matrix** by stable ID (323 rows, now 341):
    none removed, no outcome changed, 18 added (`pnetprofile`), all pass.
    The peer "p-net, profile-records variant" is the implementation
    `pnet-profile`, `independent: false`.

### Breaking

None.

---

## v0.14.0

**Date:** 2026-11-24
**Previous release:** v0.13.0

## Summary

New scenarios with non-zero APIs, against both independent peers:
identification of a slot (0xC001) and a subslot (0x8001) in API 0x4E01
and in API 0, and profile records (0xB600, 0xB900) of a submodule in API
0x4E01 on go-profinet's device, read and written by profinet-py. No image,
adapter or contract change (contract 1.5). The matrix is regenerated from
go-profinet's run with the new scenarios: 323 rows, 301 pass, 0 fail,
6 n/a, 16 peer deviations.

## Changes

### Added

- **Stable IDs** (matrix/ids.tsv): 19, for go-profinet's `TestPnetAPI`
  (5: 0xC001 and 0x8001 in APIs 0x4E01 and 0, and tshark's fields of
  those requests) and `TestProfinetPyAPI` (14: the same identification
  reads against go-profinet's device; 0xB600 read, written and read back;
  reads of it in APIs 0 and 0x4E02, a write of read-only 0xB900 and a
  write of the wrong length refused; both records unchanged afterwards;
  tshark's fields of the write and of the identification requests).

### Changed

- docs/INTEROPERABILITY.md: p-net answers an identification read that
  matches no submodule with a record of no data (`pf_put_real_ident_data`);
  profinet-py carries profile records as generic records.
- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated from the Interop and Kernel
  MRP workflows of go-profinet run 45295645172 (2026-11-24), on PR #118 at
  18d3fdb, against this release's images (2cbeb2d; the images are those
  of v0.13.0). `sut` is v0.22.1-4-g18d3fdb.
  - **Compared with v0.13.0's matrix** by stable ID (304 rows, now 323):
    none removed, no outcome changed, 19 added, all pass.

### Breaking

None.

---

## v0.13.0

**Date:** 2026-11-23
**Previous release:** v0.12.1

## Summary

The profinet-py adapter reads and writes records of any API, so
go-profinet's IO-Device can be tested against an independent controller
with a submodule in API 0x4E01. Contract 1.5 adds the two options. The
matrix is regenerated from go-profinet's run with `TestProfinetPyAPI`:
304 rows, 282 pass, 0 fail, 6 n/a, 16 peer deviations.

## Changes

### Added

- **profinet-py adapter** (adapters/profinet-py/adapter.py): `controller
  --write [API@]SLOT:SUBSLOT:INDEX:HEX` and `--read
  [API@]SLOT:SUBSLOT:INDEX`, run in the order given after slot discovery
  and before the cyclic AR, through profinet-py's own `read` and `write`
  with their `api` argument. profinet-py is unchanged.
- **Contract 1.5** (docs/CONTAINER_CONTRACT.md): the two options; steps
  `write SPEC` and `read SPEC`.
- **Stable IDs** (matrix/ids.tsv): 16 for go-profinet's `TestProfinetPyAPI`
  (suite `profinetpyapi`).

### Changed

- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated from the Interop and Kernel
  MRP workflows of go-profinet run 45285158695 (2026-11-24), on PR #116
  at a1d1b9b, whose tree is that of its merge commit 6cde841, against this
  release's images (e5b6dcc). `sut` is v0.22.1-2-ga1d1b9b.
  - **Compared with v0.12.1's matrix** by stable ID (288 rows, now 304):
    none removed, no outcome changed, 16 added, all `TestProfinetPyAPI`'s:
    15 pass and the I&M1 deviation below.
- **Waiver** `profinet-py-im1-block-length` covers `TestProfinetPyAPI`
  too: its capture carries the same I&M1 write.
- docs/INTEROPERABILITY.md: profinet-py's support of non-zero APIs, and
  its slot discovery that reads API 0 only.

### Breaking

None. Contract 1.5 adds options; a 1.4 consumer sees no change.

---

## v0.12.1

**Date:** 2026-11-23
**Previous release:** v0.12.0

## Summary

The matrix is regenerated from go-profinet's run with the three checks
`TestPnetAPI` gained after v0.12.0's matrix was made. Their stable IDs
are already in v0.12.0. The run has 267 pass, 0 fail, 6 n/a and 15 peer
deviations. Nothing else changed: no image, adapter, stable ID or
contract change (contract 1.4).

## Changes

### Changed

- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated from the Interop and Kernel
  MRP workflows of go-profinet run 45278328978 (2026-11-23).
  - **Revision.** The run tested PR #115 at 97f3d34. That commit is
    v0.22.1 plus `TestPnetAPI` and otfnode's `API@` record addresses. The
    matrix records `sut` v0.22.1-4-g97f3d34.
  - **Harness.** `interopVersion` 0.12.0 and `gitSha` 5df5a27 name the
    profinet-interop that produced the results. This release changes only
    the matrix, so its images are those of v0.12.0.
  - **Merging the two workflows:** as in v0.11.1 and v0.12.0. The MRP
    scenarios of `mrp` come from the Kernel MRP job, and the Interop job's
    n/a placeholders for them were dropped.
- **Comparison with v0.12.0's matrix (285 rows, now 288).** Rows were
  compared by stable ID.
  - **Removed rows:** none.
  - **Outcome changes:** none.
  - **Added (3, all pass):**
    - `pnetapi.inputs-of-the-submodule-in-api-0x4e01-iops-good-changing`:
      the IO module's input in API 0x4E01 (slot 1, subslot 1). Its IOPS is
      good and its data changed while the AR ran (40 distinct values; p-net's
      sample application counts it up).
    - `pnetapi.tshark-fields-records-123-and-124-in-api-0x4e01-slot-1-subslot-1`:
      tshark decodes API 0x4E01, slot 1, subslot 1 in every request and
      response of the records written and read.
    - `pnetapi.tshark-fields-connect-request-names-apis-0-and-0x4e01`:
      the Connect request names APIs 0 and 0x4E01.

### Added

Nothing.

### Breaking

None. The result files keep schema 1.0 and contract 1.4. Consumers that
read the matrix see three more pass rows and the new `sut`.

---

## v0.12.0

**Date:** 2026-11-23
**Previous release:** v0.11.1

## Summary

The p-net image serves a second API, so go-profinet can be tested against
an independent device with a submodule in API 0x4E01. That makes records,
APIData, RealIdentificationData and cyclic data in a non-zero API part of
the matrix. The contract is unchanged (1.4).

## Changes

### Added

- **Stable IDs** (matrix/ids.tsv): 17 for go-profinet's `TestPnetAPI`
  (suite `pnetapi`).
- **Waiver** (tests/known-differences.tsv):
  `pnet-read-unknown-api-no-status`. p-net answers a Read in an API it
  does not have with an RPC response without NDR data, so no PNIOStatus
  (`pf_cmrpc_rm_read_ind`, ea5e554).

### Changed

- **p-net image** (adapters/pnet/Dockerfile):
  - built with `PNET_MAX_API=2` (the default is 1);
  - one patch of the sample application: its I/O calls pass the API each
    slot was plugged in instead of API 0. Without it, an AR with a
    submodule of another API never reaches ApplicationReady.

  The stack is unchanged. The build fails if the sample's code no longer
  matches the patch. The API-0 scenarios are unaffected: go-profinet's
  `TestPnetController` passes against the new image.
- **Matrix**: regenerated from go-profinet PR #115 at 1d2b17d (v0.22.1
  with `TestPnetAPI`) against this release's images, Interop and Kernel
  MRP run 45270931304. 285 rows: 264 pass, 0 fail, 6 n/a, 15 peer
  deviations (v0.11.1: 272 rows, 252 pass, 14 peer deviations). The 13
  new rows are p-net's: 12 pass and the deviation above.

### Breaking

None. The image's behaviour in API 0 is unchanged; the contract is 1.4.

---

## v0.11.1

**Date:** 2026-11-23
**Previous release:** v0.11.0

## Summary

The matrix is regenerated from go-profinet v0.22.0's interop run against
profinet-interop v0.11.0. It replaces the v0.8.1 results of 2026-11-12.
The run has 252 pass, 0 fail, 6 n/a and 14 peer deviations. Nothing else
changed: no image, adapter, stable ID or contract change (contract 1.4).

## Changes

### Changed

- **Matrix** (docs/MATRIX.md, matrix/results.json,
  matrix/interop-result-v1.json): regenerated from the Interop and Kernel
  MRP workflows of go-profinet run 45200308175 (2026-11-23).
  - **Revision.** The run tested PR #109 at
    417e5130dcd18ee109f8089d50326964946f9e1f. That commit's tree (033544e)
    is the tree of the v0.22.0 release commit e7313fc. The matrix records
    `sut` v0.22.0 at 417e513.
  - **Harness.** `interopVersion` 0.11.0 and `gitSha` 55504fc name the
    profinet-interop that produced the results. This release changes only
    the matrix, so its images are those of v0.11.0.
  - **Implementations.** scapy is 2.8.0, the version pinned since v0.10.0.
    The old matrix recorded 2.6.1. Every other peer revision is unchanged.
  - **Merging the two workflows.** The Interop job has no MRP-capable
    kernel, so the MRP scenarios of the kernel-only peer `mrp` come only
    from the Kernel MRP job. Those scenarios are TestMRPAuto/mrp (both
    variants), TestMRPOtfClient/mrp, TestMRPOtfManager/mrp and
    TestMRPRingFaults/mrp. The Interop job's n/a placeholders for them
    ("the Docker host's kernel does not accept an MRP instance") were
    dropped. The previous matrix was built the same way.
- **Comparison with the previous matrix (268 rows, now 272).** Rows were
  compared by test, peer and feature, and by stable ID.
  - **Duplicates:** none.
  - **Removed rows or stable IDs:** none. Every historical scenario is still
    present, including all 31 pass and 1 n/a of `mrp`.
  - **Outcome changes:** none. The same 6 rows are n/a and the same 14 rows
    are peer deviations.
  - **Added (4, all pass)**, from features of go-profinet v0.21.0 and
    v0.22.0 whose stable IDs came with profinet-interop v0.10.0 and
    v0.11.0:
    - `pnetcontroller.apidata-0xf821-in-the-ar-decoded`
    - `pnetcontroller.apidata-0xf821-by-readimplicit-decoded`
    - `codecdecoders.tshark-fields-codecs-pcap-apidata-apis`
    - `codecdecoders.tshark-fields-codecs-pcap-profile-record-write`
  - **Detail changes in classified rows:** only the measured count in the
    two `umrp-mra-takes-manager-back` peer deviations. TestMRPAuto/umrp has
    two variants: go-profinet-best went from 20 to 12 role changes in 3 s,
    and peer-best from 12 to 14. These are counts of a timing-dependent
    behaviour. The deviation and its evidence are unchanged.
  - **Waiver evidence:** the scapy links point at the pinned 2.8.0 source
    (e2e35c0). They no longer point at 2.6.1.

### Added

Nothing.

### Breaking

None. The result files keep schema 1.0 and contract 1.4. Consumers that
read the matrix see four more pass rows and the new `sut`.

---

## v0.11.0

**Date:** 2026-11-23
**Previous release:** v0.10.0

## Summary

A stable ID for go-profinet's check of a Write of a record in the profile
index range 0xB000-0xBFFF, as tshark decodes it. No image, adapter or
contract change (contract 1.4).

## Changes

### Added

- **Stable ID** (matrix/ids.tsv)
  `codecdecoders.tshark-fields-codecs-pcap-profile-record-write`: the
  values tshark's `fields` decodes from go-profinet's Write of record
  0xB600 in API 0x4E01 (API, slot, subslot, index, RecordDataLength 16),
  with a display filter that matches the frame only when its last 16
  octets are the record's data, which Wireshark's dissector shows as user
  data of the profile range. It is wire-format evidence only: no image
  here accepts such a record (p-net hands the application only indexes
  up to 0x7FFF).

### Not changed

- The images, the adapters and the contract (1.4).
- The committed matrix (docs/MATRIX.md, matrix/results.json) is still the
  one from go-profinet v0.8.1; it does not hold the new check.

---

## v0.10.0

**Date:** 2026-11-23
**Previous release:** v0.9.2

## Summary

A GSDML corpus: a manifest of 191 public GSDML files and archives and a
tool that downloads them into a local cache (docs/CORPUS.md); no vendor
file is committed or published. Contract 1.4: tshark's `fields` command
reports the values it decodes, so that a consumer can check what a frame
says, not only that it is well formed. Stable IDs for go-profinet's
APIData (index 0xF821) checks. The tshark image changes (the adapter
script); the other images are unchanged.

## Changes

### Added

- **`corpus/manifest.jsonl`**: 132 artifacts in 32 GitHub repositories
  (130 GSDML files, 2 zip archives), each pinned to a commit and verified
  by its git blob ID, and 59 open vendor downloads (58 zip archives),
  verified by a SHA-256 recorded on the first fetch: 58 have one, the
  Universal Robots file (`vendor-43e8ff6206bb`) none, its URL answered 403.
- **`corpus-fetch`** (`make corpus-fetch`, Go standard library only):
  downloads into `$XDG_CACHE_HOME/otfabric/gsdml-corpus`, verifies every
  artifact, extracts the GSDML members of archives with path and size
  limits, and writes `index.jsonl`; `-record` records the hashes of entries
  that have none. Nothing runs it implicitly.
- CI: the tool's tests (offline) and a check that no GSDML file is
  committed outside `adapters/`.
- **Contract 1.4, `profinet-interop fields FILE.pcap FILTER FIELD...`**
  (tshark): per frame that matches the display filter, every occurrence
  of each field as tshark decodes it (docs/CONTAINER_CONTRACT.md). A
  filter or field tshark does not know exits 2; `make contract` checks
  that `fields` without arguments exits 2. A compatible addition.
- **Stable IDs** (matrix/ids.tsv) for go-profinet's checks of APIData
  (0xF821): p-net's answer outside and inside an AR
  (`pnetcontroller.apidata-0xf821-by-readimplicit-decoded`,
  `pnetcontroller.apidata-0xf821-in-the-ar-decoded`), and the APIs tshark
  decodes from a two-API APIData block
  (`codecdecoders.tshark-fields-codecs-pcap-apidata-apis`).

### Not changed

- The committed matrix (docs/MATRIX.md, matrix/results.json) is still the
  one from go-profinet v0.8.1; it does not hold the new checks.

---

## v0.9.2

**Date:** 2026-11-22
**Previous release:** v0.9.1

## Summary

Pins moved to the latest upstream: scapy 2.8.0, and new digests for the
`debian:trixie-slim` and `golang:1.27.2-trixie` base images of the
`profinet-interop-otfabric` image. Contract 1.3 is unchanged.

## Changes

### Changed

- **`scapy`**: 2.6.1 → 2.8.0 (PyPI).
  - The PROFINET contrib layers it uses are the same: `pnio.py` is
    unchanged, and `pnio_dcp.py` only drops a `compat.orb` call.
  - Both known differences still hold: no MRP dissector, and no DCP DHCP
    block class.
  - Their evidence links in `tests/known-differences.tsv` now point at
    2.8.0 (`e2e35c0`).
- **Base images of `own/go-profinet`**: `debian:trixie-slim` →
  `sha256:a72b4433de1c…` and `golang:1.27.2-trixie` →
  `sha256:476679348749…`. These are the same tags at new digests, and
  `versions.yaml` `base_images` matches.

---

## v0.9.1

**Date:** 2026-11-22
**Previous release:** v0.9.0

## Summary

The `mrp` image (microchip-ung/mrp) is built with one fix. The fix is
proposed upstream in https://github.com/microchip-ung/mrp/pull/4. Contract
1.3 and every other adapter are unchanged.

## Changes

### Fixed

- **`mrp`**: an MRA that gave way to a better manager could stay an MRC
  with its secondary port blocked, which leaves a hole in the ring.
  - The cause is in `mrp_port_ring_open` in `state_machine.c`. When the
    kernel reported one ring port's MRP_Test frames lost or back, the node
    ran the MRM state machine even in the MRC role. From `CHK_RO`, that
    blocked the port while the MRC state stayed `PT_IDLE`.
  - go-profinet's TestMRPAuto failed on it intermittently.
  - The image now applies commit `ee224a1` of
    https://github.com/boeboe/mrp on top of the upstream pin `177717e`. The
    patch is in the image at `/licenses/mrp/fix.patch`.
  - `version` and `print-capabilities` name the fix.
  - The fix is to be dropped when upstream has it.

---

## v0.9.0

**Date:** 2026-11-15
**Previous release:** v0.8.0

## Summary

A schema for the capability document, the system under test in the matrix
results, and the cross-stack self-test and a base-image check in CI. Contract
1.3 and every adapter are unchanged.

## Changes

### Added

- **`schemas/capabilities.schema.json`**: the capability document of
  `print-capabilities` (docs/CONTAINER_CONTRACT.md) as JSON Schema 2020-12:
  the required fields, the six roles, every feature name with its type, and
  `upstream`. `scripts/check-capabilities.py ADAPTER [FILE]` checks a
  document against it; `make contract` now uses it for every image (and needs
  the `jsonschema` package), and the **Own stack (go-profinet)** workflow
  checks the otfabric image with it. Every adapter's document is valid.
- `make matrix` takes `SUT_VERSION=<go-profinet version>` (required) and
  `SUT_REVISION=<commit>`; `matrix/results.json` records them as `sut`.

### Changed

- `matrix/interop-result-v1.json` names the go-profinet that produced the
  matrix (v0.8.1, commit 8822e05) instead of `unrecorded`; the results and
  the verdict are unchanged (248 pass, 6 unsupported, 14 known-difference).
  `matrix-to-results.py` stops when `results.json` has no `sut`.
- CI runs the cross-stack self-test (`make interop`) on amd64 and arm64 after
  the contract and checks `reports/results.json` with `interop_result.py`; the
  documents are uploaded. The candidate check runs it too for an adapter of
  `INTEROP_ADAPTERS` (pnio-dcp, pnio-rs).
- The upstream probe (`candidate.yml`) runs daily instead of weekly, and
  compares every pinned base image with the digest its tag points to now
  (otfabric/.github `upstream-images` and `upstream-report` v3.8.0, issue
  "Upstream base images: digests behind their tags").
- The workflows install `jsonschema==4.26.0` instead of the newest jsonschema.
- `own/go-profinet` builds against go-profinet v0.10.0 (go.mod), and its
  `OnAlarm` handler no longer blocks once 64 alarms are pending with no
  `--wait-alarms` reader: go-profinet calls it before the alarm is
  acknowledged and requires it not to block. The image is published by hand,
  outside this release.
- SECURITY.md names the one published image, OT Fabric's own, and the
  advisories that apply to it.

---

## v0.8.0

**Date:** 2026-11-06
**Previous release:** v0.7.1

## Summary

OT Fabric's own stack behind the contract, and a small cross-stack self-test
(otfabric/engineering ADR-0012).

## Changes

### Added

- **`own/go-profinet/`**: `ghcr.io/otfabric/profinet-interop-otfabric`, go-profinet behind the container contract (adapter `otfabric`: IO-Device, IO-Controller, DCP tool), so that other PROFINET stacks can test against ours. Not an independent implementation (`upstream.independentEngine: false`) and not part of a release: the manual **Own stack (go-profinet)** workflow builds it from the latest go-profinet release, tests it on amd64 and arm64 with the scripts of the latest harness release against references built from that release, and publishes `:<go-profinet version>` and `:latest` from `main`. It is the only image this repository publishes.
- **Cross-stack self-test**, `scripts/interop.sh <adapter>...` (`make interop`): DCP Identify, Get and Set NameOfStation of every DCP tool against every IO-Device, and Connect, cyclic data and I&M0 of every IO-Controller against every IO-Device, each pair on its own Docker bridge network (`tests/cases.tsv`), with `reports/results.json` as interop-result-v1; `GATE=<adapter>` runs only the pairs that involve it. Drivers for otfabric, pnio-dcp, profinet-py, pnio-rs and pnet (DCP only). MRP, decoders and SNMP stay with go-profinet's interop suite, the behavioural test.
- `scripts/lib.sh` (`image_of`: `ADAPTER_IMAGE_<adapter>` overrides an image), `scripts/smoke.sh <adapter>...`, `scripts/retry.sh`; `scripts/check-contract.sh [TAG] [adapter...]`.

### Changed

- **Contract 1.3**: the capability document has an `upstream` object (`name`, `version`, optional `revision`, `independentEngine`); every adapter declares it, `make contract` checks it. A compatible addition.
- `matrix-to-results.py` records the otfabric image as `independent: false`.

---

## v0.7.1

**Date:** 2026-10-31
**Previous release:** v0.7.0

### Changed

- Policy 1.2: build output in `bin/` and `release/`, and shared CI at v3.3.0.

---

## v0.7.0

**Date:** 2026-10-30

**Previous release:** v0.6.0

## Summary

The matrix as the organisation's interop-result-v1.

## Changes

### Added

- **`matrix/interop-result-v1.json`** ([interop-result-v1](schemas/interop-result-v1.schema.json)): `make matrix` writes it next to `matrix/results.json`, which keeps its shape, and the release attaches it. Stable IDs: `matrix/ids.tsv`. `peer-deviation` is `known-difference` with a waiver of `tests/known-differences.tsv`; without one it is a fail. `n/a` is `unsupported`. Only `pass` counts as passing; a run with no pass, or with a waiver that no longer reproduces, fails. Existing reports keep their shape.

---

## v0.6.0

**Date:** 2026-10-29
**Previous release:** v0.4.1

## Summary

Released together with go-profinet v0.6.0 and profinetctl v0.6.0: from
this version the three repositories share one version number (there is no
v0.5.x of profinet-interop). Contract 1.2 and every adapter are unchanged.
The matrix, regenerated from go-profinet v0.6.0's Interop and Kernel MRP
workflows: 40 test runs, 248 pass, 0 fail, 6 n/a, 14 attributed peer
deviations.

| Peer | pass | fail | n/a | peer deviation |
|------|-----:|-----:|----:|---------------:|
| p-net | 56 | 0 | 1 | 0 |
| pnio-rs | 13 | 0 | 3 | 0 |
| profinet-py | 32 | 0 | 1 | 3 |
| pnio-dcp | 8 | 0 | 0 | 0 |
| umrp | 32 | 0 | 0 | 2 |
| microchip-ung/mrp (kernel, micro-VM) | 31 | 0 | 1 | 0 |
| Net-SNMP | 29 | 0 | 0 | 0 |
| tshark, scapy (decoders) | 47 | 0 | 0 | 9 |

## Changes

- Matrix regenerated; go-profinet's MRA tests now run the 500 ms profile
  (`--recv 500`), which INTEROPERABILITY.md explains.

---

## v0.4.1

**Date:** 2026-10-28
**Previous release:** v0.4.0

## Summary

Documentation and metadata corrections; contract 1.2 unchanged. The
matrix: 39 test runs, 248 pass, 0 fail, 6 n/a, 14 attributed peer
deviations.

| Peer | pass | fail | n/a | peer deviation |
|------|-----:|-----:|----:|---------------:|
| p-net | 56 | 0 | 1 | 0 |
| pnio-rs | 13 | 0 | 3 | 0 |
| profinet-py | 32 | 0 | 1 | 3 |
| pnio-dcp | 8 | 0 | 0 | 0 |
| umrp | 32 | 0 | 0 | 2 |
| microchip-ung/mrp (kernel, micro-VM) | 31 | 0 | 1 | 0 |
| Net-SNMP | 29 | 0 | 0 | 0 |
| tshark, scapy (decoders) | 47 | 0 | 0 | 9 |

## Changes

- `versions.yaml`: `published` says what this project publishes (no
  image), the new `publishable` what the licences would allow;
  THIRD_PARTY_NOTICES.md says the same. The mrp entry names go-profinet's
  Kernel MRP micro-VMs.
- Capabilities: umrp's ifdriver is described as what it is (an nftables
  set of blocked ports); mrp requires a kernel without
  `CONFIG_NET_SWITCHDEV` as well.
- Contract text: the ring nodes' `error` and `unsupported` events, their
  SIGTERM cleanup, umrp's `fdbDynamic`, pnio-rs's `--diag`, profinet-py's
  `--timeout`, and the ring nodes' interfaces.
- Matrix: one go-profinet role for Net-SNMP.

---

## v0.4.0

**Date:** 2026-10-28
**Previous release:** v0.3.0

## Summary

The MRP automatic manager (MRA) on both ring node adapters, so that
go-profinet's MRA is tested against umrp's and the kernel's; contract 1.2;
and the first matrix with microchip-ung/mrp on the kernel's bridge MRP
(Linux 6.12 without switchdev, in go-profinet's Kernel MRP micro-VM
workflow): 31 pass, 0 fail, 1 n/a (the FDB flush the kernel does).

## Changes

- Contract 1.2 (additions only): `node --role mra` and `--prio N` for the
  MRP ring nodes (umrp, mrp); `status` and the `ring` events report `role`,
  what the node acts as (`MRM` or `MRC`).
- `umrp` and `mrp`: capability `mra` true.
- Ring nodes delete their MRP instance and bridge on SIGTERM.
- Matrix regenerated: go-profinet's Interop workflow against this release
  plus its Kernel MRP workflow for the mrp rows.
- Documented the kernel's overlong MRA option and the namespace teardown
  hang seen in the micro-VM (docs/INTEROPERABILITY.md).
- Documented umrp's MRA deviation: as a client it keeps reclaiming the
  manager role (its test monitor ignores the manager it gave way to), and
  its MRP_Options carry the OUI 00-00-00, which tshark does not decode.

---

## v0.3.0

**Date:** 2026-10-27
**Previous release:** v0.2.1

## Summary

Two independent MRP implementations as ring nodes, so that go-profinet's
MRP manager and client are tested against software that is not
go-profinet: **umrp** (giometti/umrp, user space, runs on any Linux
kernel) and **mrp** (microchip-ung/mrp, unmodified, on the kernel's
bridge MRP support where the host kernel has it); and **Net-SNMP**'s
manager for go-profinet's SNMP agent. Contract 1.1.

## Changes

- New adapter `umrp`: umrp v4.0 with `ifdriver_bridge.c` (GPL-2.0, this
  repository's only GPL file), which applies umrp's ring port states to a
  Linux bridge through an nftables set of blocked ports, so no kernel MRP
  support is needed. Commands `node` and `status` (ring state, port states,
  FDB flushes, probe frames received).
- New adapter `mrp`: microchip-ung/mrp `177717e` (after v1.2) with libcfm,
  unmodified; needs a host kernel with `CONFIG_BRIDGE_MRP` and, on a
  software bridge, without `CONFIG_NET_SWITCHDEV`. Neither Docker Desktop
  (no bridge MRP) nor the GitHub-hosted runners (switchdev built in: the
  kernel answers the MRP instance with EOPNOTSUPP) qualify, so its tests
  are not applicable there; `kernel-mrp` tells, `node` prints `unsupported`
  and exits 3. A kernel built without switchdev, in a VM, would run it.
- New adapter `netsnmp`: Net-SNMP's command-line manager (Debian bookworm
  package `snmp` 5.9.3), command `snmp get|getnext|bulkget|walk|bulkwalk|set`
  with a JSON report of what Net-SNMP decoded. Pinned by Debian like tshark.
- Contract 1.1 (additions only): profinet-py's `controller --reparam` (PrmBegin, writes, PrmEnd and ApplicationReady on the running AR), the SNMP manager role (`snmp`), the MRP ring node role (`node`, `status`,
  `kernel-mrp`, exit code 3), and scapy's `decode` reports the frames it
  has no dissector for (MRP, PTCP) as `notDissected`: they were counted as
  decoded before, which overstated scapy's evidence for MRP.
- `scripts/latest-upstream.py`, the candidate workflow and
  `scripts/check-versions.sh` cover both new adapters (umrp by tag, mrp by
  the head of its default branch).
- `scripts/matrix.py` takes go-profinet's role from a test's
  "(go-profinet: …)" role and lists every role of a peer.
- The matrix is regenerated from go-profinet's interop suite with the new
  tests (go-profinet's branches feat/mrp-interop, feat/netsnmp-interop and
  feat/reparameterize together), run on Docker Desktop (linuxkit 7.0.14,
  arm64): 33 test runs, 193 pass, 0 fail, 8 n/a (the kernel MRP peer, and
  re-parameterization that p-net and pnio-rs refuse), 8 attributed
  deviations (profinet-py's padded I&M1, decoder limits of scapy and
  Wireshark).

| Peer | pass | fail | n/a | peer-deviation |
|------|-----:|-----:|----:|---------------:|
| Net-SNMP | 29 | 0 | 0 | 0 |
| mrp (kernel) | 0 | 0 | 3 | 0 |
| p-net | 55 | 0 | 2 | 0 |
| pnio-dcp | 8 | 0 | 0 | 0 |
| pnio-rs | 13 | 0 | 3 | 0 |
| profinet-py | 29 | 0 | 0 | 3 |
| scapy | 16 | 0 | 0 | 3 |
| tshark | 15 | 0 | 0 | 0 |
| tshark/scapy | 8 | 0 | 0 | 2 |
| umrp | 20 | 0 | 0 | 0 |

---

## v0.2.1

**Date:** 2026-10-27
**Previous release:** v0.2.0

## Summary

The interoperability matrix, regenerated from go-profinet's interop suite
on its v0.3.0 code (main 8210d3d): 19 test runs, 126 pass, 0 fail, 2 n/a,
4 attributed peer deviations.

## Changes

- New decoder checks of go-profinet's frames: the SNMP agent (tshark and
  scapy decode every datagram of a walk), RT_CLASS_UDP frames and
  Connect, the DCP DHCP blocks, and the PROFINET MRP records.
- Two decoder deviations recorded, not failures of go-profinet: scapy has
  no DCP DHCP block class, and Wireshark decodes the data of DHCP options
  61 and 255 only.

| Peer | pass | fail | n/a | peer-deviation |
|------|-----:|-----:|----:|---------------:|
| p-net | 55 | 0 | 0 | 0 |
| pnio-rs | 12 | 0 | 2 | 0 |
| profinet-py | 22 | 0 | 0 | 2 |
| pnio-dcp | 8 | 0 | 0 | 0 |
| scapy | 11 (was 7) | 0 | 0 | 0 |
| tshark | 10 (was 7) | 0 | 0 | 0 |
| tshark and scapy | 8 (was 2) | 0 | 0 | 2 |

No change to the images, the adapters or any upstream pin.

---

## v0.2.0

**Date:** 2026-10-27
**Previous release:** v0.1.3

## Summary

A weekly check of every pin against the latest upstream, with candidate
builds of newer upstreams, as in the other otfabric interop repositories.

## Changes

- **Upstream candidates** workflow (`.github/workflows/candidate.yml`,
  weekly and on demand): `scripts/latest-upstream.py` compares each pin
  with the newest upstream: p-net with its newest GPL release tag (the
  head of its `public` branch and its `public/` releases are reported but
  flagged: evaluation snapshots without ports, not GPL-complete), pnio-rs
  with its newest GitHub release, profinet-py, pnio-dcp (with the wheel
  sha256) and scapy with PyPI, tshark with the Debian bookworm package
  (pinned by Debian: reported, never built as a candidate). Where a pin is
  behind, the adapter is built on the latest upstream and checked with the
  smoke test, its capability document and the contract against the other
  pins. The decision table goes to the Job Summary and to one issue that
  stays open while any pin is behind. Pins are never moved automatically
  and no image is pushed.
- **`make candidate-<adapter> CANDIDATE_VERSION=... CANDIDATE_SHA=...`**
  (`CANDIDATE_SHA256=...` for pnio-dcp) and **`make latest-upstream`**.
- Every Dockerfile names its upstream `UPSTREAM_VERSION` and/or
  `UPSTREAM_SHA` (`UPSTREAM_SHA256` for pnio-dcp), replacing
  `PNET_COMMIT`, `PNIO_RS_COMMIT`, `PROFINET_PY_VERSION`,
  `PNIO_DCP_VERSION`, `PNIO_DCP_SHA256` and `SCAPY_VERSION`. At the pin the
  build and its hash checks are unchanged; any other value takes a
  candidate path (says `candidate build: ...` on stderr, skips the pinned
  hash). `scripts/check-versions.sh` checks the new names and matches the
  whole `ARG` line.
- First run: scapy 2.6.1 is behind 2.8.0 (its candidate passes the smoke
  test, the capability document and the contract; the pin stays at 2.6.1
  until go-profinet's interop suite has run on it); every other pin is the
  latest (p-net flagged as above).

The images, the adapters, the contract (1.0), every upstream pin and the
matrix are unchanged from v0.1.3.

---

## v0.1.3

**Date:** 2026-10-27
**Previous release:** v0.1.2

## Summary

Releases are cut by a workflow from the notes in this file, as in every
otfabric repository.

## Changes

- **Release workflow** (`.github/workflows/release.yml`, on a pushed
  `vX.Y.Z` tag): checks that the tag, `interop_version` in `versions.yaml`
  and the notes in RELEASE.md agree; builds every adapter image on amd64
  and arm64 and checks it against the contract; publishes the GitHub
  release with these notes as its body and `versions.yaml`,
  `matrix/results.json` and `checksums.txt` as assets. It pushes no image.
- **`scripts/release-notes.sh`**: prints the notes of a version (the
  section up to its `---`); CI runs it for the version `versions.yaml`
  names, so a version bump without notes fails.
- **RELEASE.md**: how a release is made, and the notes of every version.
- `versions.yaml` names this version: v0.1.2 was tagged while it still
  said 0.1.1.

The images, the adapters, the contract (1.0), every upstream pin and the
matrix are unchanged from v0.1.2.

---

## v0.1.2

**Date:** 2026-10-27
**Previous release:** v0.1.1

## Summary

The interoperability matrix, regenerated from go-profinet's interop suite
on main (4db9288), covers DCP Hello, PDev port checks, shared device with
two IO controllers on p-net, and tshark/scapy decoding of the MRP, PTCP
and system-redundancy codecs ([#3](https://github.com/otfabric/profinet-interop/pull/3)).

| Peer | pass | fail | n/a | peer-deviation |
|------|-----:|-----:|----:|---------------:|
| p-net | 55 (was 45) | 0 | 0 | 0 |
| pnio-rs | 12 | 0 | 2 | 0 |
| profinet-py | 22 | 0 | 0 | 2 |
| pnio-dcp | 8 | 0 | 0 | 0 |
| scapy | 7 (was 4) | 0 | 0 | 0 |
| tshark | 7 (was 4) | 0 | 0 | 0 |
| tshark and scapy | 2 | 0 | 0 | 0 |

No change to the images, the adapters or any upstream pin
(`versions.yaml`); images are still built locally only (GPL). This tag's
`versions.yaml` still says 0.1.1 (fixed in v0.1.3).

---

## v0.1.1

**Date:** 2026-10-26
**Previous release:** v0.1.0

## Summary

tshark adapter: heuristic dissectors run first (`udp.try_heuristic_first`),
so PNIO RPC on an ephemeral UDP port that another protocol registered
(37008, TZSP) decodes as DCE/RPC instead of a malformed TZSP frame. This
made go-profinet's interop suite fail now and then
([#2](https://github.com/otfabric/profinet-interop/pull/2)).

Soaked with go-profinet: 25 parallel interop runs, all green. Images are
still built locally only (GPL); every upstream pin is unchanged from v0.1.0
(`versions.yaml`).

---

## v0.1.0

**Date:** 2026-10-26

## Summary

First release of the PROFINET reference-implementation containers for OT
Fabric interoperability testing.

## Adapters (contract 1.0)

| Adapter | Upstream | Pin | Roles |
|---------|----------|-----|-------|
| pnet | rt-labs p-net | ea5e554 | IO-Device |
| pnio-rs | pnio-rs | v0.1.0 | IO-Device |
| profinet-py | profinet-py | 0.6.6 | IO-Controller, DCP tool |
| pnio-dcp | pnio-dcp | 1.2.0 | DCP requester |
| scapy | Scapy | pinned in versions.yaml | frame crafting |
| tshark | Wireshark tshark | pinned in versions.yaml | decoder |

Matrix against go-profinet v0.1.0: 95 pass, 0 fail, 2 n/a, 2 documented
peer deviations (docs/MATRIX.md).

## No published images

p-net, profinet-py, Scapy and tshark are GPL: images are built locally with
`make images` and never pushed. Every upstream and base image is pinned in
`versions.yaml`. The containers are for test networks only (p-net's tree
predates its v1.0.2 security fixes). See THIRD_PARTY_NOTICES.md.

---
