from .certs import issue_node_certificate
from .config import sync_yaml_to_db
from .database import get_node, list_nodes, update_node_status
from .sync import sync_certificate


def initialize() -> None:
    from .database import init_db
    from .settings import ensure_directories
    from .config import create_default_config
    from .certs import ensure_root_ca

    ensure_directories()
    create_default_config()
    init_db()
    ensure_root_ca()
    sync_yaml_to_db()


def process_node(node: dict, sync: bool = True, force: bool = False) -> None:
    if not int(node.get("enabled", 1)):
        update_node_status(node["name"], "disabled", "Node is disabled")
        return
    try:
        not_after = issue_node_certificate(node, force=force)
        if sync:
            sync_certificate(node)
        update_node_status(node["name"], "ok", "Certificate issued and synchronized" if sync else "Certificate issued", not_after.isoformat(), sync)
    except Exception as exc:  # noqa: BLE001 - persisted for dashboard visibility
        update_node_status(node["name"], "error", str(exc))
        raise


def renew_all(sync: bool = True, force: bool = False) -> None:
    sync_yaml_to_db()
    for row in list_nodes():
        process_node(dict(row), sync=sync, force=force)


def renew_one(name: str, sync: bool = True, force: bool = False) -> None:
    row = get_node(name)
    if row is None:
        raise ValueError(f"Node not found: {name}")
    process_node(dict(row), sync=sync, force=force)
