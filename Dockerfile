# syntax=docker/dockerfile:1
FROM python:3.12-slim AS build

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /src
COPY pyproject.toml README.md README.zh-CN.md LICENSE ./
COPY src ./src
RUN python -m pip wheel --no-deps --wheel-dir /wheels .

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

LABEL org.opencontainers.image.title="skillseco" \
      org.opencontainers.image.description="AI skills ecosystem management — every skill has its own niche" \
      org.opencontainers.image.source="https://github.com/Greatbeing/SkillsEco" \
      org.opencontainers.image.url="https://pypi.org/project/skillseco/" \
      org.opencontainers.image.licenses="MIT"

RUN groupadd --gid 10001 skillseco \
    && useradd --uid 10001 --gid skillseco --create-home --home-dir /home/skillseco --shell /usr/sbin/nologin skillseco

COPY --from=build /wheels/*.whl /tmp/
RUN python -m pip install --no-deps --no-cache-dir /tmp/*.whl \
    && rm -f /tmp/*.whl

USER skillseco
WORKDIR /home/skillseco

ENTRYPOINT ["skillseco"]
CMD ["--help"]
