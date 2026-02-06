# server.py
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import logging
from aStar import obtainAStarPath
from qLearning import obtainQLearningPath
from agente_reactivo import obtainReactivePath

class UnityHandler(BaseHTTPRequestHandler):
    def _set_headers(self, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(content_length)

        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            self._set_headers(400)
            self.wfile.write(json.dumps({"error": "Invalid JSON"}).encode("utf-8"))
            return

        response = {}
        print(f"Path: {self.path}")
        if self.path == "/aStar":
            response = obtainAStarPath(data)
        elif self.path == "/qLearn":
            response = obtainQLearningPath(data)
        elif self.path == "/reactive":
            response = obtainReactivePath(data)
        else:
            response = "Wrong path"

        # Se retorna al cliente
        self._set_headers(200)
        self.wfile.write(json.dumps(response).encode())
        print(f"Enviado a Unity el {self.path}")
        
def run(port):
    logging.basicConfig(level=logging.INFO)
    server_address = ("", port)
    httpd = HTTPServer(server_address, UnityHandler)
    logging.info(f"Unity server running on http://localhost:{port}")
    logging.info("POST /aStar     -> calculates aStar algorithm and returns json")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    httpd.server_close()
    logging.info("Server stopped.")


if __name__ == "__main__":
    run(8081)