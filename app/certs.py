import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .settings import CA_DIR, CERTS_DIR, NODE_CERT_DAYS, RENEW_BEFORE_DAYS, ROOT_CA_DAYS, ensure_directories

CA_KEY = CA_DIR / "rootCA.key"
CA_CERT = CA_DIR / "rootCA.pem"


def run_openssl(args: list[str]) -> None:
    subprocess.run(["openssl", *args], check=True, capture_output=True, text=True)


def ensure_root_ca() -> None:
    ensure_directories()
    if CA_KEY.exists() and CA_CERT.exists():
        return
    run_openssl(["genrsa", "-out", str(CA_KEY), "4096"])
    run_openssl([
        "req", "-x509", "-new", "-nodes", "-key", str(CA_KEY), "-sha256", "-days", str(ROOT_CA_DAYS),
        "-out", str(CA_CERT), "-subj", "/C=CN/O=MCSManager Auto SSL/CN=MCSManager Auto SSL Root CA",
    ])


def node_dir(name: str) -> Path:
    path = CERTS_DIR / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def cert_paths(name: str) -> dict[str, Path]:
    path = node_dir(name)
    return {
        "key": path / "key.pem",
        "csr": path / "node.csr",
        "cert": path / "cert.pem",
        "ext": path / "openssl.ext",
        "chain": path / "fullchain.pem",
    }


def write_ext(paths: dict[str, Path], node: dict) -> None:
    dns = node["host"] if not node["host"].replace(".", "").isdigit() else node["name"]
    ip_line = f"IP.1 = {node['host']}" if node["host"].replace(".", "").isdigit() else ""
    paths["ext"].write_text(
        "authorityKeyIdentifier=keyid,issuer\n"
        "basicConstraints=CA:FALSE\n"
        "keyUsage = digitalSignature, nonRepudiation, keyEncipherment, dataEncipherment\n"
        "extendedKeyUsage = serverAuth\n"
        "subjectAltName = @alt_names\n\n"
        "[alt_names]\n"
        f"DNS.1 = {dns}\n"
        f"DNS.2 = {node['name']}\n"
        f"{ip_line}\n",
        encoding="utf-8",
    )


def cert_not_after(cert: Path) -> datetime | None:
    if not cert.exists():
        return None
    result = subprocess.run(["openssl", "x509", "-enddate", "-noout", "-in", str(cert)], check=True, capture_output=True, text=True)
    value = result.stdout.strip().split("=", 1)[1]
    return datetime.strptime(value, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)


def needs_renewal(cert: Path) -> bool:
    not_after = cert_not_after(cert)
    if not_after is None:
        return True
    days_left = (not_after - datetime.now(timezone.utc)).days
    return days_left <= RENEW_BEFORE_DAYS


def issue_node_certificate(node: dict, force: bool = False) -> datetime:
    ensure_root_ca()
    paths = cert_paths(node["name"])
    if not force and not needs_renewal(paths["cert"]):
        return cert_not_after(paths["cert"])  # type: ignore[return-value]
    run_openssl(["genrsa", "-out", str(paths["key"]), "2048"])
    run_openssl(["req", "-new", "-key", str(paths["key"]), "-out", str(paths["csr"]), "-subj", f"/CN={node['name']}"])
    write_ext(paths, node)
    run_openssl([
        "x509", "-req", "-in", str(paths["csr"]), "-CA", str(CA_CERT), "-CAkey", str(CA_KEY),
        "-CAcreateserial", "-out", str(paths["cert"]), "-days", str(NODE_CERT_DAYS), "-sha256", "-extfile", str(paths["ext"]),
    ])
    paths["chain"].write_text(paths["cert"].read_text(encoding="utf-8") + CA_CERT.read_text(encoding="utf-8"), encoding="utf-8")
    return cert_not_after(paths["cert"])  # type: ignore[return-value]
