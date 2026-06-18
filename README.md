# MCSManager Auto SSL Manager

MCSManager Auto SSL Manager 是一个用于集中管理大量 MCSManager 节点 HTTPS 证书的 Python3 项目。它使用 OpenSSL 自动生成 Root CA、签发节点证书、在证书剩余 30 天时自动续签，并可通过 SSH/SCP 同步到 Linux 或 Windows 节点后重启 MCSManager。

## 功能

- Python3 + FastAPI Web Dashboard
- OpenSSL Root CA 自动生成，有效期 3650 天
- 节点证书自动签发，有效期 1095 天
- 剩余 30 天自动续签
- YAML 节点配置：`config/nodes.yaml`
- SQLite 节点状态数据库：`database/nodes.db`
- 支持 Linux 和 Windows 节点同步证书
- 支持同步后执行自定义 MCSManager 重启命令
- Docker / docker compose 部署
- systemd Dashboard 服务与每日续签 timer
- 一键初始化命令与 Dashboard 按钮

## 目录结构

```text
/app        Python 应用代码
/config     YAML 节点配置
/certs      节点证书输出
/ca         Root CA 私钥与证书
/web        Dashboard 模板
/database   SQLite 数据库
```

## 环境依赖

- Python 3.10+
- OpenSSL
- OpenSSH client（用于同步证书）

## 快速开始

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.cli init
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

访问 `http://服务器IP:8000` 打开 Dashboard。

## 配置节点

编辑 `config/nodes.yaml`：

```yaml
nodes:
  - name: node-linux-1
    host: 192.168.1.10
    platform: linux
    ssh_port: 22
    username: root
    cert_path: /opt/mcsmanager/web/ssl/cert.pem
    key_path: /opt/mcsmanager/web/ssl/key.pem
    restart_command: systemctl restart mcsmanager
    enabled: true
  - name: node-windows-1
    host: 192.168.1.20
    platform: windows
    ssh_port: 22
    username: Administrator
    cert_path: C:/MCSManager/ssl/cert.pem
    key_path: C:/MCSManager/ssl/key.pem
    restart_command: Restart-Service MCSManager
    enabled: true
```

> Windows 节点需要启用 OpenSSH Server，并允许当前管理端使用密钥登录。

## CLI 使用

初始化目录、Root CA、SQLite 和默认配置：

```bash
python -m app.cli init
```

为所有节点签发或在剩余 30 天内续签（不同步）：

```bash
python -m app.cli renew
```

为所有节点签发/续签并同步证书、重启 MCSManager：

```bash
python -m app.cli renew --sync
```

强制重签单个节点：

```bash
python -m app.cli renew-node node-linux-1 --force --sync
```

## Docker 部署

```bash
docker compose up -d --build
```

容器会挂载 `config`、`certs`、`ca`、`database` 和只读 SSH 密钥目录。首次启动后进入 Dashboard 点击“一键初始化”，或执行：

```bash
docker compose exec mcsmanager-auto-ssl python -m app.cli init
```

## systemd 部署

假设项目部署到 `/opt/MCSMSSLAuto`：

```bash
sudo cp deploy/systemd/*.service deploy/systemd/*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mcsmanager-auto-ssl.service
sudo systemctl enable --now mcsmanager-auto-ssl-renew.timer
```

续签 timer 每天运行 `python3 -m app.cli renew --sync`。只有证书不存在或剩余有效期小于等于 30 天时才会重新签发。

## 证书文件

- Root CA 私钥：`ca/rootCA.key`
- Root CA 证书：`ca/rootCA.pem`
- 节点私钥：`certs/<node>/key.pem`
- 节点证书：`certs/<node>/cert.pem`
- 节点完整链：`certs/<node>/fullchain.pem`

请妥善保护 `ca/rootCA.key`。
