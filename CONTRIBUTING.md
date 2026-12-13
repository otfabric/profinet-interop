# Contributing

Changes come as pull requests against `main`; nothing is pushed to `main`
directly. The rules of the repository are in [AGENTS.md](AGENTS.md) (hard
rules, commands) and [REQUIREMENTS.md](REQUIREMENTS.md) (what it must and
must not do); how to test is [TESTING.md](TESTING.md).

## Before a pull request

| When you change… | Run |
|---|---|
| anything | `make check-versions lint` (and `make unittests` for a script) |
| an adapter | `make image-<adapter> contract` |
| all images | `make images smoke` |
| the self-test | `make interop` (after `make images`) |
| an image of `own/` | its own Makefile: see its README.md |
| results | `make matrix RESULTS=<dir> SUT_VERSION=<version>` |

CI runs on the pull request ([TESTING.md](TESTING.md#what-ci-runs)); the
ruleset requires only `OT Fabric Required Checks`.

## Isolation (REQUIREMENTS.md R1)

The adapters and the self-test (`adapters/`, `scripts/lib.sh`, `smoke.sh`,
`interop.sh`, `interop.py`, `check-contract.sh`, `check-capabilities.py`,
`tests/cases.tsv`) do not import, build, link against or name any library
under test, and hold no expectation specific to one. CI greps for consumer
names in these paths and fails on a match. Only `own/` (with its workflow)
and the matrix scripts (`matrix.py`, `matrix-to-results.py`) are exempt.

## Adapters

Each adapter is `adapters/<name>/`: a Dockerfile that fetches the upstream at
a pinned commit, version or hash, and an entrypoint installed as
`/usr/local/bin/profinet-interop` that implements the commands of
[docs/CONTAINER_CONTRACT.md](docs/CONTAINER_CONTRACT.md) for the roles the
upstream has.

- **Pins.** The Dockerfile names its upstream as `ARG UPSTREAM_VERSION`
  and/or `ARG UPSTREAM_SHA` (`UPSTREAM_SHA256` for a wheel); every base image
  is pinned by digest. The same values go into [versions.yaml](versions.yaml)
  in the same change; `make check-versions` fails when they disagree.
  Nothing floats.
- **Candidate path.** At the pin the build runs unchanged with its hash
  checks; any other `UPSTREAM_*` value takes the candidate path, which says
  `candidate build: ...` on stderr (`make candidate-<adapter>`).
- **Licences.** The upstream licence and the pinned commit go under
  `/licenses/<implementation>/` in the image, and the component goes into
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). No upstream code is
  copied into this repository.
- **No push.** No target or script pushes an image; CI fails on one that
  does. GPL implementations are built by each user. The one published image
  is that of `own/`, by its manual workflow.
- **Registration.** A new adapter goes into `ADAPTERS` of the Makefile, the
  adapter matrix of `candidate.yml`, `scripts/latest-upstream.py` and the
  tables of the [README](README.md#the-implementations) and
  [docs/INTEROPERABILITY.md](docs/INTEROPERABILITY.md). It joins the
  cross-stack self-test only when `scripts/interop.py` has a driver for it
  (`INTEROP_ADAPTERS`).

## Contract changes

A change to a command, document or exit code bumps `contract_version` in
versions.yaml (major for a break, minor for an addition) and reaches every
adapter, [schemas/](schemas) where it applies, and
docs/CONTAINER_CONTRACT.md in the same change.

## The matrix

[docs/MATRIX.md](docs/MATRIX.md), `matrix/results.json` and
`matrix/interop-result-v1.json` are generated, never edited by hand:

```bash
make matrix RESULTS=<dir> SUT_VERSION=<version> [SUT_REVISION=<commit>] SOURCE="<what ran against which release>"
```

`RESULTS` is a directory of result files written by the interop suite of the
implementation under test against images of a release of this repository.
Every check needs a stable ID in [matrix/ids.tsv](matrix/ids.tsv); an
accepted peer difference needs a line in
[tests/known-differences.tsv](tests/known-differences.tsv) with its upstream
version and evidence. `n/a` and `peer-deviation` are never counted as passes.

## Upstream and base image updates

`candidate.yml` reports daily which pins and base-image digests are behind,
in two tracking issues; it never moves a pin. To move one: read the upstream
changelog, run `make candidate-<adapter>` (see the
[README](README.md#upstream-candidates)), then change the Dockerfile and
versions.yaml together, rebuild with `make images contract`, and record the
change in RELEASE.md.

## Shared workflows

`pr.yml` and `candidate.yml` use reusable workflows and actions of
`otfabric/.github` (`pr-changes.yml`, `required-gate`, `upstream-images`,
`upstream-report`), and `policy.yml` runs `otfabric-policy` of
otfabric/engineering. Both are pinned to a tag; moving a tag is its own
change, made after reading what changed between the tags. The policy version
is `.otfabric/policy.yaml`.

## Releases

[RELEASE.md](RELEASE.md) states the procedure and the notes format. In
short: the notes of the version and `interop_version` in versions.yaml change
together (CI fails when RELEASE.md has no notes for the version versions.yaml
names); the release tag equals `interop_version`; `release.yml` builds and
contract-checks every image on amd64 and arm64 and publishes the notes,
versions.yaml and the matrix results. No image is published by a release.
Tags are pushed and releases run only when the maintainer asks.

## Commits and agents

Commit messages start with a type (`feat:`, `fix:`, `docs:`, `chore:`,
`test:`, with a scope where it helps) or with the area changed
(`own/<name>:` for a change to `own/`), as in the history; a release
commit names its version.
Agents read [AGENTS.md](AGENTS.md) (CLAUDE.md includes it); where it and
the organisation standards disagree, AGENTS.md wins here.
