# Setup and configuration

[Back to README](../README.md) · [Documentation index](README.md)

### Prerequisites

Python, Git (if cloning), an authorized MongoDB Atlas database user and a permitted network/IP address. Cloudinary is optional for local photo uploads. Use an Atlas deployment that supports multi-document transactions for checkout.

The following commands use Windows PowerShell from the repository root.

```powershell
git clone https://github.com/Rosalyn-DSAI/EcoCraft_Marketplace.git
cd EcoCraft_Marketplace
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

If you already have the project, skip cloning and open its root folder. Edit `.env` locally with your own authorized configuration. Generate a secret using:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

| Environment variable | Purpose |
| --- | --- |
| `MONGO_URI`, `MONGO_USERNAME`, `MONGO_PASSWORD` | Atlas connection details; URI without embedded credentials |
| `MONGO_DB_NAME` | Target database (default `ecocraft`) |
| `JWT_SECRET_KEY`, `JWT_EXP_MINUTES` | Token signing secret and expiry (60 minutes by default) |
| `ENABLE_TEAM_DEMO_WRITES`, `ENABLE_DEV_WRITES` | Explicit write opt-ins, disabled by default |
| `MONGO_TIMEOUT_MS`, `ALLOWED_ORIGINS` | Connection timeout and permitted API origins |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Optional server-side photo upload configuration |

Never commit `.env` or share working credentials. For the shared `ecocraft` database, enable `ENABLE_TEAM_DEMO_WRITES=true` only with team approval, a backup and authorized demo records; keep `ENABLE_DEV_WRITES=false`. Original seeded users and products remain protected by record-level checks. Use appropriate database permissions as well.

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5000
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/). Check `/api/health` for Flask and `/api/health/db` for Atlas connectivity. See [image upload setup](PRODUCT_IMAGE_UPLOAD.md) for optional Cloudinary configuration.
