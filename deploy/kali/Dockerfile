FROM kalilinux/kali-rolling

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
       ca-certificates curl dnsutils git iproute2 iputils-ping jq \
       netcat-openbsd nmap procps python3 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 cai \
    && useradd --uid 10001 --gid 10001 --create-home --shell /bin/bash cai \
    && mkdir -p /workspace \
    && chown -R 10001:10001 /workspace /home/cai

WORKDIR /workspace
USER 10001:10001
ENTRYPOINT ["sleep", "infinity"]
