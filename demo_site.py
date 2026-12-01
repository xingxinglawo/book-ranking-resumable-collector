"""Serve synthetic book lists as ordinary HTML pages."""
from html import escape
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs,urlsplit

PAGES=json.loads(Path(__file__).with_name("样例数据.json").read_text(encoding="utf-8"))

class DemoPage(BaseHTTPRequestHandler):
    def do_GET(self):
        route=urlsplit(self.path)
        try:
            page=int(parse_qs(route.query).get("page",["1"])[0])
            if route.path!="/books" or not 1<=page<=len(PAGES):
                raise ValueError
        except ValueError:
            self.send_error(404)
            return
        if self.server.fail_once==page:
            self.server.fail_once=None
            self.send_error(503)
            return
        items="".join('<li data-id="'+escape(book["id"])+'">'+escape(book["name"])+"</li>"
                      for book in PAGES[page-1])
        next_link=f'<a rel="next" href="?page={page+1}">Next</a>' if page<len(PAGES) else ""
        doc=("<!doctype html><ul>"+items+"</ul>"+next_link).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",len(doc))
        self.end_headers()
        self.wfile.write(doc)

def server(port=18411,fail_once=None):
    http=ThreadingHTTPServer(("127.0.0.1",port),DemoPage)
    http.fail_once=fail_once
    return http

if __name__=="__main__":
    with server() as http:
        http.serve_forever()
