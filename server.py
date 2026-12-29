# Render runner: chhota web server + scheduler. Logic bot.enc mein (BOT_KEY se khulta hai).
import os, time, threading, subprocess, http.server
from datetime import datetime, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30))
state = {"run_day": None, "fii_day": None, "proc": None, "last": "start"}

def decrypt():
    subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-in", "bot.enc", "-out", "bot.py",
                    "-pass", "env:BOT_KEY"], check=True)

def launch(stop_at):
    env = dict(os.environ, STOP_AT=stop_at)
    return subprocess.Popen(["python", "-u", "bot.py"], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def loop():
    while True:
        try:
            n = datetime.now(IST); d = n.strftime("%Y-%m-%d"); hm = n.strftime("%H:%M")
            p = state["proc"]
            running = p is not None and p.poll() is None
            if n.weekday() < 5 and "09:10" <= hm < "15:30" and not running and state["run_day"] != d:
                state["proc"] = launch("15:30"); state["run_day"] = d; state["last"] = f"bot {d} {hm}"
            if n.weekday() < 5 and "20:00" <= hm < "20:30" and state["fii_day"] != d:
                launch("FII"); state["fii_day"] = d; state["last"] = f"fii {d} {hm}"
        except Exception as e:
            state["last"] = f"err {e}"[:200]
        time.sleep(30)

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = state["proc"]; r = "running" if p is not None and p.poll() is None else "idle"
        b = f"ok {datetime.now(IST):%d-%m %H:%M} {r} {state['last']}".encode()
        self.send_response(200); self.send_header("Content-Type", "text/plain"); self.end_headers(); self.wfile.write(b)
    do_HEAD = do_GET
    def log_message(self, *a): pass

if __name__ == "__main__":
    decrypt()
    threading.Thread(target=loop, daemon=True).start()
    http.server.ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), H).serve_forever()
