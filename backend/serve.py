"""Shows the site at http://127.0.0.1:4321. Only this computer can open it.

python backend/serve.py
"""

import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar

from settings import SITE

PORT = 4321

# a page asks for about 25 small files at once, and the usual line of 5 can turn some away
ThreadingHTTPServer.request_queue_size = 64

# the same rules as the page's own, plus the ones a page can't set for itself
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; "
        "script-src 'self' https://unpkg.com/leaflet@1.9.4/dist/leaflet.js; "
        "style-src 'self' https://unpkg.com/leaflet@1.9.4/dist/leaflet.css; "
        "img-src 'self' data: https://images.start.gg https://tile.openstreetmap.org; "
        "connect-src 'self' https://static-cdn.jtvnw.net; font-src 'self'; "
        "frame-src https://clips.twitch.tv https://twitter.com https://platform.twitter.com https://www.youtube-nocookie.com; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    # OpenStreetMap turns away map tiles asked for without one
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Cache-Control": "no-cache",
}


class Handler(SimpleHTTPRequestHandler):
    # Windows can have .js down as plain text, and then the browser won't run it
    extensions_map: ClassVar = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def log_request(self, *args):
        pass  # a line for every file would bury the address and how to stop it. errors still show

    def end_headers(self):
        for name, value in HEADERS.items():
            self.send_header(name, value)
        super().end_headers()


def serve(port=PORT, open_page=False):
    """Shows the site until Ctrl+C. Port 0 is any free one."""
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=SITE))
    address = f"http://127.0.0.1:{server.server_port}"
    print(f"Open {address} (Ctrl+C here stops it)", flush=True)
    if open_page:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    serve()
