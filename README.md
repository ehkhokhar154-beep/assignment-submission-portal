# Assignment Submission Portal — Containerised CI with Jenkins and Docker

**Student:** Ehsan ul Haq  
**Registration No.:** FA23-BAI-029  
**Course:** CSC418 DevOps — Lab Final Examination  

---

## Overview

The Assignment Submission Portal is a Flask web application containerised with Docker and Docker Compose, and automated through a declarative Jenkins Pipeline (`Jenkinsfile`). Submissions are persisted in JSON format inside a configurable data directory (`DATA_DIR`) backed by a Docker named volume (`portal_data`), ensuring data survives container restarts, removals, and upgrades.

---

## Task 1: Application Preparation

- Reads `DATA_DIR` (default `./data`, `/data` in containers) and `PORT` (default `5000`) from environment variables.
- Listens on `0.0.0.0` so it is reachable from outside the container.
- Exposes `/health` (`GET`) returning `{"status": "ok"}` with HTTP `200` for container health checks.
- Persists submissions atomically to `$DATA_DIR/submissions.json`.
- Pytest suite (`tests/test_app.py`) uses `tmp_path` + `monkeypatch.setenv('DATA_DIR', str(tmp_path))` so tests never touch real portal data.

Run tests locally:
```bash
python -m pytest -v
```

---

## Task 2: Dockerfile Method

Build the image:
```bash
docker build -t assignment-portal:v1 .
```

Start the portal with a named volume and published port:
```bash
docker run -d --name portal-v1 -p 5000:5000 -v portal_data:/data assignment-portal:v1
```

Run automated tests inside a container created from the built image:
```bash
docker run --rm assignment-portal:v1 pytest -v
```

Verify persistence across container removal:
```bash
docker rm -f portal-v1
docker run -d --name portal-v2 -p 5000:5000 -v portal_data:/data assignment-portal:v1
```

---

## Task 3: Docker Compose Method

Start the portal (builds from `Dockerfile`, mounts named volume `portal_data`, exposes port `5000`, and enables healthcheck):
```bash
docker compose up -d --build portal
```

Run automated tests inside the Compose test service:
```bash
docker compose run --rm test
```

Verify persistence across `down` and `up`:
```bash
docker compose down
docker compose up -d portal
```

> **Note:** Running `docker compose down -v` would remove the named volume `portal_data` along with the containers and network, permanently deleting all saved submissions.

Verify the named volume directly:
```bash
docker volume ls
docker volume inspect portal_data
```

---

## Tasks 4 & 5: Jenkins Pipeline & GitHub Webhook

The `Jenkinsfile` defines the following stages in order:
1. **Check Docker Tools** — prints `docker version` and `docker compose version`.
2. **Build** — builds `assignment-portal:${BUILD_NUMBER}` and tags with the short commit SHA.
3. **Test with Docker** — runs `pytest -v --junitxml=/results/docker-junit.xml` inside a container from the built image.
4. **Test with Compose** — runs `pytest -v --junitxml=/results/compose-junit.xml` via the `test` service in `compose.yaml`.
5. **Push to Docker Hub** *(Bonus)* — logs in using Jenkins credential ID `dockerhub-creds` (`Username with password`) and pushes the image tagged with the commit SHA and `latest`.
6. **Deploy** — runs `docker compose up -d --build portal` attached to `portal_data`.
7. **Health Check** *(Bonus)* — waits for container health status `healthy` and verifies HTTP `200` on `http://localhost:5000/health`.

Post-build actions publish JUnit XML reports (`test-results/*.xml`) and clean up temporary test containers on every run (passing or failing).

### Docker Hub Image URL (Bonus 1)
`https://hub.docker.com/r/khokhar12345/assignment-submission-portal`

### Health Check Endpoint (Bonus 2)
The portal exposes `GET /health` returning `{"status": "ok"}` (`200 OK`). Jenkins verifies both Docker container health status and HTTP `200` response in the final `Health Check` stage.
