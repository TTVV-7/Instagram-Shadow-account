import http.server,functools
class H(http.server.SimpleHTTPRequestHandler):
    def guess_type(self,p): return 'application/octet-stream' if p.endswith('.gz') else super().guess_type(p)
    def log_message(self,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',5201),functools.partial(H,directory='/home/user/build-pr/dist-drive')).serve_forever()
