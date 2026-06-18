import argparse

from .manager import initialize, renew_all, renew_one


def main() -> None:
    parser = argparse.ArgumentParser(description="MCSManager Auto SSL Manager")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Initialize folders, SQLite, YAML and Root CA")
    renew = sub.add_parser("renew", help="Issue/renew certificates for all nodes")
    renew.add_argument("--sync", action="store_true", help="Synchronize certificates and restart MCSManager")
    renew.add_argument("--force", action="store_true", help="Force renewal even if not near expiry")
    one = sub.add_parser("renew-node", help="Issue/renew one node")
    one.add_argument("name")
    one.add_argument("--sync", action="store_true")
    one.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.command == "init":
        initialize()
    elif args.command == "renew":
        renew_all(sync=args.sync, force=args.force)
    elif args.command == "renew-node":
        renew_one(args.name, sync=args.sync, force=args.force)


if __name__ == "__main__":
    main()
