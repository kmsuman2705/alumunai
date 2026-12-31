#!/usr/bin/env python3
"""Container entrypoint.

By default uvicorn binds to the container's own private IP (e.g. an ECS task ENI),
so on Fargate the service is reachable by the load balancer but not on every
interface. Set BIND_HOST=0.0.0.0 when running behind Docker Compose / Nginx on a
single host (Lightsail), where the container gets its own bridge network.
"""
import os
import socket

host = os.environ.get("BIND_HOST") or socket.gethostbyname(socket.gethostname())
port = os.environ.get("PORT", "8000")
os.execvp("uvicorn", ["uvicorn", "app.main:app", "--host", host, "--port", port,
                      "--proxy-headers", "--forwarded-allow-ips", "*"])
