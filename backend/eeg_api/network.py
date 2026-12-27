import ipaddress
import urllib.request

from django.conf import settings

from eeg_api.models import SystemSettings

COMPUTER, LAB, ELSEWHERE, ENTRANCE = 'computer', 'lab', 'elsewhere', 'entrance'
WITHOUT_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
PRIVATE = [ipaddress.ip_network(text) for text in
           ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16', 'fc00::/7', 'fe80::/10')]


def parse_address(text):
    text = str(text or '').strip().strip('[]').split('%', 1)[0]
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return None
    return getattr(address, 'ipv4_mapped', None) or address


def parse_network(text):
    try:
        return ipaddress.ip_network(str(text or '').strip(), strict=False)
    except ValueError:
        return None


def is_inside(address, networks):
    return address is not None and any(address.version == network.version and address in network for network in networks)


def proxy_networks():
    return [network for network in (parse_network(text) for text in settings.EEG_PROXY_ADDRESSES) if network]


def from_proxy(request):
    networks = proxy_networks()
    if not networks or not is_inside(parse_address(request.META.get('REMOTE_ADDR')), networks):
        return False
    host = str(request.META.get('HTTP_X_FORWARDED_HOST') or request.META.get('HTTP_HOST') or '').split(':')[0].lower()
    return bool(request.META.get('HTTP_X_FORWARDED_FOR')) or host == settings.EEG_PUBLIC_HOST


def client_address(request):
    meta = getattr(request, 'META', None) or {}
    remote = parse_address(meta.get('REMOTE_ADDR'))
    if remote is None or not from_proxy(request):
        return remote
    networks = proxy_networks()
    for text in reversed(str(meta.get('HTTP_X_FORWARDED_FOR') or '').split(',')):
        address = parse_address(text)
        if address is None:
            return None
        if not is_inside(address, networks):
            return address
    return None


def is_this_computer(request):
    address = client_address(request)
    return address is not None and address.is_loopback


def at_entrance(request):
    return str(request.META.get('SERVER_PORT') or '') == str(settings.EEG_PARTICIPANT_PORT)


def lab_networks():
    chosen = [network for network in (parse_network(text) for text in SystemSettings.load().lab_networks or []) if network]
    return chosen or PRIVATE


def place_of(request):
    if at_entrance(request):
        return ENTRANCE
    address = client_address(request)
    if address is None:
        return ELSEWHERE
    if address.is_loopback or str(address) in settings.EEG_LAN_ADDRESSES:
        return COMPUTER
    return LAB if is_inside(address, lab_networks()) else ELSEWHERE


def suggested_networks():
    found = []
    for text in settings.EEG_LAN_ADDRESSES:
        address = parse_address(text)
        if address is not None and address.version == 4:
            network = str(ipaddress.ip_network(f'{address}/24', strict=False))
            if network not in found:
                found.append(network)
    return found
