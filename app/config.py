from pathlib import Path

try:
    import yaml
except ModuleNotFoundError:  # lightweight fallback keeps CLI init usable before dependencies are installed
    yaml = None

from .database import upsert_node
from .settings import NODES_YAML, ensure_directories

DEFAULT_CONFIG_TEXT = """nodes:
  - name: node-linux-1
    host: 192.168.1.10
    platform: linux
    ssh_port: 22
    username: root
    cert_path: /opt/mcsmanager/web/ssl/cert.pem
    key_path: /opt/mcsmanager/web/ssl/key.pem
    restart_command: systemctl restart mcsmanager
    enabled: false
  - name: node-windows-1
    host: 192.168.1.20
    platform: windows
    ssh_port: 22
    username: Administrator
    cert_path: C:/MCSManager/ssl/cert.pem
    key_path: C:/MCSManager/ssl/key.pem
    restart_command: Restart-Service MCSManager
    enabled: false
"""

DEFAULT_CONFIG = {
    "nodes": [
        {
            "name": "node-linux-1",
            "host": "192.168.1.10",
            "platform": "linux",
            "ssh_port": 22,
            "username": "root",
            "cert_path": "/opt/mcsmanager/web/ssl/cert.pem",
            "key_path": "/opt/mcsmanager/web/ssl/key.pem",
            "restart_command": "systemctl restart mcsmanager",
            "enabled": False,
        },
        {
            "name": "node-windows-1",
            "host": "192.168.1.20",
            "platform": "windows",
            "ssh_port": 22,
            "username": "Administrator",
            "cert_path": "C:/MCSManager/ssl/cert.pem",
            "key_path": "C:/MCSManager/ssl/key.pem",
            "restart_command": "Restart-Service MCSManager",
            "enabled": False,
        },
    ]
}

REQUIRED = {"name", "host", "platform", "username", "cert_path", "key_path", "restart_command"}


def create_default_config(path: Path = NODES_YAML) -> None:
    ensure_directories()
    if not path.exists():
        if yaml is None:
            path.write_text(DEFAULT_CONFIG_TEXT, encoding="utf-8")
        else:
            path.write_text(yaml.safe_dump(DEFAULT_CONFIG, sort_keys=False, allow_unicode=True), encoding="utf-8")


def load_nodes(path: Path = NODES_YAML) -> list[dict]:
    create_default_config(path)
    text = path.read_text(encoding="utf-8")
    data = _fallback_load(text) if yaml is None else (yaml.safe_load(text) or {})
    nodes = data.get("nodes", [])
    if not isinstance(nodes, list):
        raise ValueError("config/nodes.yaml must contain a 'nodes' list")
    normalized = []
    for node in nodes:
        missing = REQUIRED - set(node)
        if missing:
            raise ValueError(f"Node {node.get('name', '<unknown>')} missing: {', '.join(sorted(missing))}")
        platform = str(node["platform"]).lower()
        if platform not in {"linux", "windows"}:
            raise ValueError(f"Node {node['name']} platform must be linux or windows")
        normalized.append({
            "name": str(node["name"]),
            "host": str(node["host"]),
            "platform": platform,
            "ssh_port": int(node.get("ssh_port", 22)),
            "username": str(node["username"]),
            "cert_path": str(node["cert_path"]),
            "key_path": str(node["key_path"]),
            "restart_command": str(node["restart_command"]),
            "enabled": 1 if bool(node.get("enabled", True)) else 0,
        })
    return normalized


def sync_yaml_to_db() -> list[dict]:
    nodes = load_nodes()
    for node in nodes:
        upsert_node(node)
    return nodes


def _fallback_load(text: str) -> dict:
    """Parse the project's simple nodes.yaml shape when PyYAML is unavailable."""
    nodes: list[dict] = []
    current: dict | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line == "nodes:":
            continue
        if line.startswith("- "):
            if current:
                nodes.append(current)
            current = {}
            line = line[2:].strip()
        if ":" in line and current is not None:
            key, value = line.split(":", 1)
            value = value.strip().strip("\'\"")
            current[key.strip()] = value.lower() == "true" if value.lower() in {"true", "false"} else value
    if current:
        nodes.append(current)
    return {"nodes": nodes}
