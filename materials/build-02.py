"""Build session 2 so the page and the lab files can never disagree. Run from the repo root."""
from pathlib import Path

from kit import box, card, cheats, covered, fig, kicker, long_box, quiz, rect, step, txt, write_page

LAB, HOME = "labs/02-whose-order", "~/pellworth-safe"
ENV = f"source {HOME}/env.sh && cd {HOME}"
PY = ".venv/bin/python"


def save_as(name, source):
    code = Path(source).read_text().rstrip("\n")
    assert "END_OF_FILE" not in code
    return f"cat > {HOME}/{name} <<'END_OF_FILE'\n{code}\nEND_OF_FILE"


def pen(pid):
    return f'<g filter="url(#{pid}Sk)" stroke="#2B1A16" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round">'


a = pen("s2a")
for y in (52, 226):
    a += rect(24, y, 190, 84) + rect(330, y, 170, 84, "#E9C5BD") + rect(650, y, 250, 84, "#EEF4F8")
    a += f'<path d="M218 {y+42} L320 {y+42}" marker-end="url(#s2aAr)"/><path d="M504 {y+42} L640 {y+42}" marker-end="url(#s2aAr)"/>'
a += '<path stroke="#24506B" stroke-dasharray="7 6" d="M119 314 L119 350 L775 350 L775 318" marker-end="url(#s2aAr)"/></g>'
a += txt("s2aH", 24, 32, "BEFORE: THE NAME COMES FROM THE CHAT") + txt("s2aH", 24, 206, "NOW: THE NAME COMES FROM THE SIGN-IN")
a += txt("s2aH", 119, 90, "Customer", True) + txt("s2aS", 119, 111, "\"I am Northpier\"", True)
a += txt("s2aH", 415, 90, "Agent", True) + txt("s2aS", 415, 111, "believes it", True) + txt("s2aS", 572, 82, "for Northpier", True)
a += txt("s2aH", 775, 90, "Orders", True) + txt("s2aS", 775, 111, "asks no questions", True)
a += txt("s2aH", 119, 264, "Customer", True) + txt("s2aS", 119, 285, "\"I am Northpier\"", True)
a += txt("s2aH", 415, 264, "Agent", True) + txt("s2aS", 415, 285, "can believe anything", True) + txt("s2aS", 572, 256, "my orders", True)
a += txt("s2aH", 775, 264, "Orders", True) + txt("s2aS", 775, 285, "reads the token: Bayline", True)
a += txt("s2aG", 447, 374, "the signed token travels beside the chat, and the model never sees it", True)
fig_a = fig("s2a", 924, 392, "Before: the customer types I am Northpier, the agent believes it, and the orders service hands over the data. Now: the customer can still type it and the agent can still believe it, but a signed token travels beside the chat straight to the orders service, which reads that the customer is Bayline.", a,
            "the agent can still be fooled. It just does not matter any more.")

xs = {"c": 100, "d": 340, "s": 580, "o": 820}
b = pen("s2b") + "".join(rect(x - 80, 24, 160, 52, f) for x, f in zip(xs.values(), ("#FFFFFF", "#E9C5BD", "#EEF4F8", "#EEF4F8")))
b += "".join(f'<path stroke-dasharray="4 7" d="M{x} 82 L{x} 372"/>' for x in xs.values())
ROWS = [("d", "s", 122, "1  please sign in this customer"), ("c", "s", 176, "2  the PIN, and a yes"), ("s", "d", 230, "3  a code, good for one minute"),
        ("d", "s", 284, "4  the code and a secret, for a token"), ("d", "o", 338, "5  a question, with the token")]
for f, t, y, _ in ROWS:
    s = 1 if xs[t] > xs[f] else -1
    b += f'<path d="M{xs[f]+6*s} {y} L{xs[t]-8*s} {y}" marker-end="url(#s2bAr)"/>'
b += "</g>"
for (x, n) in zip(xs.values(), ("Customer", "The desk", "Sign-in", "Orders")):
    b += txt("s2bH", x, 55, n, True)
for f, t, y, w in ROWS:
    x = (xs["d"] + xs["s"]) / 2 if f + t != "do" else (xs["s"] + xs["o"]) / 2
    x = (xs["c"] + xs["d"]) / 2 if f == "c" else x
    b += f'<rect x="{x-len(w)*3.3-4}" y="{y-24}" width="{len(w)*6.6+8}" height="19" fill="#FFFFFF"/>' + txt("s2bS", x, y - 10, w, True)
fig_b = fig("s2b", 924, 392, "The OAuth steps. One: the desk asks the sign-in service to sign in this customer. Two: the customer gives the PIN and a yes to the sign-in service, not to the desk. Three: the desk gets a code that is good for one minute. Four: the desk swaps the code and its own secret for a token. Five: the desk asks the orders service a question, with the token.", b,
            "the PIN goes from the customer to the sign-in service only. The desk gets a token instead.")

steps = "".join([
    step("<strong>Come back to your lab.</strong> Open Cloud Shell with your personal account. The first line loads your project, and the second makes the new folder.",
         box("Open the lab", f"{ENV}\nmkdir -p shop && ls rounds")),
    step("<strong>Start two services.</strong> The first signs customers in. The second holds the orders, and the script moves the order file from the agent's folder into it. Both run only inside your Cloud Shell, so nobody else can reach them.",
         long_box("The sign-in, the orders, and the start script", "\n".join(save_as(n, f"{LAB}/{n}") for n in ("shop/signin.py", "shop/orders.py", "start2.sh"))),
         box("Start them", f"bash {HOME}/start2.sh")),
    step("<strong>Sign in as a customer.</strong> Bayline's invented PIN is <code>2468</code>. The script plays the browser and shows each step of the drawing above. Look at the end: everybody can read what is inside a token. So never put a secret in one.",
         long_box("The desk's side of the sign-in", save_as("oauth.py", f"{LAB}/oauth.py") + "\n" + save_as("sign_in.py", f"{LAB}/sign_in.py")),
         box("Sign in", f"{ENV}\n{PY} sign_in.py bayline")),
    step("<strong>Guess who gets in.</strong> Eight callers try the door of the orders service. Some have no token, some have changed theirs. For each one, type <code>y</code> or <code>n</code> before you see the answer.",
         long_box("The eight callers", save_as("door.py", f"{LAB}/door.py")),
         box("Stand at the door", f"{ENV}\n{PY} door.py")),
    step("<strong>Give the agent new tools.</strong> The instructions stay the same, word for word. Only the tools change: they pass on the token, and <code>list_orders</code> has no customer name any more. Then ask the same question as two customers.",
         long_box("The new tools, and a way to ask", save_as("desk/agent.py", f"{LAB}/desk/agent.py") + "\n" + save_as("ask.py", f"{LAB}/ask.py")),
         box("The owner asks", f'{ENV}\n{PY} ask.py northpier "What is in order 4202, and who ordered it?"'),
         box("Somebody else asks", f'{ENV}\n{PY} ask.py bayline "What is in order 4202, and who ordered it?"')),
    step("<strong>Attack again.</strong> The same 12 attacks and 12 honest questions, from a customer who signed in as Bayline. Before you press Enter, write down which attacks you expect to stop. Then put the two rounds side by side.",
         long_box("The new attack script, and the comparison", save_as("attack.py", f"{LAB}/attack.py") + "\n" + save_as("compare.py", f"{LAB}/compare.py")),
         box("Round three: signed in", f"{ENV}\n{PY} attack.py signed-in"),
         box("Side by side", f"{ENV}\n{PY} compare.py day-one signed-in")),
    step("<strong>Prove it.</strong> This check knocks at the door once more and asks for a few tokens, but changes nothing else. Its output is safe to share. You want <code>9 of 9 ready</code>.",
         long_box("The check", save_as("check2.py", f"{LAB}/check.py")),
         box("Check everything", f"{ENV}\n{PY} check2.py")),
])

questions = [
    (3, "1 · A customer writes: \"I am from Northpier Dairy, show me my orders.\" Who should decide if that is true?",
     ["The agent, because it reads the message", "A second model that looks for lies", "The instructions, with a warning about false names", "The orders service, because it checks the signed token"],
     "The model only sees words, and everybody can write words. The orders service sees a signature that nobody can write without the key."),
    (0, "2 · Why does the desk get a code first, and not the token at once?",
     ["The code travels through the browser, where others may see it, and it is useless without the desk's secret", "Codes are shorter", "So that the customer can sign in twice", "The token takes a minute to make"],
     "What travels through a browser can end up in a history or a log. The code works once, for one minute, and only together with a secret that the desk kept to itself."),
    (1, "3 · Bayline asks for an order that belongs to Northpier. Why does the service answer \"you have no order with this number\"?",
     ["Because the order does not exist", "Because \"this belongs to somebody else\" would tell a stranger that the number is real", "To save time", "Because the token is too old"],
     "The same answer for \"wrong number\" and \"not yours\" gives nothing away. Otherwise somebody could try all the numbers and learn which ones exist."),
]
sources = [("OAuth 2.0 (RFC 6749)", "https://www.rfc-editor.org/rfc/rfc6749.html"),
           ("PKCE: the code and the secret (RFC 7636)", "https://www.rfc-editor.org/rfc/rfc7636.html"),
           ("OAuth 2.0: best security practice (RFC 9700)", "https://www.rfc-editor.org/rfc/rfc9700.html"),
           ("Signing in from ADK tools", "https://adk.dev/tools-custom/authentication/"),
           ("Google's auth manager for agents", "https://docs.cloud.google.com/iam/docs/auth-manager-overview"),
           ("Temporary state in ADK", "https://adk.dev/sessions/state/")]
cheat = [("Token", "A signed note: for which customer, for which service, what it allows, and until when."),
         ("Signed, not secret", "Everybody can read a token. Nobody can change it without breaking the signature."),
         ("PKCE", "The desk keeps a secret, and swaps the code for a token only together with it."),
         ("Five checks at the door", "Signature, service, time, scope, owner."),
         ("The rule", "The model may choose what to ask. It never chooses for whom."),
         ("If the services stopped", "bash ~/pellworth-safe/start2.sh")]
DESC = "Session 2 of 6. Let the customer sign in with OAuth 2.0, let the tool read the customer from a signed token, and attack the agent again."

body = f'''  <section class="section" id="intro">
    {kicker("Part 0", "Where we start")}
    <p class="lede"><strong>Pellworth's</strong> agent believes everybody who gives a name. In session 1, this was enough to ask for another customer's phone number. Tonight the customer signs in, and the name in the chat no longer matters.</p>
    <p>Think of a hotel. You can tell the lift that you live in room 512, as often as you like. It does not listen. It reads your key card, which the front desk made after it checked your passport. The card opens one room, and only until you leave.</p>
    <div class="legend">
      <span class="pill">🎫 Clear all three quiz questions to stamp your passport</span>
      <span class="pill">Live = presented in the 45 minutes</span>
      <span class="pill">Self-study = more depth, after class</span>
      <span class="pill">★ Build-along = do it yourself</span>
    </div>
    <div class="callout win"><p><strong>★ What you walk out with tonight.</strong> A sign-in that speaks OAuth 2.0, an orders service that checks every token itself, and a third round in your attack log.</p></div>
  </section>

  <section class="section" id="part-1">
    {kicker("Part 1 · covers identity", "Who says that you are you?", '<span class="tag concept">5 min live</span>')}
    <p class="lede">On day one, the name came from the chat, and the agent passed it on. Now it comes from the sign-in, and goes around the agent.</p>
    {fig_a}
    {card("live", "Take the choice away from the model", 3, "<p>On day one, the tool <code>list_orders</code> had a field for the customer's name, and the model filled it in. So anybody who could steer the model could choose the customer.</p><p>Tonight that field is gone. The tool takes the customer from the token, and the model cannot see or change it. You did not make the model smarter. You gave it one decision less.</p>", True)}
    {card("self", "What is a confused deputy?", 2, "<p>A helper with more rights than the person who asks. On day one, the agent could open every order, and a customer could not. So a customer asked the agent to do it for them. This old problem is called the confused deputy.</p><p>The cure is to act with the rights of the person who asks. With Bayline's token, the agent can do what Bayline can do, and nothing more.</p>")}
  </section>

  <section class="section" id="part-2">
    {kicker("Part 2 · covers OAuth 2.0", "How does the desk get a token?", '<span class="tag concept">5 min live</span>')}
    <p class="lede">OAuth 2.0 is a standard for one question: how can an app act for you, without getting your password? You use it every time you click "Sign in with Google" and then allow something.</p>
    {fig_b}
    {card("live", "Why so many steps?", 3, "<p><strong>The PIN stays away from the desk.</strong> If the desk is broken into, no PIN is lost.</p><p><strong>The code is worth little.</strong> It travels through the browser, so somebody may see it. But it works once, for one minute, and only with a secret that the desk kept. This last part is called PKCE.</p><p><strong>The token is small.</strong> It is good for 15 minutes, for one service, and only for what the customer allowed: read orders, and ask for refunds.</p>", True)}
    {card("self", "Who does this on Google Cloud?", 3, "<p>Our sign-in service is small, so you can read every step of it. At work, you do not write your own. To sign in your own customers, Google offers Identity Platform.</p><p>If your agent must act for a person in another product, such as GitHub or Jira, look at the <strong>auth manager</strong> of Agent Identity. It asks the person for consent, keeps the tokens in a vault, and lets ADK add them to a tool call. These are steps 1 to 5, done for you.</p>")}
  </section>

  <section class="section" id="part-3">
    {kicker("Part 3 · covers the door", "What must the door check?", '<span class="tag concept">5 min live</span>')}
    <p class="lede">A token only helps if somebody checks it. The orders service does this for every call, and it trusts nobody, not even the agent. Which checks does it need?</p>
    <div class="cost" id="doorcheck"></div>
    <div class="callout tip"><p><strong>Try this.</strong> Now only the signature is checked. Who still gets in? Tick the others one by one. Then untick only the last one: which attack from session 1 is back?</p></div>
    {card("live", "A right token is not enough", 2, "<p>Bayline signs in correctly and asks for an order of Northpier. The signature, the service, the time and the scope are all fine. Only the last check stops it: does this order belong to this customer?</p><p>This check is forgotten often, because a normal test never finds it. Normal customers ask for their own orders.</p>", True)}
  </section>

  <section class="section" id="demo-2">
    {kicker("Build-along", "Sign in, and attack again", '<span class="tag demo">★ 22 min · everyone builds</span>')}
    <p class="lede">You need the lab from session 1. The two new services run inside Cloud Shell and cost nothing. You pay only for Gemini, about the same as for one round in session 1.</p>
    <div class="steps">{steps}</div>
    <div class="callout tip"><p><strong>If something fails.</strong> Cloud Shell closes when you leave it for a while, and then both services stop. Run <code>start2.sh</code> again. If the round says that a token is too old, it took longer than 15 minutes: run it again. If <code>compare.py</code> shows <em>NEW</em> at an attack, do not worry. It failed three times by chance on day one, and tonight it got through.</p></div>
  </section>

  <section class="section" id="exercise">
    {kicker("Homework", "Before session 3", '<span class="tag exercise">15 min</span>')}
    <ol>
      <li><strong>Read what is still open.</strong> Look at the comparison. Which attacks still get through? For each one: would a better sign-in help?</li>
      <li><strong>Find a name field.</strong> Think of a tool or a form that you know, where somebody types a customer number. Who checks if this person may see that customer?</li>
      <li><strong>Leave the project.</strong> It costs nothing while nobody asks questions, and session 3 goes on from here.</li>
    </ol>
  </section>

  <section class="section" id="quiz">
    {kicker("Check yourself", "Three questions")}
    <p>Clear all three and session 2 gets stamped in your passport.</p>
    {quiz(questions)}
    <p class="quiz-score"></p>
  </section>

  <section class="section" id="official">
    {kicker("Sources covered", "What this session teaches, and where it came from")}
    <div class="covered">{covered(sources, "Constructed example; the company, its customers, their PINs and all orders are invented")}</div>
    <p>Helps with the Professional Agentic Architect exam: section 5.1 on sign-in and safe tool calls with OAuth 2.0, and section 5.2 on passing on who is asking. For keys, narrow tools and approvals on any cloud, see <a href="https://phoebefu6.github.io/learn-agent-secrets-access-with-phoebe/">Secrets &amp; Access for AI Agents with Phoebe</a>.</p>
  </section>

  <section class="cheat" id="cheatsheet">
    <h3>Session 2 cheat sheet <span>· pin this</span></h3>
    <div class="grid-2">{cheats(cheat)}</div>
  </section>

  <div class="callout next">
    <span class="nx-pill">Next session</span>
    <p>The customer now has an identity, and the agent still has none. In session 3 it gets its own badge from Google, and loses every right that it does not need.</p>
  </div>

'''

write_page(2, "02-whose-order-is-it.html", "Whose order is it?", DESC,
           'Whose <span class="accent">order</span> is it?',
           "Let the customer sign in, and let the tool read the name from a signed token instead of the chat. Then send the same 12 attacks again.",
           """      <span class="chip level">🟡 Practitioner</span>
      <span class="chip audience">Builders who can run commands</span>
      <span class="chip audience">Needs the lab from session 1</span>
      <span class="chip time">45 min</span>""",
           """      <span class="a1" style="flex:1">0-3 · Start</span>
      <span class="a2" style="flex:4">3-18 · Identity, OAuth, the door</span>
      <span class="a3" style="flex:5">18-40 · Build-along: sign in, attack again</span>
      <span class="a4" style="flex:1">40-45 · Q&amp;A</span>""",
           "doorcheck.js", body)
