import shlex
import subprocess
from pathlib import Path

from .certs import cert_paths


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def remote_spec(node: dict, remote_path: str) -> str:
    return f"{node['username']}@{node['host']}:{remote_path}"


def shell_quote(path: str) -> str:
    return shlex.quote(path)


def sync_certificate(node: dict) -> None:
    paths = cert_paths(node["name"])
    if node["platform"] == "linux":
        sync_linux(node, paths["cert"], paths["key"])
    elif node["platform"] == "windows":
        sync_windows(node, paths["cert"], paths["key"])
    else:
        raise ValueError(f"Unsupported platform: {node['platform']}")


def sync_linux(node: dict, cert: Path, key: Path) -> None:
    port = str(node.get("ssh_port", 22))
    cert_dir = str(Path(node["cert_path"]).parent)
    key_dir = str(Path(node["key_path"]).parent)
    run(["ssh", "-p", port, f"{node['username']}@{node['host']}", f"mkdir -p {shell_quote(cert_dir)} {shell_quote(key_dir)}"])
    run(["scp", "-P", port, str(cert), remote_spec(node, node["cert_path"])])
    run(["scp", "-P", port, str(key), remote_spec(node, node["key_path"])])
    run(["ssh", "-p", port, f"{node['username']}@{node['host']}", node["restart_command"]])


def sync_windows(node: dict, cert: Path, key: Path) -> None:
    port = str(node.get("ssh_port", 22))
    cert_dir = node["cert_path"].replace("/", "\\").rsplit("\\", 1)[0]
    key_dir = node["key_path"].replace("/", "\\").rsplit("\\", 1)[0]
    mkdir = f'powershell -NoProfile -Command "New-Item -ItemType Directory -Force -Path \'{cert_dir}\',\'{key_dir}\'"'
    run(["ssh", "-p", port, f"{node['username']}@{node['host']}", mkdir])
    run(["scp", "-P", port, str(cert), remote_spec(node, node["cert_path"])])
    run(["scp", "-P", port, str(key), remote_spec(node, node["key_path"])])
    run(["ssh", "-p", port, f"{node['username']}@{node['host']}", node["restart_command"]])
