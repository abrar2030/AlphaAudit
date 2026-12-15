FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY infrastructure/requirements.txt infrastructure/requirements.txt
RUN pip install -r infrastructure/requirements.txt

COPY pyproject.toml README.md LICENSE ./
COPY code/alphaaudit ./code/alphaaudit
RUN pip install --no-deps .

RUN useradd --create-home runner && mkdir -p data/raw results && chown -R runner /app
USER runner

VOLUME ["/app/data", "/app/results"]
ENTRYPOINT ["alphaaudit"]
CMD ["--help"]
