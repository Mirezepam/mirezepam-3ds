"""UPnP minimo: abre/cierra el puerto de Mirezepam en el router para usarlo desde internet.

Sin dependencias: SSDP para encontrar el router y SOAP para AddPortMapping.
"""
import ipaddress
import re
import socket
import urllib.parse
import urllib.request

SERVICIOS = ("urn:schemas-upnp-org:service:WANIPConnection:2",
             "urn:schemas-upnp-org:service:WANIPConnection:1",
             "urn:schemas-upnp-org:service:WANPPPConnection:1")


def _descubrir(timeout=2.0):
    msg = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\n"
           "ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n").encode()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    s.sendto(msg, ("239.255.255.250", 1900))
    lugares = []
    try:
        while True:
            datos, _ = s.recvfrom(2048)
            m = re.search(rb"(?im)^location:\s*(\S+)", datos)
            if m and m.group(1).decode() not in lugares:
                lugares.append(m.group(1).decode())
    except socket.timeout:
        pass
    finally:
        s.close()
    return lugares


def _control(lugar):
    xml = urllib.request.urlopen(lugar, timeout=4).read().decode("utf-8", "replace")
    for servicio in SERVICIOS:
        i = xml.find(servicio)
        if i < 0:
            continue
        m = re.search(r"<controlURL>\s*([^<]+?)\s*</controlURL>", xml[i:])
        if m:
            return urllib.parse.urljoin(lugar, m.group(1)), servicio
    return None, None


def _soap(url, servicio, accion, args):
    cuerpo = "".join(f"<{k}>{v}</{k}>" for k, v in args.items())
    sobre = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
             's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
             f'<u:{accion} xmlns:u="{servicio}">{cuerpo}</u:{accion}></s:Body></s:Envelope>').encode()
    req = urllib.request.Request(url, data=sobre, headers={
        "Content-Type": 'text/xml; charset="utf-8"', "SOAPAction": f'"{servicio}#{accion}"'})
    return urllib.request.urlopen(req, timeout=5).read().decode("utf-8", "replace")


def _ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    finally:
        s.close()


def es_privada(ip):
    """IP privada o de CGNAT (100.64/10): desde internet no se llega."""
    try:
        a = ipaddress.ip_address(ip)
        return a.is_private or a in ipaddress.ip_network("100.64.0.0/10")
    except ValueError:
        return True


class Router:
    def __init__(self):
        self.url = self.servicio = None

    def encontrar(self):
        for lugar in _descubrir():
            try:
                self.url, self.servicio = _control(lugar)
            except OSError:
                continue
            if self.url:
                return True
        return False

    def ip_externa(self):
        r = _soap(self.url, self.servicio, "GetExternalIPAddress", {})
        m = re.search(r"<NewExternalIPAddress>([^<]*)</NewExternalIPAddress>", r)
        return m.group(1) if m else ""

    def abrir(self, puerto, descripcion="Mirezepam"):
        _soap(self.url, self.servicio, "AddPortMapping", {
            "NewRemoteHost": "", "NewExternalPort": puerto, "NewProtocol": "TCP",
            "NewInternalPort": puerto, "NewInternalClient": _ip_local(), "NewEnabled": 1,
            "NewPortMappingDescription": descripcion, "NewLeaseDuration": 0})

    def cerrar(self, puerto):
        _soap(self.url, self.servicio, "DeletePortMapping", {
            "NewRemoteHost": "", "NewExternalPort": puerto, "NewProtocol": "TCP"})
