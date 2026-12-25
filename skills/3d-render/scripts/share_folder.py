#!/usr/bin/env python3
"""Share one folder with a connected computer over the tailnet, both ways.

    python3 share_folder.py <folder> [minutes]

Prints the folder's address. On the computer:
    curl -fO  <address>/clip.mp4             fetch a file
    curl -fT final.mp4 <address>/final.mp4   send a file back
"""
import http.server
import os
import secrets
import shutil
import socket
import sys
import threading
import urllib.parse

folder = os.path.realpath(sys.argv[1])
minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 60
key = secrets.token_urlsafe(24)


def tailnet_ip():
    # The source address the system would use to reach Tailscale; nothing is sent.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("100.100.100.100", 9))
        return probe.getsockname()[0]


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def target(self):
        parts = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path).split("/", 2)
        if len(parts) == 3 and parts[1] == key and parts[2]:
            path = os.path.realpath(os.path.join(folder, parts[2]))
            if path.startswith(folder + os.sep):
                return path
        return None

    def reply(self, status, length=0):
        self.send_response(status)
        self.send_header("Content-Length", str(length))
        self.end_headers()

    def do_GET(self):
        path = self.target()
        if not path or not os.path.isfile(path):
            return self.reply(404)
        self.reply(200, os.path.getsize(path))
        with open(path, "rb") as source:
            shutil.copyfileobj(source, self.wfile)

    def do_PUT(self):
        path = self.target()
        length = self.headers.get("Content-Length")
        if not path or length is None:
            self.close_connection = True
            return self.reply(404 if not path else 411)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        left = int(length)
        with open(path + ".part", "wb") as out:
            while left:
                block = self.rfile.read(min(left, 1 << 20))
                if not block:
                    break
                out.write(block)
                left -= len(block)
        if left:
            return
        os.replace(path + ".part", path)
        self.reply(201)
        print("received", os.path.relpath(path, folder), length, "bytes", flush=True)

    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer((tailnet_ip(), 0), Handler)
threading.Timer(minutes * 60, server.shutdown).start()
print(f"http://{server.server_address[0]}:{server.server_address[1]}/{key}", flush=True)
server.serve_forever()
os._exit(0)
