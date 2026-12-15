FROM python:3.15.3-alpine3.25

ENV TZ=UTC \
    PYTHONUNBUFFERED=1

RUN apk upgrade --no-cache \
    && adduser -D -u 10001 app
WORKDIR /app
COPY --chown=app:app claim.py .
USER app

CMD ["python", "/app/claim.py"]
