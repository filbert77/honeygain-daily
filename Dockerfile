FROM python:3.12.16-alpine3.25

ENV TZ=UTC \
    PYTHONUNBUFFERED=1

RUN adduser -D -u 10001 app
WORKDIR /app
COPY claim.py .
USER app

CMD ["python", "/app/claim.py"]
