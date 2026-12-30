"""MEC Interact demo: this program stands in for the USB dongle.

Setup (once):  pip install pyautogui
Run:           python dongle_demo.py
"""
import json, secrets, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pyautogui

PORT = 8000
MAC = sys.platform == "darwin"

# The fixed command set, and the keys for each app. Anything else is ignored.
def keys(start, blank=("b",)):
    k = {"START": start, "NEXT": ("right",), "PREVIOUS": ("left",), "END": ("esc",)}
    if blank:
        k["BLANK"] = blank
    return k


APPS = {
    "PowerPoint": keys(("command", "shift", "enter") if MAC else ("f5",)),
    "Google Slides": keys(("command", "shift", "enter") if MAC else ("ctrl", "shift", "f5")),
    "PDF (Adobe Reader)": keys(("command", "l") if MAC else ("ctrl", "l"), blank=None),
}
if MAC:
    APPS["Keynote"] = keys(("command", "option", "p"))

lock = threading.Lock()
state = {"code": "", "token": None, "last": 0.0, "wrong": 0, "slide": 1}


def log(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def new_code():
    state.update(code=f"{secrets.randbelow(10000):04d}", token=None, wrong=0, slide=1)
    log(f"PAIRING CODE: {state['code']}")


PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MEC Interact demo</title>
<style>
 body{font-family:system-ui,sans-serif;margin:0;padding:20px;background:#14213d;color:#fff}
 input,select,button{font:inherit;font-size:1.2rem;padding:18px;border-radius:10px;border:0;width:100%;box-sizing:border-box;margin:6px 0}
 button{background:#e5e9f0;color:#14213d}
 #next{background:#fca311;padding:48px;font-size:1.8rem}
 #status{font-weight:600}
</style>
<p id="status">Not connected</p>
<div id="pair">
  <input id="code" inputmode="numeric" placeholder="Code shown on laptop">
  <button onclick="pair()">Connect</button>
</div>
<div id="remote" hidden>
  <label>Presenting with <select id="app">APP_OPTIONS</select></label>
  <p id="slide">Slide 1 (estimate)</p>
  <button id="next" onclick="send('NEXT')">Next</button>
  <button onclick="send('PREVIOUS')">Previous</button>
  <button onclick="send('START')">Start slideshow</button>
  <button onclick="send('BLANK')">Blank screen</button>
  <button onclick="send('END')">End slideshow</button>
  <button onclick="send('RESET_COUNT')">Reset slide count</button>
  <button onclick="send('OPEN_NOTEPAD')">Test a blocked command</button>
  <button onclick="send('DISCONNECT')">Disconnect</button>
</div>
<p id="msg"></p>
<script>
let token = null;
const $ = id => document.getElementById(id);
function show(on){
  $('pair').hidden = on; $('remote').hidden = !on;
  $('status').textContent = on ? 'Connected to laptop' : 'Not connected';
}
async function post(path, data){
  try{
    const r = await fetch(path,{method:'POST',body:JSON.stringify(data)});
    return await r.json();
  }catch(e){ return {error:'Cannot reach the laptop'}; }
}
async function pair(){
  const r = await post('/pair',{code:$('code').value.trim()});
  if(r.token){ token = r.token; show(true); }
  $('msg').textContent = r.error || '';
}
async function send(action){
  const r = await post('/command',{token,action,app:$('app').value});
  if(r.slide) $('slide').textContent = 'Slide ' + r.slide + ' (estimate)';
  $('msg').textContent = r.error || (action === 'RESET_COUNT' ? 'Count reset' : 'Key sent: ' + action);
  if(r.disconnected){ token = null; show(false); }
}
setInterval(async()=>{
  if(!token) return;
  const r = await post('/ping',{token});
  if(r.disconnected){ token = null; show(false); }
  else $('status').textContent = r.error || 'Connected to laptop';
},2000);
</script>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, kind="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        options = "".join(f"<option>{a}</option>" for a in APPS)
        self.reply(PAGE.replace("APP_OPTIONS", options), "text/html; charset=utf-8")

    def do_POST(self):
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, TypeError):
            return self.reply({"error": "Bad request"})

        with lock:
            if self.path == "/pair":
                if data.get("code") != state["code"]:
                    state["wrong"] += 1
                    log("Wrong pairing code")
                    if state["wrong"] >= 5:
                        new_code()
                    return self.reply({"error": "Wrong code"})
                state["token"] = secrets.token_hex(16)
                log("Phone connected")
                return self.reply({"token": state["token"]})

            if not state["token"] or data.get("token") != state["token"]:
                return self.reply({"error": "Disconnected", "disconnected": True})

            if self.path == "/ping":
                return self.reply({})

            action = str(data.get("action"))
            if action == "DISCONNECT":
                log("Phone disconnected")
                new_code()
                return self.reply({"disconnected": True})
            if action == "RESET_COUNT":
                state["slide"] = 1
                return self.reply({"slide": 1})
            app = str(data.get("app"))
            actions = APPS.get(app, {})
            if action not in actions:
                log(f"BLOCKED: {action[:30]}")
                return self.reply({"error": "Blocked: not an allowed command for this app"})
            if time.time() - state["last"] < 0.4:
                log(f"IGNORED (too fast): {action}")
                return self.reply({"error": "Too fast, ignored"})

            state["last"] = time.time()
            pyautogui.hotkey(*actions[action])
            if action == "START":
                state["slide"] = 1
            elif action == "NEXT":
                state["slide"] += 1
            elif action == "PREVIOUS":
                state["slide"] = max(1, state["slide"] - 1)
            log(f"KEY SENT: {action} ({app}), slide about {state['slide']}")
            return self.reply({"slide": state["slide"]})


def my_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "<your laptop IP address>"
    finally:
        s.close()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    log(f"On your phone, open  http://{my_ip()}:{PORT}")
    log("To stop everything (kill switch), press Ctrl+C here")
    new_code()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("Stopped")