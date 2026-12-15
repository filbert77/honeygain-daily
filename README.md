# honeygain-daily

Docker image based on Python 3.15.3 Alpine that claims your Honeygain daily lucky pot ("honeypot") automatically every day at **23:00 UTC**.

Pure Python standard library, no dependencies, runs as a non-root user. The container sleeps until 23:00 UTC, claims, then waits for the next day. It does not need cron.

## Run

```sh
docker run -d --name honeygain-daily --restart unless-stopped \
  -e JWT_TOKEN=your_token \
  -e DISCORD_WEBHOOK=https://discord.com/api/webhooks/... \
  filbert77/honeygain-daily:latest
```

Or with docker compose:

```yaml
services:
  honeygain-daily:
    image: filbert77/honeygain-daily:latest
    restart: unless-stopped
    environment:
      JWT_TOKEN: ${JWT_TOKEN}
      DISCORD_WEBHOOK: ${DISCORD_WEBHOOK:-}
```

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `JWT_TOKEN` | | Honeygain access token (preferred) |
| `EMAIL`, `PASSWORD` | | Used to log in if `JWT_TOKEN` is not set |
| `DISCORD_WEBHOOK` | | Optional Discord webhook for results |
| `CLAIM_HOUR` | `23` | Hour (UTC) to claim |
| `CLAIM_MINUTE` | `0` | Minute to claim |
| `RUN_ON_START` | `false` | Claim once immediately on start (handy for testing) |
| `RETRIES` | `3` | Attempts per run if a request fails |

Check it works with `docker logs honeygain-daily`.

## Getting your token

Log in at <https://dashboard.honeygain.com>, open your browser's developer tools, and copy the `Bearer` token from the `Authorization` header of any request to `dashboard.honeygain.com/api`. Tokens expire, so if claims start failing with HTTP 401, use `EMAIL`/`PASSWORD` instead or refresh the token.

## Publishing

The Docker Hub image `filbert77/honeygain-daily:latest` supports `linux/amd64`, `linux/arm64`, and `linux/arm/v7`. Docker selects the matching architecture automatically.

Pushing to `main` also builds a multi-arch image and publishes it to `ghcr.io/<owner>/honeygain-daily` through GitHub Actions. No secrets to set up for GHCR, since `GITHUB_TOKEN` is used. To pull that image without logging in, make the package public under your GitHub profile's Packages settings.

## Disclaimer

Unofficial. This automates your own account via Honeygain's dashboard API, which may be changed or restricted by Honeygain at any time. Use at your own risk and check their terms.
