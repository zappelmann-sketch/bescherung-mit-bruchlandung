# -*- coding: utf-8 -*-
"""Browsertest der Geschichte in der Three.js-Vitrine (Edge headless über das DevTools-Protokoll).

Prüft die Geschichte in der Vitrine: Schlüsselbilder, Ehrenrunde, Flak-Treffer mit Übergang, Ausstieg per Esc.
Voraussetzungen: Microsoft Edge, Python-Paket websocket-client, lokaler Server (python -m http.server 8765 in docs/).
Aufruf:  python produktion/webtest_story.py <ausgabeordner> "http://127.0.0.1:8765/diorama.html?test"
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
print("Geschichte geladen:", ev("!!__dio.story"), "| Spuren:", ev("__dio.story.tr.length"), "| Rentiere:", ev("Object.keys(__dio.N).filter(n => /^Rentier_[0-9]+$/.test(n)).length"))


def cam(pos, tgt):
    ev(f"(() => {{ const d = __dio; d.camera.position.set({pos[0]}, {pos[2]}, {-pos[1]}); d.controls.target.set({tgt[0]}, {tgt[2]}, {-tgt[1]}); d.controls.update(); }})()")


# Schlüsselbilder der Geschichte, von vorn (Blender-Koordinaten für Kamera und Ziel)
for f in (200, 440, 480, 560, 610, 690, 860, 1010, 1150, 1290, 1345):
    cam((0, -46, 12), (0, 0, 7))
    ev(f"__dio.st.phase = 'story'; __dio.st.f = {f}; __dio.st.blend = null;")
    wait(0.5)
    shot(f"s{f:04d}.png")
# Nahaufnahmen
for name, f, pos, tgt in (("nah-kamin", 690, (5.5, -14, 4), (6.5, -4.5, 2.2)), ("nah-stube", 860, (5.5, -13, 3), (6.0, -4.5, 1.6)),
                          ("nah-dach", 1150, (10, -17, 9), (6, -4.5, 7)), ("nah-muffel", 1345, (-6, -14, 5), (-9.5, -8.3, 3.6)),
                          ("nah-treffer", 478, (-2, -16, 10), (-4, -1, 13)), ("nah-muffel-fell", 300, (-7.2, -12.2, 4.4), (-9.6, -8.4, 3.5)),
                          ("nah-bart", 860, (5.0, -7.2, 2.0), (5.3, -4.2, 1.5))):
    cam(pos, tgt)
    ev(f"__dio.st.phase = 'story'; __dio.st.f = {f}; __dio.st.blend = null;")
    wait(0.5)
    shot(f"{name}.png")
# Ehrenrunde: von oben prüfen, ob das Gespann vor der Kulisse bleibt
ev("__dio.controls.maxPolarAngle = Math.PI; __dio.controls.minAzimuthAngle = -Infinity; __dio.controls.maxAzimuthAngle = Infinity;")
ev("__dio.st.phase = 'story'; __dio.st.f = 1366;")
cam((0, -6.01, 62), (0, -6, 0))
for k in range(6):
    wait(2.4)
    shot(f"runde{k}.png")
    print("Runde", k, ev("__dio.st.phase + ' ' + __dio.st.f.toFixed(0) + ' ' + __dio.N['Gespann_Root'].position.toArray().map(v => v.toFixed(1))"))
# größter Abstand aller Gespannteile von der Kulissenmitte über eine ganze Schleife (Kulisse: Radius 21 um Blender (0,-6))
print("Größter Radius auf der Schleife:", ev("""(() => { const d = __dio, T = d.THREE; let mx = 0; const P = new T.Vector3(), Q = new T.Quaternion(), v = new T.Vector3();
  const L = d.story.loop; for (let i = 0; i < L.n; i++) { const a = i * 7; P.fromArray(L.data, a); Q.fromArray(L.data, a + 3);
    for (const y of [-1.6, 0, 4, 8.6]) for (const x of [-0.9, 0.9]) { v.set(x, 0.8, -y).applyQuaternion(Q).add(P); mx = Math.max(mx, Math.hypot(v.x, v.z - 6)); } } return mx.toFixed(2); })()"""))
# Flak-Modus: Treffer irgendwo auf der Runde, Übergang in die Absturzbahn
ev("document.getElementById('btn-flak').click()")
wait(6)
print("Modus:", ev("__dio.mode"), "| Phase:", ev("__dio.st.phase"), "| Team:", ev("__dio.team.state"))
shot("flak1.png")
print(ev("""(() => { const d = __dio; const p = new d.THREE.Vector3(); d.N['Gespann_Root'].getWorldPosition(p);
  const m = d.snowballMesh(); m.position.copy(p).add(new d.THREE.Vector3(0.5, 0, 0)); d.scene.add(m);
  d.balls.push({ mesh: m, vel: new d.THREE.Vector3(0, 0, 0), life: 2 }); return 'Ball gesetzt bei ' + p.toArray().map(v => v.toFixed(1)); })()"""))
wait(0.5)
print("Treffer:", ev("__dio.hits"), "| Phase:", ev("__dio.st.phase"), "| Bild:", ev("__dio.st.f.toFixed(0)"), "| Übergang läuft:", ev("!!__dio.st.blend"))
ev("""(() => { const d = __dio; const p = new d.THREE.Vector3(); d.N['Gespann_Root'].getWorldPosition(p);
  const c = new d.THREE.Vector3(); d.N['Flak_Wiege'].getWorldPosition(c); const v = p.sub(c);
  d.aim.yaw = Math.atan2(-v.x, -v.z); d.aim.pitch = Math.atan2(v.y, Math.hypot(v.x, v.z)); })()""")
wait(1.0)
shot("flak2-treffer.png")
wait(6)
print("6 s später: Bild", ev("__dio.st.f.toFixed(0)"), "| Übergang läuft:", ev("!!__dio.st.blend"), "| Gespann:", ev("__dio.N['Gespann_Root'].position.toArray().map(v => v.toFixed(1))"))
shot("flak3-dach.png")
# Ausstieg mit Esc (ohne Mausfang) und per Rechtsklick
key("Escape", "Escape", 27)
wait(0.5)
print("Modus nach Esc:", ev("__dio.mode"))
print("Hilfe sichtbar:", ev("getComputedStyle(document.getElementById('hilfe')).display"), "| Kapitel:", ev("document.getElementById('kapitel').textContent"))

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
