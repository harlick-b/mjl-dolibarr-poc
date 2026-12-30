"""Local disposable Docker check; never uses the ministry VM or its services."""

import json
import subprocess
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]


def docker(*args):
    return subprocess.run(
        ["docker", *args], check=True, capture_output=True, text=True, timeout=60
    ).stdout


def test_internal_http_preserves_callback_and_rejects_forwarded_spoofing(tmp_path):
    suffix = uuid4().hex[:12]
    network = "sigre-gateway-check-" + suffix
    backend = network + "-backend"
    gateway = network + "-gateway"
    responder = tmp_path / "responder.py"
    responder.write_text("""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        if self.path == "/api/slash":
            self.send_response(307)
            target = "http://" + self.headers["Host"] + "/api/slash/"
            self.send_header("Location", target)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        body = {"path": self.path, "headers": dict(self.headers)}
        self.wfile.write(json.dumps(body).encode())
HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
""")
    maintenance = tmp_path / "maintenance"
    maintenance.mkdir()
    # Container users must be able to read only these disposable test files.
    tmp_path.chmod(0o755)
    try:
        docker("network", "create", "--internal", network)
        docker(
            "run",
            "-d",
            "--pull",
            "never",
            "--name",
            backend,
            "--network",
            network,
            "--network-alias",
            "backend",
            "-v",
            f"{responder}:/tmp/responder.py:ro",
            "mjl-backend:20261228-a014a1a2",
            "python",
            "/tmp/responder.py",
        )
        mounts = [
            (ROOT / "frontend/nginx.vm.http.conf", "/etc/nginx/nginx.conf"),
            (ROOT / "frontend/nginx-server.vm.conf", "/etc/nginx/mjl-server.conf"),
            (
                ROOT / "frontend/nginx-security-headers.vm.conf",
                "/etc/nginx/mjl-security-headers.conf",
            ),
            (
                ROOT / "frontend/nginx-browser-security-headers.vm.conf",
                "/etc/nginx/mjl-browser-security-headers.conf",
            ),
            (maintenance, "/run/mjl-maintenance"),
        ]
        options = [
            item
            for source, target in mounts
            for item in ("-v", f"{source}:{target}:ro")
        ]
        docker(
            "run",
            "-d",
            "--pull",
            "never",
            "--name",
            gateway,
            "--network",
            network,
            "--network-alias",
            "gateway",
            *options,
            "mjl-gateway:20261228-a014a1a2",
        )
        docker("exec", gateway, "nginx", "-t")
        for attempt in range(15):
            try:
                output = docker(
                    "exec",
                    backend,
                    "python",
                    "-c",
                    """
import http.client, json
connection = http.client.HTTPConnection("gateway", 8080, timeout=3)
headers = {"Host": "pprod-finex.justice.bj",
           "Origin": "https://pprod-finex.justice.bj",
           "X-MJL-Client-IP": "198.51.100.99", "X-Forwarded-For": "198.51.100.99",
           "Forwarded": "for=198.51.100.99;proto=http", "X-Forwarded-Proto": "http",
           "X-Forwarded-Host": "attacker.example", "X-Forwarded-Port": "81"}
connection.request("GET", "/auth/callback?code=disposable&state=probe", headers=headers)
response = connection.getresponse()
body = json.loads(response.read())
assert response.status == 200
assert body["path"] == "/api/v1/auth/keycloak/callback?code=disposable&state=probe"
actual = {k.lower(): v for k, v in body["headers"].items()}
assert actual["host"] == "pprod-finex.justice.bj"
assert actual["origin"] == "https://pprod-finex.justice.bj"
assert actual["x-mjl-client-ip"] != "198.51.100.99"
for name in ("forwarded", "x-forwarded-for", "x-forwarded-proto",
             "x-forwarded-host", "x-forwarded-port"):
    assert name not in actual
assert response.getheader("Referrer-Policy") == "no-referrer"
assert response.getheader("Strict-Transport-Security") == "max-age=31536000"
connection.request("GET", "/api/slash", headers=headers)
response = connection.getresponse()
assert response.status == 307
assert response.getheader("Location") == "/api/slash/"
response.read()
connection.request("GET", "/login", headers=headers)
response = connection.getresponse()
assert response.status == 200
assert "text/html" in response.getheader("Content-Type")
response.read()
connection.close()
print("callback, headers, relative redirect and SPA: OK")
""",
                )
                assert "SPA: OK" in output
                break
            except subprocess.CalledProcessError:
                if attempt == 14:
                    raise
                time.sleep(0.2)
        maintenance.joinpath("enabled").touch()
        docker(
            "exec",
            backend,
            "python",
            "-c",
            """
import http.client
c = http.client.HTTPConnection("gateway", 8080, timeout=3)
c.request("GET", "/login")
r = c.getresponse()
assert r.status == 503
c.close()
""",
        )
        config = json.loads(
            docker(
                "compose",
                "-f",
                str(ROOT / "deploy/vm/compose.vm.vault.example.yaml"),
                "config",
                "--format",
                "json",
            )
        )
        services = config["services"]
        assert not services["backend"].get("ports")
        assert "mail.justice.bj=172.17.57.96" in services["backend"]["extra_hosts"]
        assert services["gateway"]["ports"][0]["target"] == 8080
        assert services["gateway"]["ports"][0]["published"] == "8080"
        assert services["gateway"]["ports"][0]["host_ip"] == "0.0.0.0"
        assert (
            services["gateway"]["networks"]["application"]["ipv4_address"]
            == "192.168.240.254"
        )
        assert all(
            "mjl-tls" not in v["target"] for v in services["gateway"].get("volumes", [])
        )
    finally:
        for name in (gateway, backend):
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
        subprocess.run(["docker", "network", "rm", network], capture_output=True)
