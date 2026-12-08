# syntax=docker/dockerfile:1
# profinet-rs (pasrom/profinet-rs, GPL-3.0-only), an IO-Controller and DCP
# tool in Rust: a port of profinet-py, built from a pinned commit of main
# and used unmodified, as a separate process. Nothing of it is in this
# repository and the image is not published (GPL). Its protocol engine is
# derived from profinet-py (its golden vectors are generated with
# profinet-py), so it is not independent of profinet-py: the capability
# document says so (upstream.derivedFrom).
#
# The pin is a commit of main, not the tag v0.6.0: the Connect and IOCR
# layout of IEC 61158-6-10 and RejectDCPsetRequests are after v0.6.0.
# UPSTREAM_VERSION is the crate version of that commit, UPSTREAM_SHA the
# commit (what is fetched). A candidate build ("make candidate-profinet-rs
# CANDIDATE_VERSION=<version> CANDIDATE_SHA=<commit>") overrides them: the
# build says so on stderr.
#
# rust-toolchain.toml of profinet-rs pins Rust 1.93.0: the build image is
# that release, so rustup downloads nothing.
ARG RUST=1.93.0-bookworm@sha256:d0a4aa3ca2e1088ac0c81690914a0d810f2eee188197034edf366ed010a2b382
FROM rust:${RUST} AS build
ARG UPSTREAM_VERSION=0.6.0
ARG UPSTREAM_SHA=c9b6f155338941d2c88710f99aa5e381c393229c
WORKDIR /src
# The pin of this file, to tell the release build from a candidate build.
RUN --mount=type=bind,source=Dockerfile,target=/tmp/pins set -eu; \
    pinned="$(sed -nE 's/^ARG UPSTREAM_SHA=(.+)$/\1/p' /tmp/pins | head -1)"; \
    test -n "${pinned}"; \
    if [ "${UPSTREAM_SHA}" != "${pinned}" ]; then \
        printf '%s' "${UPSTREAM_SHA}" | grep -qE '^[0-9a-f]{40}$' || { echo "UPSTREAM_SHA must be a full commit hash" >&2; exit 1; }; \
        echo "candidate build: profinet-rs ${UPSTREAM_VERSION} (${UPSTREAM_SHA}) instead of the pin ${pinned}" >&2; \
    fi
RUN apt-get update && apt-get install -y --no-install-recommends libpcap-dev && rm -rf /var/lib/apt/lists/*
RUN git init profinet-rs && cd profinet-rs \
    && git remote add origin https://github.com/pasrom/profinet-rs.git \
    && git fetch --depth 1 origin "${UPSTREAM_SHA}" && git checkout -q FETCH_HEAD
WORKDIR /src/profinet-rs
RUN grep -qx "version = \"${UPSTREAM_VERSION}\"" Cargo.toml \
        || { echo "Cargo.toml of ${UPSTREAM_SHA} is not version ${UPSTREAM_VERSION}" >&2; exit 1; } \
    && cargo build --release --locked --bin profinet \
    && install -D target/release/profinet /out/profinet \
    && install -D LICENSE /out/licenses/profinet-rs/LICENSE \
    && echo "${UPSTREAM_SHA}" > /out/licenses/profinet-rs/COMMIT

FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
ARG UPSTREAM_VERSION=0.6.0
ARG UPSTREAM_SHA=c9b6f155338941d2c88710f99aa5e381c393229c
RUN apt-get update && apt-get install -y --no-install-recommends libpcap0.8 iproute2 && rm -rf /var/lib/apt/lists/*
COPY --from=build /out/profinet /usr/local/bin/profinet
COPY --from=build /out/licenses /licenses
COPY adapter.py /usr/local/lib/profinet-interop/adapter.py
RUN printf '%s %s\n' "${UPSTREAM_VERSION}" "${UPSTREAM_SHA}" > /usr/local/lib/profinet-interop/upstream \
    && printf '#!/bin/sh\nexec python3 /usr/local/lib/profinet-interop/adapter.py "$@"\n' > /usr/local/bin/profinet-interop \
    && chmod +x /usr/local/bin/profinet-interop && mkdir -p /run/profinet-interop
ENTRYPOINT ["/usr/local/bin/profinet-interop"]
CMD ["print-capabilities"]
