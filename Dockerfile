# SPDX-License-Identifier: GPL-3.0-or-later
FROM rust:1.99.0-trixie@sha256:81015672d6939b0265f09adf96d5de125482bb1330106076956b0518e74edc90 AS tools
SHELL ["/bin/bash", "-euo", "pipefail", "-c"]
ENV RUSTUP_TOOLCHAIN=1.99.0 LLVM_CONFIG=/usr/lib/llvm-19/bin/llvm-config \
    PATH="/usr/lib/llvm-19/bin:${PATH}" PYTHONDONTWRITEBYTECODE=1 \
    CARGO_BUILD_JOBS=4 CARGO_INCREMENTAL=0 CARGO_NET_RETRY=4
RUN case "$(dpkg --print-architecture)" in \
        arm64) dpkg --add-architecture amd64 ;; amd64) ;; *) exit 2 ;; esac && \
    apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        bash bison build-essential ca-certificates clang-19 curl file flex git glslc \
        libclang-19-dev libclang-cpp19-dev libclc-19 libclc-19-dev libelf-dev \
        libllvmspirvlib-19-dev libxml2-dev lld-19 llvm-19-dev llvm-spirv-19 \
        meson ninja-build patch pkg-config python3 python3-mako python3-packaging \
        python3-pil python3-ply python3-yaml rsync spirv-tools unzip util-linux wget zlib1g-dev && \
    cd /tmp && apt-get download libclang-rt-19-dev:amd64 && \
    dpkg-deb -x libclang-rt-19-dev*.deb /opt/builtins && \
    cp /opt/builtins/usr/lib/llvm-19/lib/clang/19/lib/linux/libclang_rt.builtins-x86_64.a /opt/ && \
    rm -rf /opt/builtins /tmp/libclang-rt-19-dev*.deb /var/lib/apt/lists/*
RUN rustup component add rust-src rustfmt
WORKDIR /opt/alola

FROM tools AS driver
COPY dependencies.json ./
COPY scripts/fetch.py scripts/
RUN python3 -B scripts/fetch.py driver
RUN apt-get update && apt-get install -y --no-install-recommends glslang-tools && rm -rf /var/lib/apt/lists/*
COPY scripts/driver.sh scripts/
RUN bash scripts/driver.sh

FROM tools AS compiler
COPY dependencies.json ./
COPY scripts/fetch.py scripts/
RUN python3 -B scripts/fetch.py core
COPY patches/ patches/
COPY scripts/prepare.py scripts/recompiler.sh scripts/
RUN python3 -B scripts/prepare.py && bash scripts/recompiler.sh
COPY --from=driver /opt/alola/build/kit/ build/kit/
COPY src/ src/
COPY assets/ assets/
COPY scripts/overlay.py scripts/core.sh scripts/objects.sh scripts/
RUN bash scripts/core.sh

FROM compiler AS host-tests
COPY tests/ tests/
RUN bash tests/host.sh && rm -rf build/source/zakuro/target && touch build/host-tests-passed

FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS local
ENV LLVM_CONFIG=/usr/lib/llvm-19/bin/llvm-config PATH="/usr/lib/llvm-19/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=/tmp
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        bash clang-19 lld-19 llvm-19 python3 libc6-dev libstdc++6 zlib1g && \
        rm -rf /var/lib/apt/lists/*
WORKDIR /opt/alola
COPY --from=compiler /opt/alola/build/kit/ build/kit/
COPY --from=host-tests /opt/alola/build/host-tests-passed build/
COPY assets/icon.png assets/
COPY template/ template/
COPY tests/fixture.py tests/guest.c tests/
COPY scripts/validate.py scripts/verify.py scripts/link.sh scripts/
COPY scripts/builder.py scripts/
RUN chmod -R a+rX /opt/alola
USER 65532:65532
RUN python3 -B scripts/builder.py test
ENTRYPOINT ["python3", "-B", "scripts/builder.py"]
CMD ["test"]
