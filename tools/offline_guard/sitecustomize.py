"""Disable network access during saved-output reproduction, including subprocesses."""
import os
import socket


if os.environ.get("JUDGE_AUDIT_OFFLINE") == "1":
    def blocked(*args, **kwargs):
        raise RuntimeError("Network access is disabled during offline reproduction. Use the bundled data.")

    socket.socket.connect = blocked
    socket.socket.connect_ex = blocked
    socket.socket.sendto = blocked
    socket.create_connection = blocked
    socket.getaddrinfo = blocked
    os.environ["JUDGE_AUDIT_GUARD_ACTIVE"] = "1"
