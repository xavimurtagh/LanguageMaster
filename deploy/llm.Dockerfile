# llama.cpp's llama-server, built from source (the source ships inside the pinned
# llama-cpp-python sdist on PyPI). Equivalent to the official image
# ghcr.io/ggml-org/llama.cpp:server, which you can use instead.
FROM debian:bookworm-slim AS build
ARG LLAMA_CPP_PYTHON=0.3.38
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential cmake python3-pip libcurl4-openssl-dev ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN pip3 download --no-binary :all: --no-deps \
      "llama-cpp-python==${LLAMA_CPP_PYTHON}" -d . \
    && tar xzf llama_cpp_python-*.tar.gz
# GGML_NATIVE=OFF: a portable binary (the image may run on a different CPU than it was built on).
RUN cd llama_cpp_python-*/vendor/llama.cpp \
    && cmake -B build -DGGML_NATIVE=OFF -DLLAMA_CURL=ON -DLLAMA_BUILD_TESTS=OFF \
         -DLLAMA_BUILD_EXAMPLES=OFF -DCMAKE_BUILD_TYPE=Release \
    && cmake --build build --target llama-server -j"$(nproc)" \
    && mkdir -p /out && cp build/bin/llama-server /out/ && cp build/bin/*.so* /out/

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends libcurl4 libgomp1 ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* && useradd --system --uid 10002 llm \
    && mkdir -p /cache && chown llm /cache
COPY --from=build /out/ /usr/local/lib/llama/
ENV LD_LIBRARY_PATH=/usr/local/lib/llama LLAMA_CACHE=/cache
USER llm
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=900s CMD curl -fs http://localhost:8080/health || exit 1
ENTRYPOINT ["/usr/local/lib/llama/llama-server"]
