# -*- coding: utf-8 -*-
"""Automatischer Browsertest der Three.js-Version (Edge headless über das DevTools-Protokoll).

Prüft: Laden, Flak-Modus, Feuerknopf, Leertaste, Konami-Code, Treffer mit Absturz, Mond-Easter-Egg.
Voraussetzungen: Microsoft Edge, Python-Paket websocket-client, lokaler Server (python -m http.server 8765 in docs/).
Aufruf:  python produktion/webtest.py <ausgabeordner> "http://127.0.0.1:8765/diorama.html?test"
Der Parameter ?test schaltet in docs/js/diorama.js den Test-Zugang window.__dio frei.
"""
import json, time, base64, subprocess, sys, urllib.request, os
import websocket
SP = sys.argv[1]
URL = sys.argv[2]
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
proc = subprocess.Popen([edge, "--headless=new", "--remote-debugging-port=9334", f"--user-data-dir={SP}\\edge-cdp2",
                         "--window-size=1600,900", "--autoplay-policy=no-user-gesture-required", "about:blank"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(50):
    try:
        tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9334/json"))
        page = next(t for t in tabs if t["type"] == "page")
        break
    except Exception:
        time.sleep(0.3)
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=120)
mid = [0]
logs = []


def send(method, params=None):
    mid[0] += 1
    ws.send(json.dumps({"id": mid[0], "method": method, "params": params or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("method") in ("Runtime.consoleAPICalled", "Runtime.exceptionThrown", "Log.entryAdded"):
            logs.append(msg)
        if msg.get("id") == mid[0]:
            return msg.get("result", {})


def wait(sec):
    end = time.time() + sec
    while time.time() < end:
        send("Runtime.evaluate", {"expression": "1"})
        time.sleep(0.25)


def shot(name):
    r = send("Page.captureScreenshot", {"format": "png"})
    open(os.path.join(SP, name), "wb").write(base64.b64decode(r["data"]))


def ev(expr):
    r = send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
    if "exceptionDetails" in r:
        return "EXC: " + json.dumps(r["exceptionDetails"])[:300]
    return r.get("result", {}).get("value")


def key(k, code, vk):
    for t in ("keyDown", "keyUp"):
        send("Input.dispatchKeyEvent", {"type": t, "key": k, "code": code, "windowsVirtualKeyCode": vk})


send("Runtime.enable"); send("Log.enable"); send("Page.enable")
send("Emulation.setDeviceMetricsOverride", {"width": 1600, "height": 900, "deviceScaleFactor": 1, "mobile": False})
send("Page.navigate", {"url": URL})
for i in range(90):
    wait(1)
    if ev("!!window.__dio && !document.getElementById('laden')") is True:
        break
print("geladen nach", i + 1, "s; Ladeschirm weg:", ev("!document.getElementById('laden')"))
wait(2)
shot("w1-vitrine.png")

ev("document.getElementById('btn-flak').click()")
wait(2)
print("Modus:", ev("__dio.mode"))
# 1) Feuerknopf
ev("document.getElementById('btn-feuer').click()")
wait(0.25)
print("Bälle nach Feuerknopf:", ev("__dio.balls.length"))
shot("w2-schuss.png")
# 2) Leertaste als echtes Tastenereignis
key(" ", "Space", 32)
wait(0.2)
print("Bälle nach Leertaste:", ev("__dio.balls.length"), "| Schüsse-HUD:", ev("document.body.innerText.match(/Schüsse[^\\n]*/)?.[0] || ''"))
# 3) Konami-Code als echte Tastenereignisse
for k, code, vk in [("ArrowUp", "ArrowUp", 38)] * 2 + [("ArrowDown", "ArrowDown", 40)] * 2 + \
        [("ArrowLeft", "ArrowLeft", 37), ("ArrowRight", "ArrowRight", 39)] * 2 + [("b", "KeyB", 66), ("a", "KeyA", 65)]:
    key(k, code, vk)
print("Geschenke-Modus:", ev("__dio.giftMode"))
ev("document.getElementById('btn-feuer').click()")
wait(0.35)
shot("w3-geschenk.png")
# 4) Treffer: Ball direkt neben das Gespann setzen, Kollision läuft über updateBalls
wait(4)
print("Teamstatus vor Treffer:", ev("__dio.team.state"))
print(ev("""(() => { const d = __dio; const p = new d.THREE.Vector3(); d.N['Gespann_Root'].getWorldPosition(p);
  const m = d.snowballMesh(); m.position.copy(p).add(new d.THREE.Vector3(0.5, 0, 0)); d.scene.add(m);
  d.balls.push({ mesh: m, vel: new d.THREE.Vector3(0, 0, 0), life: 2 }); return 'Ball gesetzt bei ' + p.toArray().map(v => v.toFixed(1)); })()"""))
wait(0.4)
print("Treffer:", ev("__dio.hits"), "| Teamstatus:", ev("__dio.team.state"))
# Kamera aufs Gespann richten, damit der Absturz im Bild ist
ev("""(() => { const d = __dio; const p = new d.THREE.Vector3(); d.N['Gespann_Root'].getWorldPosition(p);
  const c = new d.THREE.Vector3(); d.N['Flak_Wiege'].getWorldPosition(c); const v = p.sub(c);
  d.aim.yaw = Math.atan2(-v.x, -v.z); d.aim.pitch = Math.atan2(v.y, Math.hypot(v.x, v.z)); })()""")
wait(0.6)
shot("w4-treffer.png")
wait(4)
print("Teamstatus 5 s nach Treffer:", ev("__dio.team.state"))
shot("w5-dach.png")
# 5) Mond-Easter-Egg
print(ev("""(() => { const d = __dio; const p = new d.THREE.Vector3(); d.N['Mond'].getWorldPosition(p);
  const m = d.snowballMesh(); m.position.copy(p); d.scene.add(m); d.balls.push({ mesh: m, vel: new d.THREE.Vector3(), life: 2 });
  const c = new d.THREE.Vector3(); d.N['Flak_Wiege'].getWorldPosition(c); const v = p.clone().sub(c);
  d.aim.yaw = Math.atan2(-v.x, -v.z); d.aim.pitch = Math.atan2(v.y, Math.hypot(v.x, v.z)); return 'Mond bei ' + p.toArray().map(v => v.toFixed(1)); })()"""))
wait(1.0)
print("Vollmond-Anteil:", ev("__dio.moonFull"))
shot("w6-vollmond.png")
wait(5)
print("Vollmond-Anteil 5 s später:", ev("__dio.moonFull"))

for m in logs:
    p = m.get("params", {})
    if m["method"] == "Runtime.exceptionThrown":
        print("EXCEPTION:", json.dumps(p.get("exceptionDetails", {}))[:400])
    elif m["method"] == "Runtime.consoleAPICalled" and p.get("type") in ("error", "warning"):
        print("CONSOLE", p.get("type"), str([a.get("value") or a.get("description") for a in p.get("args", [])])[:300])
    elif m["method"] == "Log.entryAdded" and p.get("entry", {}).get("level") in ("error",):
        print("LOG:", p["entry"].get("text", "")[:300], p["entry"].get("url", ""))
ws.close()
# Den ganzen Prozessbaum beenden: terminate() allein lässt die Kindprozesse von Edge weiterlaufen (samt Ton der Seite)
subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# Sicherheitsnetz: alles beenden, was noch mit dem Testprofil läuft (taskkill erwischt nicht immer jeden Kindprozess)
subprocess.run(["powershell", "-NoProfile", "-Command",
                "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -match 'edge-cdp2' } | "
                "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
