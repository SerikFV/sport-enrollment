FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN --mount=type=secret,id=build_ca,target=/run/secrets/build-ca.pem \
    if [ -f /run/secrets/build-ca.pem ]; then export PIP_CERT=/run/secrets/build-ca.pem; fi; \
    pip install --no-cache-dir -r requirements.txt
COPY --chmod=755 backend/ .
COPY --chmod=644 project-data/portfolio.json /project-data/portfolio.json
RUN chmod 755 /project-data && useradd --create-home sport
USER sport
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
