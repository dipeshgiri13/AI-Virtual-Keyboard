import functools
import http.server
import os
import socketserver
import threading
import webbrowser

PORT = 8080
WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
URL = f"http://localhost:{PORT}"


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def main():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=WEB_DIR)
    with ReusableTCPServer(("127.0.0.1", PORT), handler) as httpd:
        print(f"\nAI Virtual Keyboard Web App is running at:\n  {URL}\n")
        print("Press Ctrl+C to stop the server.\n", flush=True)
        threading.Timer(0.6, lambda: webbrowser.open(URL)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()
