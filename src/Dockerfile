# syntax=docker/dockerfile:1
FROM mwader/static-ffmpeg:7.1 AS ffmpeg

FROM python:3.12-slim-bookworm

ENV PYTHONUTF8=1 \
    LC_ALL=C.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp \
    PYTHONPATH=/app/src \
    IN_DIR=/data/in \
    OUT_DIR=/data/out \
    VOICES_DIR=/opt/voices \
    PRONUNCIATIONS=/app/src/data/pronunciations.tsv

COPY --from=ffmpeg /ffmpeg /usr/local/bin/

WORKDIR /app

# 1) Dependencies (rarely change)
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt

# 2) Voices + model cards (network only at build time)
# Set by docker-compose.yml (build.args); required
ARG VOICES
COPY src/tools/fetch_voices.py /tmp/fetch_voices.py
RUN test -n "${VOICES}" || (echo "VOICES build arg is required" && exit 1) \
    && python /tmp/fetch_voices.py /opt/voices ${VOICES} \
    && rm /tmp/fetch_voices.py

# 3) Application code (changes often, tiny layer)
COPY src ./src

RUN mkdir -p /data/in /data/out && chmod 777 /data/out
USER 1000:1000
ENTRYPOINT ["python", "-m", "text2mp3"]
