from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
CERTS_DIR = BASE_DIR / "certs"
CA_DIR = BASE_DIR / "ca"
WEB_DIR = BASE_DIR / "web"
DATABASE_DIR = BASE_DIR / "database"
DB_PATH = DATABASE_DIR / "nodes.db"
NODES_YAML = CONFIG_DIR / "nodes.yaml"
ROOT_CA_DAYS = 3650
NODE_CERT_DAYS = 1095
RENEW_BEFORE_DAYS = 30


def ensure_directories() -> None:
    for path in (CONFIG_DIR, CERTS_DIR, CA_DIR, WEB_DIR, DATABASE_DIR):
        path.mkdir(parents=True, exist_ok=True)
