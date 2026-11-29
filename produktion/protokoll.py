# -*- coding: utf-8 -*-
"""Erzeugt docs/protokoll.html: das Gespräch mit Claude Code als lesbares Chat-Protokoll (KI-Nachweis).

Enthalten: Prompts des Users (direkt, als Nachtrag während der Arbeit, Antworten in Fragerunden) und die Textantworten
der KI. Nicht enthalten: Werkzeugaufrufe, Werkzeugausgaben, Denkschritte, Systemhinweise. Lokale Pfade werden gekürzt.
Aufruf: python produktion/protokoll.py
"""
import json, os, re, glob, html, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(os.path.expanduser("~"), ".claude", "projects", "e--Projekt-Ship-it-Adventure")

TAG_RE = re.compile(r"<(system-reminder|command-message|command-name|ide_selection|ide_opened_file)>.*?</\1>", re.S)
MAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PATH_RE = re.compile(r"C:[\\/]+Users[\\/]+(TFK-Killermatrix|TFK-KI~1)", re.I)


def clean(t):
    t = TAG_RE.sub("", t)
    m = re.search(r"<command-args>(.*?)</command-args>", t, re.S)
    if m:
        t = m.group(1)
    t = re.sub(r"</?command-args>", "", t)
    t = re.sub(r"\[Image: source: [^\]]*\]", "[Bild: Fahrplan des Contests]", t)
    t = PATH_RE.sub(r"C:\\Users\\…", t)
    t = re.sub(r"TFK-Killermatrix|TFK-KI~1", "…", t)
    t = MAIL_RE.sub("[E-Mail entfernt]", t)
    return t.strip()


eintraege = []
seen = set()
for path in sorted(glob.glob(os.path.join(PROJ, "*.jsonl"))):
    for line in open(path, encoding="utf-8"):
        try:
            o = json.loads(line)
        except Exception:
            continue
        typ = o.get("type")
        if typ == "queue-operation" and isinstance(o.get("content"), str):
            t = clean(o["content"])
            if t and not t.startswith("<task-notification>") and ("q", t) not in seen:
                seen.add(("q", t))
                eintraege.append(dict(rolle="user", text=t, art="Nachtrag während der Arbeit"))
            continue
        m = o.get("message")
        if not isinstance(m, dict):
            continue
        c = m.get("content")
        # Sitzungszusammenfassungen nach einer Kontext-Verdichtung sind kein Prompt des Users
        if typ == "user" and not (o.get("isMeta") or o.get("isSidechain") or o.get("isCompactSummary")
                                  or o.get("isVisibleInTranscriptOnly")):
            blocks = [{"type": "text", "text": c}] if isinstance(c, str) else (c or [])
            for b in blocks:
                if b.get("type") == "text":
                    t = clean(b.get("text", ""))
                    if t and not t.startswith(("Tool loaded", "[Request interrupted", "<task-notification>")) and ("u", t) not in seen:
                        seen.add(("u", t))
                        eintraege.append(dict(rolle="user", text=t, art="Prompt"))
                elif b.get("type") == "tool_result":
                    inhalt = b.get("content")
                    txt = inhalt if isinstance(inhalt, str) else " ".join(x.get("text", "") for x in (inhalt or []) if isinstance(x, dict))
                    if "Your questions have been answered" in txt or "questions have been answered" in txt:
                        antworten = re.findall(r'"([^"]+)"="([^"]+)"', txt)
                        t = "\n".join(f"- **{q}**  \n  → {a}" for q, a in antworten) or clean(txt)
                        if ("a", t) not in seen:
                            seen.add(("a", t))
                            eintraege.append(dict(rolle="user", text=t, art="Antworten in der Fragerunde"))
        elif typ == "assistant" and not o.get("isSidechain"):
            for b in c or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    t = clean(b.get("text", ""))
                    key = ("k", m.get("id"), t)
                    if t and key not in seen:
                        seen.add(key)
                        eintraege.append(dict(rolle="ki", text=t, art="Claude Code"))

stand = datetime.datetime.now().strftime("%d.%m.%Y, %H:%M")
daten = json.dumps(eintraege, ensure_ascii=False).replace("</", "<\\/")
seite = f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chat-Protokoll · Bescherung mit Bruchlandung</title>
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🎄</text></svg>">
  <meta name="description" content="KI-Nachweis: das komplette Gespräch mit Claude Code, das zum Diorama geführt hat.">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="css/stil.css">
  <style>
    .chat {{ display: flex; flex-direction: column; gap: 14px; padding: 32px 0 80px; }}
    .msg {{ max-width: 860px; border-radius: 16px; padding: 14px 18px; border: 1px solid var(--linie); overflow-wrap: anywhere; }}
    .msg.user {{ align-self: flex-end; background: #1b2747; border-color: #2f4170; }}
    .msg.ki {{ align-self: flex-start; background: var(--flaeche); }}
    .msg .wer {{ font: 600 0.74rem/1 "Inter", sans-serif; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 8px; color: var(--messing); }}
    .msg.user .wer {{ color: var(--polar); }}
    .msg p {{ margin: 0.5em 0; }} .msg table {{ font-size: 0.88rem; }} .msg pre {{ white-space: pre-wrap; background: #0e1528; padding: 10px; border-radius: 8px; }}
    .msg ul, .msg ol {{ padding-left: 1.3em; }}
  </style>
</head>
<body>
  <header class="wrap" style="padding-top:48px">
    <div class="kicker">KI-Nachweis</div>
    <h1 style="font-size:clamp(2rem,5vw,3.2rem);margin:0 0 10px">Chat-Protokoll</h1>
    <p>Das Gespräch mit <strong>Claude Code</strong> (Claude Opus 5.5) in VS Code, aus dem das Diorama entstanden ist. Die Prompts wurden per Spracheingabe diktiert. Gezeigt werden alle Prompts und Textantworten, Werkzeugaufrufe und deren Ausgaben sind ausgeblendet. Stand: {stand}.</p>
    <p><a href="index.html">← zur Projektseite</a></p>
  </header>
  <main class="wrap"><div class="chat" id="chat"></div></main>
  <script src="https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/dompurify@3.1.6/dist/purify.min.js"></script>
  <script>
    const EINTRAEGE = {daten};
    const box = document.getElementById('chat');
    for (const e of EINTRAEGE) {{
      const d = document.createElement('div');
      d.className = 'msg ' + e.rolle;
      const wer = e.rolle === 'user' ? (e.art === 'Prompt' ? 'User · Prompt' : 'User · ' + e.art) : 'Claude Code';
      d.innerHTML = '<div class="wer">' + wer + '</div>' + DOMPurify.sanitize(marked.parse(e.text));
      box.appendChild(d);
    }}
  </script>
</body>
</html>
"""
with open(os.path.join(ROOT, "docs", "protokoll.html"), "w", encoding="utf-8") as fh:
    fh.write(seite)
print("Protokoll:", len(eintraege), "Einträge,", sum(1 for e in eintraege if e["rolle"] == "user"), "vom User")
