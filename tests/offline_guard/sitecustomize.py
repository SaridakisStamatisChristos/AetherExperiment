"""Qualification guard, not an OS sandbox. Only loopback TCP and local IPC."""
import socket,ipaddress
_original_connect=socket.socket.connect
_original_connect_ex=socket.socket.connect_ex
_original_getaddrinfo=socket.getaddrinfo
_original_sendto=socket.socket.sendto
def local(host):
    if host in ("localhost",None,""):return True
    try:return ipaddress.ip_address(str(host).split("%")[0]).is_loopback
    except ValueError:return False
def check(addr):
    if isinstance(addr,tuple) and not local(addr[0]):raise OSError("Aether offline qualification: external network blocked")
def connect(self,address):
    check(address);return _original_connect(self,address)
def connect_ex(self,address):
    check(address);return _original_connect_ex(self,address)
def getaddrinfo(host,*a,**kw):
    if not local(host):raise OSError("Aether offline qualification: external DNS blocked")
    return _original_getaddrinfo(host,*a,**kw)
def sendto(self,data,*a):
    if a:check(a[-1])
    return _original_sendto(self,data,*a)
socket.socket.connect=connect
socket.socket.connect_ex=connect_ex
socket.getaddrinfo=getaddrinfo
socket.socket.sendto=sendto
