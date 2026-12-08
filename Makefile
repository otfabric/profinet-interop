# HELP
# This will output the help for each task
# thanks to https://marmelab.com/blog/2016/02/29/auto-documented-makefile.html

.DEFAULT_GOAL := help

.PHONY: corpus-test corpus-fetch
.PHONY: help images image-pnet-profile image-% capabilities check-versions lint unittests contract matrix smoke interop print-adapters versions release-notes latest-upstream clean FORCE

ADAPTERS := pnet pnio-rs profinet-py profinet-rs pnio-dcp scapy tshark umrp mrp netsnmp
# The adapters of the cross-stack self-test (scripts/interop.py has a driver
# for them). The references among themselves: DCP only, since profinet-py
# has no advanced startup, which pnio-rs needs. With GATE=<adapter> only the
# pairs that involve it run (own/go-profinet/Makefile: GATE=otfabric).
INTEROP_ADAPTERS ?= pnio-dcp pnio-rs
TAG ?= dev
export TAG

help: ## This help
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z0-9_%-]+:.*?## / {printf "\033[36m%-24s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

images: $(addprefix image-,$(ADAPTERS)) ## Build every adapter image as profinet-interop-<adapter>:$(TAG)

image-pnet-profile: ## Build the locally extended p-net with profile records 0xB000-0xBFFF (not in make images)
	docker build --build-arg PROFILE_RECORDS=1 -t profinet-interop-pnet-profile:$(TAG) adapters/pnet

image-%: ## Build one adapter image, e.g. make image-pnet
	docker build -t profinet-interop-$*:$(TAG) adapters/$*

capabilities: ## Print the capability document of every image
	@for a in $(ADAPTERS); do docker run --rm profinet-interop-$$a:$(TAG) print-capabilities; done

check-versions: ## Fail when versions.yaml disagrees with the Dockerfiles
	@scripts/check-versions.sh

lint: ## Shellcheck the entrypoints and scripts; compile the Python adapters
	@shellcheck adapters/*/entrypoint.sh adapters/tshark/check.sh adapters/pnet/set_network_parameters adapters/pnet/set_profinet_leds adapters/pnet/profile-records.sh scripts/*.sh
	@python3 -m py_compile adapters/*/*.py scripts/*.py

unittests: ## Unit tests of the result scripts, and the verdict of the committed matrix
	@python3 -m unittest discover -q -s scripts -p 'test_*.py'
	@python3 scripts/interop_result.py matrix/interop-result-v1.json

contract: ## Check every image against the command-line contract (docs/CONTAINER_CONTRACT.md) and its capability document against schemas/capabilities.schema.json (needs jsonschema)
	@scripts/check-contract.sh $(TAG) $(ADAPTERS)

interop: ## Cross-stack self-test of INTEROP_ADAPTERS on Layer 2 (tests/cases.tsv; reports/results.json)
	@scripts/interop.sh $(INTEROP_ADAPTERS)

print-adapters: ## Print the adapters
	@echo $(ADAPTERS)

matrix: ## Regenerate docs/MATRIX.md, matrix/results.json and matrix/interop-result-v1.json from RESULTS=dir (go-profinet's interop results; SOURCE="go-profinet vX against profinet-interop vY" is recorded, and SUT_VERSION=vX [SUT_REVISION=<commit>], the go-profinet that ran, is required)
	@python3 scripts/matrix.py "$(RESULTS)" matrix/results.json docs/MATRIX.md "$(SOURCE)" "$(SUT_VERSION)" $(if $(SUT_REVISION),"$(SUT_REVISION)")
	@python3 scripts/matrix-to-results.py matrix/results.json matrix/interop-result-v1.json

smoke: images ## Build the images and print their versions
	@for a in $(ADAPTERS); do docker run --rm profinet-interop-$$a:$(TAG) version; done

versions: ## Print the version of every built image
	@for a in $(ADAPTERS); do docker run --rm profinet-interop-$$a:$(TAG) version; done

# ── Upstream candidates ───────────────────────────────────────────────────────
# Builds one adapter on another upstream than its pin and checks it with the
# smoke test (version), its capability document and the contract, against
# the other adapters at their pins (built first: make images), and an
# adapter of INTEROP_ADAPTERS also with the cross-stack self-test (make
# interop), which is small: go-profinet's interop suite is the behavioural
# test. Every adapter Dockerfile takes its upstream as the
# build argument UPSTREAM_VERSION (a release: pnio-rs, profinet-py,
# pnio-dcp, scapy) and/or UPSTREAM_SHA (a commit: pnet, pnio-rs). At the pin
# the release build and its hash checks apply unchanged; any other value
# takes the Dockerfile's candidate path, which says "candidate build: ..."
# on stderr. tshark (Debian trixie, pinned by its Debian version) and netsnmp
# (Debian bookworm) are Debian packages: no candidate
# build.
# scripts/latest-upstream.py prints the latest upstream of every adapter.
# Release pins are never modified.

CANDIDATE_VERSION ?=
CANDIDATE_SHA     ?=
CANDIDATE_SHA256  ?=
COMMIT_PINNED     := pnet pnio-rs profinet-rs umrp mrp

latest-upstream: ## Compare every pin with the latest upstream (decision table; JSON=file writes JSON too)
	@scripts/latest-upstream.py $(if $(JSON),--json $(JSON))

candidate-%: FORCE ## Build one adapter on CANDIDATE_VERSION / CANDIDATE_SHA [/ CANDIDATE_SHA256] and check it, e.g. candidate-scapy CANDIDATE_VERSION=2.8.0
	@case " $(ADAPTERS) " in *" $* "*) ;; *) echo "Error: no adapter $* (one of: $(ADAPTERS))"; exit 1 ;; esac
	@if [ "$*" = tshark ] || [ "$*" = netsnmp ]; then echo "Error: $* is a Debian package: tshark is pinned by its Debian version (move UPSTREAM_VERSION in adapters/tshark/Dockerfile and versions.yaml together), netsnmp by Debian (a rebuild installs the current one)"; exit 1; fi
	@case " $(COMMIT_PINNED) " in \
		*" $* "*) echo "$(CANDIDATE_SHA)" | grep -qE '^[0-9a-f]{40}$$' || { echo "Error: CANDIDATE_SHA=<the upstream commit, 40 hex digits> is required (scripts/latest-upstream.py $* prints it as latest_sha)"; exit 1; } ;; \
		*) test -n "$(CANDIDATE_VERSION)" || { echo "Error: CANDIDATE_VERSION=<upstream version> is required (scripts/latest-upstream.py $* prints it as latest)"; exit 1; } ;; \
	esac
	@echo "Building $* candidate on $(or $(CANDIDATE_VERSION),-) $(CANDIDATE_SHA)..."
	docker build \
		$(if $(CANDIDATE_VERSION),--build-arg UPSTREAM_VERSION=$(CANDIDATE_VERSION)) \
		$(if $(CANDIDATE_SHA),--build-arg UPSTREAM_SHA=$(CANDIDATE_SHA)) \
		$(if $(CANDIDATE_SHA256),--build-arg UPSTREAM_SHA256=$(CANDIDATE_SHA256)) \
		-t profinet-interop-$*:candidate adapters/$*
	@for a in $(filter-out $*,$(ADAPTERS)); do docker tag profinet-interop-$$a:$(TAG) profinet-interop-$$a:candidate || exit 1; done
	@echo "Smoke:"; for a in $(ADAPTERS); do docker run --rm profinet-interop-$$a:candidate version || exit 1; done
	@echo "Capabilities of the candidate:"; docker run --rm profinet-interop-$*:candidate print-capabilities
	@echo "Contract:"; scripts/check-contract.sh candidate
	@case " $(INTEROP_ADAPTERS) " in *" $* "*) echo "Cross-stack self-test:"; TAG=candidate scripts/interop.sh $(INTEROP_ADAPTERS) ;; esac

FORCE:

# ── GSDML corpus (docs/CORPUS.md) ─────────────────────────────────────────────
# Fetching is never implicit: corpus-fetch downloads the files of
# corpus/manifest.jsonl into CORPUS_CACHE (default: $XDG_CACHE_HOME/otfabric/gsdml-corpus).
CORPUS_FLAGS ?=
CORPUS_CACHE ?=

corpus-test: ## Vet and test the corpus fetch tool (no network)
	@cd corpus && go vet ./... && go test -race -count=1 ./...

corpus-fetch: ## Download the GSDML corpus into the local cache (CORPUS_CACHE=dir, CORPUS_FLAGS="-record -only IDS")
	@cd corpus && go run ./cmd/corpus-fetch -manifest manifest.jsonl $(if $(CORPUS_CACHE),-cache "$(abspath $(CORPUS_CACHE))") $(CORPUS_FLAGS)

release-notes: ## Print the notes of VERSION=vX.Y.Z (default: the version versions.yaml names) from RELEASE.md
	@scripts/release-notes.sh $(VERSION)

clean: ## Remove the local images (and the candidate tags)
	-docker rmi $(addsuffix :$(TAG),$(addprefix profinet-interop-,$(ADAPTERS)))
	-docker rmi $(addsuffix :candidate,$(addprefix profinet-interop-,$(ADAPTERS))) 2>/dev/null
