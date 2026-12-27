import ipaddress
import os
import socket
from urllib.parse import urlsplit

LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}
DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"
APP_PORTS = (8000, 5173)
HIDDEN_ORIGIN = "null"


def env_flag(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def lan_addresses() -> list[str]:
    addresses = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("10.255.255.255", 1))
            addresses.append(probe.getsockname()[0])
    except OSError:
        pass
    try:
        addresses += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return [address for address in dict.fromkeys(addresses) if not address.startswith("127.")]


def lan_origins(addresses, hostname: str = "", ports=APP_PORTS) -> set[str]:
    hosts = list(addresses) + ([hostname, hostname.lower()] if hostname else [])
    return {f"http://{host}:{port}" for host in hosts if host for port in ports}


def configured_origins() -> set[str]:
    return {part.strip() for part in os.environ.get("ENGINE_ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",") if part.strip()}


def normalize_host(host) -> str:
    text = str(host or "").strip()
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return text
    if address.version == 6 and address.ipv4_mapped:
        return str(address.ipv4_mapped)
    return str(address)


LAN_MODE = env_flag("EEG_LAN")
OWN_ADDRESSES = set(lan_addresses()) if LAN_MODE else set()
LAN_ORIGINS = lan_origins(sorted(OWN_ADDRESSES), socket.gethostname()) if LAN_MODE else set()
ALLOWED_ORIGINS = configured_origins() | LAN_ORIGINS
ALLOW_REMOTE = env_flag("ENGINE_ALLOW_REMOTE_TRIGGERS")


def is_this_computer(host) -> bool:
    host = normalize_host(host)
    return host in LOOPBACK_HOSTS or host.startswith("127.") or host in OWN_ADDRESSES


def is_lab_network(host) -> bool:
    try:
        return ipaddress.ip_address(normalize_host(host)).is_private
    except ValueError:
        return False


def _name_in(address) -> str:
    try:
        return urlsplit(str(address or "")).hostname or ""
    except ValueError:
        return "?"


def is_own_name(name: str) -> bool:
    if not name or name in LOOPBACK_HOSTS or name.split(".")[0] == socket.gethostname().split(".")[0].lower():
        return True
    return name in {_name_in(origin) for origin in ALLOWED_ORIGINS}


def _is_address(name: str) -> bool:
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return False
    return True


def is_foreign_page(origin) -> bool:
    if origin == HIDDEN_ORIGIN:
        return True
    name = _name_in(origin)
    return str(origin or "").startswith(("http://", "https://")) and not (is_own_name(name) or is_lab_network(name))


def _is_known_page(origin, host) -> bool:
    if origin is not None:
        return origin in ALLOWED_ORIGINS
    name = _name_in(f"//{host or ''}")
    return is_own_name(name) or _is_address(name)


def may_control(origin, client_host, host="") -> bool:
    if not _is_known_page(origin, host):
        return False
    return ALLOW_REMOTE or is_this_computer(client_host)


def is_loopback_origin(origin) -> bool:
    try:
        host = urlsplit(str(origin)).hostname or ""
    except ValueError:
        return True
    return host in LOOPBACK_HOSTS or host.startswith("127.") or host == "[::1]"


def may_view(origin, client_host, host="") -> bool:
    if may_control(origin, client_host, host):
        return True
    return bool(LAN_MODE and origin and origin in ALLOWED_ORIGINS and not is_loopback_origin(origin)
                and is_lab_network(client_host))


def client_host(connection) -> str | None:
    return connection.client.host if connection.client else None


def connection_may_control(connection) -> bool:
    return may_control(connection.headers.get("origin"), client_host(connection), connection.headers.get("host"))


def connection_may_view(connection) -> bool:
    return may_view(connection.headers.get("origin"), client_host(connection), connection.headers.get("host"))


def describe() -> str:
    if not LAN_MODE:
        return "control and status pages: this computer only"
    shown = ", ".join(sorted(origin for origin in LAN_ORIGINS if origin.endswith(":8000"))) or "-"
    return f"lab network mode: status pages also on tablets of the lab network ({shown}); triggers and control " \
           f"{'from other computers too (ENGINE_ALLOW_REMOTE_TRIGGERS=1)' if ALLOW_REMOTE else 'on this computer only'}"
