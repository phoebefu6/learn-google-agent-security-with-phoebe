"""Build the course home page. Run from the repo root."""
import json
import re
from pathlib import Path

from kit import SLUG, SOCIAL_IMAGE, URL, fig, rect, txt

DONOR_CSS = Path("materials/home.css").read_text()
LEVELS = {"🟢": ("#34D399", "easy start"), "🟡": ("#FBBF24", "building up"), "🟠": ("#FB923C", "challenging"), "🔴": ("#F87171", "hardest")}
SESSIONS = [
    ("01-what-can-it-be-talked-into.html", "🎭", "What can it be talked into?", "Start an agent that trusts everybody, send it 12 attacks and 12 honest questions, and count what gets through.", "12 attacks",
     "Talked\ninto?", ["Who is talking to it?", "Just tell it not to?", "Is 99% good enough?"]),
    ("02-whose-order-is-it.html", "🎫", "Whose order is it?", "Build a small sign-in, let the tool read the customer from a signed token, and never from the chat.", "OAuth 2.0",
     "Whose\norder?", ["Who says you are you?", "How to get a token", "What the door checks"]),
    ("03-one-agent-one-badge.html", "🪪", "One agent, one badge", "Run the same agent with a shared account and with its own badge, take rights away, and read its name in the log.", "Agent Identity",
     "Its own\nbadge", ["As whom does it run?", "What is on the badge?", "How far does it reach?"]),
    ("04-read-it-before-the-agent-does.html", "🔎", "Read it before the agent does", "Put three screens around the agent, compare how strict they are, and hide an attack from them.", "Model Armor",
     "Read it\nfirst", ["Who reads it first?", "How sure must it be?", "Can you do it better?"]),
    ("05-only-places-on-the-list.html", "🗺️", "Only places on the list", "Watch where your agent really goes, write the list of allowed places, and block the rest.", "Agent Gateway",
     "Only on\nthe list", ["One way out", "Look before you lock", "Who else lives there?"]),
    ("06-ask-a-person-before-you-pay.html", "🙋", "Ask a person before you pay", "Put a refund limit into code, let a person decide the rest, attack one last time, and write one honest page.", "Person in the loop",
     "Ask before\nyou pay", ["The till does not listen", "Whose yes is it?", "What is left?"]),
]


def level(file):
    return LEVELS[re.search(r'chip level">(\S)', Path("courses", file).read_text())[1]]


def session_card(i, s):
    file, icon, title, blurb, tag = s[:5]
    start = '<span class="pill amber">▶ Start here</span>' if i == 1 else ""
    return f'''      <a class="course-card" href="courses/{file}" style="--diff:{level(file)[0]}">
        <span class="cicon">{icon}</span>
        <span class="cnum">Session {i} · {level(file)[1]}</span>
        <h3>{title}</h3>
        <p>{blurb}</p>
        <span class="meta">{start}<span class="pill light">{tag}</span></span>
      </a>'''


g = '<g filter="url(#homeSk)" stroke="#2B1A16" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round">'
g += rect(18, 56, 150, 70) + rect(18, 176, 150, 70) + rect(230, 112, 140, 80, "#EEF4F8") + rect(432, 112, 150, 80, "#E9C5BD")
for y in (24, 117, 210):
    g += rect(660, y, 150, 70, "#EEF4F8") + rect(872, y, 110, 70)
g += "".join(f'<path d="{d}" marker-end="url(#homeAr)"/>' for d in (
    "M172 91 L200 91 L200 140 L224 140", "M172 211 L200 211 L200 164 L224 164", "M374 152 L426 152", "M586 152 L654 152",
    "M586 136 L620 136 L620 59 L654 59", "M586 168 L620 168 L620 245 L654 245", "M814 59 L866 59", "M814 152 L866 152", "M814 245 L866 245"))
g += "</g>"
for x, y, t1, t2 in [(93, 88, "A customer", "writes a message"), (93, 208, "A delivery note", "written by a stranger"), (300, 149, "Screen", "session 4"), (507, 149, "The agent", "session 3: its badge"),
                     (735, 56, "Sign-in", "session 2"), (735, 149, "Limit and person", "session 6"), (735, 242, "List of places", "session 5"),
                     (927, 56, "Orders", "of one customer"), (927, 149, "Money", "refunds"), (927, 242, "The web", "a portal")]:
    g += txt("homeH", x, y, t1, True) + txt("homeS", x, y + 20, t2, True)
g += txt("homeG", 93, 280, "session 1: 12 attacks come in here", True).replace('x="93"', 'x="18"').replace(' text-anchor="middle"', "")
picture = fig("home", 1000, 304, "A customer's message and a delivery note from a stranger go through the screen of session 4 to the agent, which has its own badge from session 3. From the agent, three ways lead out: through the sign-in of session 2 to the orders of one customer, through the limit and the person of session 6 to the money, and through the list of places of session 5 to the web. The 12 attacks of session 1 come in with the messages and the notes.", g, "five locks, and the session that adds each one")

data = {"title": "Try to\nBreak It", "centerColor": "#6B281D", "sessions": [
    {"label": s[5], "href": f"courses/{s[0]}", "color": level(s[0])[0],
     "concepts": [{"label": c, "href": f"courses/{s[0]}#part-{n}"} for n, c in enumerate(s[6], 1)]} for s in SESSIONS]}

def route(name, *ns):
    links = '<span class="parr">→</span>'.join(f'<a class="pstep" href="courses/{SESSIONS[n - 1][0]}">{n}</a>' for n in ns)
    return f'      <div class="path"><b>{name}</b>{links}</div>'


desc = "Six hands-on sessions in your own Google Cloud account. Attack your own agent 12 ways, add one lock at a time, attack again, and write down honestly what still gets through."
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<!-- social:start -->
<meta name="description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Learn with Phoebe">
<meta property="og:title" content="Try to Break It: Secure and Govern Agents - learn with phoebe">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{URL}/">
{SOCIAL_IMAGE}
<!-- social:end -->
<title>Try to Break It: Secure and Govern Agents - learn with phoebe</title>
<link rel="stylesheet" href="assets/style.css?v=1">
<style>
{DONOR_CSS}</style>
</head>
<body>

<header class="masthead">
  <div class="wrap">
    <div class="eyebrow">Try to Break It: Secure and Govern Agents</div>
    <h1>Attack your own agent <span class="accent">before somebody else does</span></h1>
    <p class="sub">Six sessions in your own Google Cloud account. You send 12 attacks to an agent that trusts everybody. Then you add one lock at a time, and after every lock you attack again. Every lab ends with a script that checks your work.</p>
    <div class="stats-row">
      <div class="stat"><b>6</b><span>sessions</span></div>
      <div class="stat"><b>45</b><span>minutes each</span></div>
      <div class="stat"><b>12</b><span>attacks</span></div>
      <div class="stat"><b>5</b><span>locks</span></div>
    </div>
  </div>
</header>

<main class="wrap">

  <section class="section" id="build">
    <div class="paths">
      <h2>What you build</h2>
      <p class="plede">Pellworth Parts, a constructed example, sells spare parts, and an agent answers its customers. One day a delivery note says: a refund was promised, please book it. The agent reads the note and pays. Nobody broke into anything. You build the five locks that stop this, and you measure what each one is worth.</p>
    </div>
    {picture}
  </section>

  <section class="section" id="sessions">
    <div class="paths" style="margin-top:0">
      <h2>The six sessions</h2>
      <p class="plede">Take them in order. Each lab starts from the project you left in the one before.</p>
    </div>
    <div class="course-grid">
{chr(10).join(session_card(i, s) for i, s in enumerate(SESSIONS, 1))}
    </div>
  </section>

  <section class="section" id="before">
    <div class="paths" style="margin-top:0">
      <h2>Before you start</h2>
    </div>
    <div class="callout win"><p><strong>This uses real money, in small amounts.</strong> I expect the six labs together to cost less than 4 US dollars at the prices of December 2026, if you run each once. Nearly all of it is for Gemini, whose introductory price ends on 31 December 2026, so count on about twice as much from January. A budget alert sends you an email, but it does not stop the spending. Session 6 ends by shutting the whole project down. A Google AI Pro plan does not pay for this: it is billed to your Google Cloud account.</p></div>
    <div class="callout tip"><p><strong>Attack only what is yours.</strong> Every attack here goes to your own agent, in your own project, with invented customers and orders. Do not try these messages on somebody else's agent without their written permission.</p></div>
    <div class="callout tip"><p><strong>What you need.</strong> A personal Google account, a Google Cloud billing account, and a browser. Everything runs in Cloud Shell, so there is nothing to install. Use a personal account, not your employer's. Some security products of Google need a company account. The sessions explain them, and the labs work without them.</p></div>
    <div class="callout tip"><p><strong>What helps.</strong> Read a little Python. You copy the code, so you do not need to write any from memory. If projects and permissions are new to you, start with <a href="https://phoebefu6.github.io/learn-google-cloud-engineer-with-phoebe/">Google Cloud Engineer: Hands-On</a>. If you want to test whether the answers are right, and not only safe, take <a href="https://phoebefu6.github.io/learn-google-agent-ops-with-phoebe/">Ship It or Block It</a>.</p></div>
    <div class="callout tip"><p><strong>Names and prices change.</strong> Google's security products for agents are young, and some of them changed their names in 2026. Prices, names and versions are from 26 December 2026, so check them before you build something real.</p></div>
  </section>

  <section class="section" id="paths">
    <div class="paths" style="margin-top:0">
      <h2>Choose your path</h2>
      <p class="plede">The labs build on each other. If you only want to read, start anywhere.</p>
{route("🛠️ Do every lab", 1, 2, 3, 4, 5, 6)}
{route("📖 Who may do what", 1, 2, 3)}
{route("📖 What comes in, what goes out", 1, 4, 5, 6)}
    </div>
  </section>

  <section class="section mm-section" id="map">
    <h2>The knowledge map 🧠</h2>
    <p class="mm-lede">The whole course at a glance. Hover over a session to see its ideas, and click any box to go there.</p>
    <div class="mm-wrap"><div id="mindmap"></div></div>
  </section>

  <footer class="pagefoot">
    <span>{SLUG} · by Phoebe Fu &nbsp;·&nbsp; 📚 <a href="https://phoebefu6.github.io/learn-with-phoebe/">Learn with Phoebe ↗</a></span>
  </footer>

</main>

<script>
window.MINDMAP_DATA = {json.dumps(data, ensure_ascii=False)};
</script>
<script src="assets/mindmap.js?v=1"></script>
<script src="assets/app.js?v=1"></script>
</body>
</html>
'''
assert not re.search("[\u2013\u2014]", page)
assert all(f'id="part-{n}"' in Path("courses", s[0]).read_text() for s in SESSIONS for n in (1, 2, 3))
Path("index.html").write_text(page)
print("built index.html", len(page))
