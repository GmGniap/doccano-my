# Local Setup and Testing Guide with Docker

This guide provides complete, step-by-step instructions for running, building, and testing **doccano** locally using **Docker** and **Docker Compose** across **macOS**, **Linux**, and **Windows**.

---

## 1. Prerequisites

Before starting, ensure you have the following installed on your host operating system:

* **Docker Engine** (v20.10+) or **Docker Desktop** (v4.0+)
* **Docker Compose** (v2.0+ or legacy `docker-compose`)
* **Git** (to clone the repository)

### OS-Specific Setup Requirements:

> [!TIP]
> **macOS**: Install [Docker Desktop for Mac](https://docs.docker.com/desktop/install/mac-install/). If using Apple Silicon (M1/M2/M3), Docker Desktop automatically handles Rosetta 2 translation for x86_64 images if needed.
>
> **Linux**: Install Docker Engine and Docker Compose via your distro's package manager. Ensure your user is added to the `docker` group:
> ```bash
> sudo usermod -aG docker $USER
> # Log out and log back in to apply group membership
> ```
>
> **Windows**: Install [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/) with the **WSL 2 backend** enabled. We recommend running commands inside a WSL 2 terminal (e.g., Ubuntu) or PowerShell.

---

## 2. Quickstart: Running Standalone Docker Container

The fastest way to test doccano locally is with a single standalone Docker container. This container bundles PostgreSQL/SQLite, Gunicorn, and Celery into one process runner.

### Step 1: Create and Run the Container

Run the following command in your terminal (macOS/Linux bash/zsh or Windows PowerShell):

```bash
docker run -d --name doccano \
  -e "ADMIN_USERNAME=admin" \
  -e "ADMIN_EMAIL=admin@example.com" \
  -e "ADMIN_PASSWORD=password" \
  -v doccano-db:/data \
  -p 8000:8000 \
  doccano/doccano:latest
```

> [!IMPORTANT]
> **Why `doccano/doccano:latest` pulls from Docker Hub:**
> The image name `doccano/doccano:latest` points to the **pre-built official image** hosted on Docker Hub. If you run `docker run doccano/doccano:latest`, Docker downloads the remote image and **does NOT use your local source code modifications**.
>
> **To run your local codebase modifications**, you must first build a local Docker image from source:
> ```bash
> # 1. Build local image from your source code
> docker build -t doccano:local -f docker/Dockerfile .
>
> # 2. Run your locally built image
> docker run -d --name doccano \
>   -e "ADMIN_USERNAME=admin" \
>   -e "ADMIN_EMAIL=admin@example.com" \
>   -e "ADMIN_PASSWORD=password" \
>   -v doccano-db:/data \
>   -p 8000:8000 \
>   doccano:local
> ```

### Step 2: Access the Application

1. Open your browser and navigate to: [http://localhost:8000/auth](http://localhost:8000/auth)
2. Log in using the credentials defined in the environment variables:
   * **Username**: `admin`
   * **Password**: `password`

### Step 3: Manage the Container

* **View Logs**: `docker logs -f doccano`
* **Stop Container**: `docker stop doccano`
* **Start Container**: `docker start doccano`
* **Remove Container**: `docker rm -f doccano`

---

## 3. Multi-Container Setup with Docker Compose

For production-like testing or local development, use Docker Compose. This stack spins up isolated services:
* **Backend**: Django REST API (`gunicorn`)
* **Frontend**: Nginx serving Vue/Nuxt static files & proxying requests
* **PostgreSQL**: Relational database
* **RabbitMQ**: Message broker for Celery background tasks
* **Celery**: Background task worker for batch dataset imports and full-project ZIP exports
* **Flower**: Celery monitoring dashboard

> [!NOTE]
> **Celery Dependency**: Celery workers are required for processing **large batch dataset imports** and **full-project dataset ZIP exports**. For single-item **In-Editor Export & Review** in the annotation view, formatting is processed synchronously in-memory, so Celery is not required for in-editor reviews.

### Step 1: Prepare Environment File

1. Navigate to the repository root directory:
   ```bash
   cd doccano
   ```

2. Copy the sample environment file:
   * **macOS / Linux / Windows WSL2**:
     ```bash
     cp docker/.env.example docker/.env
     ```
   * **Windows PowerShell**:
     ```powershell
     Copy-Item docker\.env.example docker\.env
     ```

3. (Optional) Customize variables inside [`docker/.env`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docker/.env.example):
   ```env
   ADMIN_USERNAME=admin
   ADMIN_PASSWORD=password
   ADMIN_EMAIL=admin@example.com
   POSTGRES_USER=doccano
   POSTGRES_PASSWORD=doccano
   POSTGRES_DB=doccano
   RABBITMQ_DEFAULT_USER=doccano
   RABBITMQ_DEFAULT_PASS=doccano
   FLOWER_BASIC_AUTH=admin:password
   ```

### Step 2: Build and Start Services

Launch the stack using Docker Compose from the project root:

```bash
docker compose -f docker/docker-compose.prod.yml --env-file docker/.env up -d --build
```
*(If using Docker Compose V1, replace `docker compose` with `docker-compose`).*

### Step 3: Verify Running Services

Check container statuses:
```bash
docker compose -f docker/docker-compose.prod.yml ps
```

You should see the following running services:
* `docker-backend-1`
* `docker-frontend-1` (Nginx on port 80)
* `docker-postgres-1`
* `docker-rabbitmq-1`
* `docker-celery-1`
* `docker-flower-1` (Port 5555)

### Step 4: Access Application Endpoints

* **doccano Web Interface**: [http://localhost](http://localhost) (Port 80)
* **Flower Task Monitoring**: [http://localhost:5555](http://localhost:5555) (Basic Auth: `admin` / `password`)

---

## 4. Building Local Custom Docker Images

If you have made code changes in [`backend/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend) or [`frontend/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/frontend) and want to test them in Docker:

### Option A: Build Standalone Image from Source

Run the docker build command from the root directory:

```bash
docker build -t custom-doccano:latest -f docker/Dockerfile .
```

Run your custom built image:
```bash
docker run -d --name my-doccano -p 8000:8000 custom-doccano:latest
```

### Option B: Build Docker Compose Images Locally

To test local frontend and backend changes in Docker Compose, build the custom images specified in [`docker/Dockerfile.prod`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docker/Dockerfile.prod) and [`docker/Dockerfile.nginx`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docker/Dockerfile.nginx):

```bash
# Build backend image
docker build -t doccano/doccano:backend -f docker/Dockerfile.prod .

# Build frontend Nginx image
docker build -t doccano/doccano:frontend -f docker/Dockerfile.nginx .

# Start Compose stack using locally built images
docker compose -f docker/docker-compose.prod.yml --env-file docker/.env up -d
```

---

## 5. Testing & Validation Checklist

Once your containers are running, perform the following verification steps:

1. **User Authentication**:
   - Navigate to [http://localhost](http://localhost) (or `http://localhost:8000` for standalone).
   - Sign in with `ADMIN_USERNAME` and `ADMIN_PASSWORD`.
2. **Create Project**:
   - Click **Create Project** -> Select **Text Classification**.
   - Verify project creation succeeds.
3. **Dataset Import Test**:
   - Upload a test JSONL or CSV file via **Dataset** -> **Import Dataset**.
   - Check Flower dashboard ([http://localhost:5555](http://localhost:5555)) to verify Celery processed the import task.
4. **Data Annotation**:
   - Open **Annotate** tab and apply labels to an example text.
5. **Dataset Export Test**:
   - Click **Actions** -> **Export Dataset** -> Select format (JSONL) and verify file download.

---

## 6. OS-Specific Troubleshooting

### macOS (Apple Silicon M1/M2/M3)
* **Issue**: Architecture platform mismatch warnings (`linux/amd64`).
* **Fix**: Docker Desktop automatically handles platform translation. If building custom images locally, you can explicitly set `--platform linux/amd64` or build natively.

### Linux (Permission & Socket Errors)
* **Issue**: `permission denied while trying to connect to the Docker daemon socket`.
* **Fix**: Ensure your user is in the `docker` group:
  ```bash
  sudo usermod -aG docker $USER
  newgrp docker
  ```
* **Issue**: Port 80 already in use by local Nginx/Apache.
* **Fix**: Modify host port mapping in [`docker/docker-compose.prod.yml`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docker/docker-compose.prod.yml#L86) under `nginx.ports` from `80:8080` to `8080:8080`.

### Windows (WSL 2 & Line Endings)
* **Issue**: `\r`: command not found or shell script errors inside container.
* **Fix**: Git on Windows may convert LF line endings to CRLF. Configure Git to keep LF line endings:
  ```powershell
  git config --global core.autocrlf false
  ```
* **Issue**: Docker Compose file path issues in PowerShell.
* **Fix**: Use standard relative forward slashes or backslashes when executing:
  ```powershell
  docker compose -f .\docker\docker-compose.prod.yml --env-file .\docker\.env up -d
  ```

---

## 7. Cleanup & Teardown

To stop and remove all containers, networks, and volumes:

* **Stop Docker Compose Stack**:
  ```bash
  docker compose -f docker/docker-compose.prod.yml down
  ```

* **Stop and Remove Volumes (Deletes Database Data)**:
  ```bash
  docker compose -f docker/docker-compose.prod.yml down -v
  ```

* **Clean up dangling images**:
  ```bash
  docker system prune -f
  ```
