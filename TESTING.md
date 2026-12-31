# Testing

How the checks of this repository run locally and in CI. The targets are in
the [Makefile](Makefile) (`make help` lists them); what each container must
do is [docs/CONTAINER_CONTRACT.md](docs/CONTAINER_CONTRACT.md).

## Prerequisites

| Check | Needs |
|---|---|
| `make check-versions`, `make release-notes` | a POSIX shell, awk |
| `make lint` | `shellcheck`, Python 3 |
| `make unittests` | Python 3; the schema tests are skipped without `jsonschema` (CI installs `scripts/requirements-ci.txt`) |
| `make images`, `make image-<adapter>`, `make smoke`, `make versions`, `make capabilities` | Docker (images are built for the host's architecture) |
| `make contract` | built images, Python 3 with `jsonschema` (`pip install --require-hashes -r scripts/requirements-ci.txt`); without it the check exits 2 |
| `make interop`, `make candidate-<adapter>` | built images, Docker, Python 3; containers run with `NET_RAW` and `NET_ADMIN` on Docker bridge networks |
| `make corpus-test` | Go (the version of `corpus/go.mod`); no network |
| `make latest-upstream` | network access to the upstreams (GitHub, PyPI, Debian) |

## Tiers

### Static (no Docker)

```bash
make check-versions lint unittests
```

- `check-versions` (`scripts/check-versions.sh`) fails when
  [versions.yaml](versions.yaml) and the `ARG UPSTREAM_*` / `CFM_SHA` pins of
  the adapter Dockerfiles disagree, or a Dockerfile (`adapters/`, `own/`)
  uses a base image that is not pinned by a digest `versions.yaml` lists.
- `lint` runs shellcheck on the entrypoints and scripts and compiles every
  Python adapter and script.
- `unittests` runs `scripts/test_*.py` and judges the committed
  `matrix/interop-result-v1.json` with `scripts/interop_result.py`.

`make corpus-test` vets and tests the GSDML corpus fetch tool
([docs/CORPUS.md](docs/CORPUS.md)) against made-up files; nothing is
downloaded.

### Images and contract

```bash
make image-<adapter> contract     # one adapter
make images smoke                 # every adapter, then its version line
make contract                     # every image against the contract
make capabilities                 # every capability document
```

`scripts/check-contract.sh` checks that `version` prints one line,
`print-capabilities` prints a document valid against
[schemas/capabilities.schema.json](schemas/capabilities.schema.json) with the
adapter's name, and an unknown command exits 2. Images are
`profinet-interop-<adapter>:$(TAG)` (default `dev`), or the image named by
`ADAPTER_IMAGE_<adapter>` (a dash becomes an underscore).

`make image-pnet-profile` builds the p-net variant with profile records; it
is not part of `make images`.

### Cross-stack self-test

```bash
make images
make interop                                  # INTEROP_ADAPTERS (pnio-dcp pnio-rs)
scripts/interop.sh <adapter> <adapter>...     # other adapters
GATE=<adapter> scripts/interop.sh ...         # only the pairs that involve <adapter>
```

Runs every case of [tests/cases.tsv](tests/cases.tsv) between every pair of
the given adapters, each pair on its own Docker bridge network, and writes
`reports/results.json` (interop-result-v1, `REPORT_DIR` to move it).
`python3 scripts/interop_result.py reports/results.json` judges it: a fail,
an infra-error or no pass at all fails the run, and only `pass` counts as a
pass. The self-test is small on purpose; the behavioural tests are the
interop suites of the implementations under test, whose results become the
matrix ([CONTRIBUTING.md](CONTRIBUTING.md#the-matrix)).

### Upstream candidates

```bash
make latest-upstream
make images
make candidate-<adapter> CANDIDATE_VERSION=<version> CANDIDATE_SHA=<commit> [CANDIDATE_SHA256=<hash>]
```

Builds one adapter on another upstream than its pin and checks it with the
smoke test, its capability document, the contract and, for an adapter of
`INTEROP_ADAPTERS`, the cross-stack self-test, against the other adapters at
their pins. tshark and netsnmp are Debian packages and have no candidate
build. See the [README](README.md#upstream-candidates).

## Results and waivers

- Outcomes are those of `scripts/interop_result.py`: `pass`, `fail`,
  `unsupported`, `not-tested`, `known-difference`, `infra-error`. `n/a` and
  `peer-deviation` are never counted as passes.
- An accepted peer difference is a line of
  [tests/known-differences.tsv](tests/known-differences.tsv), with the
  upstream version and an evidence URL. A deviation without a line is a fail;
  a waiver whose scenarios ran and no longer deviate fails the run until the
  line is removed.
- Scenario IDs are stable ([matrix/ids.tsv](matrix/ids.tsv)): a check without
  a line stops `scripts/matrix-to-results.py`.

## What CI runs

The [README](README.md#when-ci-runs) has the table of events and workflows.
In short:

| Workflow | When | Runs |
|---|---|---|
| `pr.yml` | every pull request | `policy.yml` always; `ci.yml` unless the change is documentation only; then `OT Fabric Required Checks`, the one required check |
| `ci.yml` | from `pr.yml`, weekly schedule, dispatch | versions, release notes of `interop_version`, `make lint`, `make unittests`, the consumer-reference and no-push greps; `make corpus-test`; on amd64 and arm64: `make images`, `make contract`, `make capabilities`, `make interop` judged by `interop_result.py` |
| `policy.yml` | from `pr.yml`, push to `main`, dispatch | otfabric-policy |
| `candidate.yml` | daily, dispatch | upstream and base-image digest comparison, candidate builds, tracking issues |
| `release.yml` | tag `vX.Y.Z`, dispatch on `main` | versions, notes, `make lint`, `make images contract versions` on amd64 and arm64, GitHub release |

A pull request that changes an adapter or a script should pass
`make check-versions lint unittests` and, for an adapter,
`make image-<adapter> contract` locally first: the image jobs are the slow
part of CI.
