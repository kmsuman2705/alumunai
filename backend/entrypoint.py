#!/usr/bin/env python3
"""Container entrypoint. Binds uvicorn to the container's own private IP (e.g. the ECS task ENI)
instead of 0.0.0.0, so the service is reachable by the load balancer but not on every interface."""
import os
import socket

host = os.environ.get("BIND_HOST") or socket.gethostbyname(socket.gethostname())
port = os.environ.get("PORT", "8000")
os.execvp("uvicorn", ["uvicorn", "app.main:app", "--host", host, "--port", port,
                      "--proxy-headers", "--forwarded-allow-ips", "*"])
