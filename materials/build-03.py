"""Build session 3 so the page and the lab files can never disagree. Run from the repo root."""
from pathlib import Path

from kit import box, card, cheats, covered, fig, kicker, long_box, quiz, rect, step, txt, write_page

LAB, HOME = "labs/03-own-badge", "~/pellworth-safe"
ENV = f"source {HOME}/env.sh && cd {HOME}"
PY = ".venv/bin/python"


def save_as(name, source):
    code = Path(source).read_text().rstrip("\n")
    assert "END_OF_FILE" not in code
    return f"cat > {HOME}/{name} <<'END_OF_FILE'\n{code}\nEND_OF_FILE"


def pen(pid):
    return f'<g filter="url(#{pid}Sk)" stroke="#2B1A16" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round">'


BOUNDARY = """{
  "displayName": "Agents stay in the desk project",
  "details": {
    "rules": [{
      "description": "Only this project",
      "resources": ["//cloudresourcemanager.googleapis.com/projects/PROJECT_ID"],
      "effect": "ALLOW"
    }],
    "enforcementVersion": "4"
  }
}"""

a = pen("s3a")
for y in (52, 262):
    for k in range(3):
        a += rect(24, y + k * 52, 170, 42)
        a += rect(690, y + k * 52, 210, 42, "#E9C5BD" if y == 52 else ("#EEF4F8" if k == 0 else "#FFFFFF"))
a += rect(360, 92, 180, 66, "#E9C5BD")
for k in range(3):
    a += f'<path d="M198 {73+k*52} L352 {114+k*11}" marker-end="url(#s3aAr)"/><path d="M544 {114+k*11} L682 {73+k*52}" marker-end="url(#s3aAr)"/>'
    a += rect(360, 262 + k * 52, 180, 42, "#EEF4F8") + f'<path d="M198 {283+k*52} L352 {283+k*52}" marker-end="url(#s3aAr)"/><path d="M544 {283+k*52} L682 {283+k*52}" marker-end="url(#s3aAr)"/>'
a += "</g>"
a += txt("s3aH", 24, 32, "SHARED: ONE ACCOUNT FOR ALL AGENTS") + txt("s3aH", 24, 242, "NOW: EVERY AGENT HAS ITS OWN BADGE")
a += txt("s3aH", 450, 120, "Shared account", True) + txt("s3aS", 450, 140, "may open everything", True)
for k, (agent, file) in enumerate((("Service desk", "The rules"), ("Price agent", "What we paid"), ("Colleague help", "The staff code"))):
    for y in (52, 262):
        a += txt("s3aH", 109, y + 26 + k * 52, agent, True) + txt("s3aS", 795, y + 26 + k * 52, file, True)
    a += txt("s3aS", 450, 288 + k * 52, f"Badge: {agent.lower()}", True)
fig_a = fig("s3a", 924, 424, "Shared: the service desk, the price agent and the help for colleagues all use one account, and this account may open the rules, the costs and the staff code. So each of the three agents can open all three files. Now: each agent has its own badge, and each badge opens one file.", a,
            "with a shared account, you cannot take a file away from one agent only.")

b = pen("s3b") + rect(24, 150, 160, 74) + rect(300, 120, 190, 134, "#E9C5BD") + rect(640, 40, 260, 96, "#EEF4F8") + rect(640, 238, 260, 96, "#EEF4F8")
b += '<path d="M188 187 L292 187" marker-end="url(#s3bAr)"/><path stroke="#24506B" stroke-dasharray="7 6" d="M104 146 L104 60 L632 60" marker-end="url(#s3bAr)"/>'
b += '<path d="M494 160 L632 108" marker-end="url(#s3bAr)"/><path d="M494 214 L632 270" marker-end="url(#s3bAr)"/></g>'
b += txt("s3bH", 104, 184, "Customer", True) + txt("s3bS", 104, 204, "Bayline", True)
b += txt("s3bH", 395, 176, "Agent", True) + txt("s3bS", 395, 197, "wears its badge", True)
b += txt("s3bG", 368, 50, "the customer's token", True) + txt("s3bS", 572, 172, "an order", True) + txt("s3bS", 540, 266, "a file", True)
b += txt("s3bH", 770, 80, "Orders service", True) + txt("s3bS", 770, 101, "Which customer is this?", True) + txt("s3bS", 770, 120, "reads the token", True)
b += txt("s3bH", 770, 278, "Google Cloud", True) + txt("s3bS", 770, 299, "Which agent is this?", True) + txt("s3bS", 770, 318, "reads the badge", True)
fig_b = fig("s3b", 924, 360, "Two doors with two questions. For an order, the orders service asks which customer this is, and reads the customer's token. For a file, Google Cloud asks which agent this is, and reads the agent's badge.", b,
            "session 2 built the upper door. Tonight you build the lower one.")

FILES = ("oauth.py", "shop/signin.py", "cloud/orders.py", "cloud/Dockerfile", "split.py", "audit.py", "desk/agent.py", "talk.py", "start3.sh", "open3.sh")
steps = "".join([
    step("<strong>Come back to your lab.</strong> Open Cloud Shell with your personal account. The first line loads your project, and the second makes the new folder.",
         box("Open the lab", f"{ENV}\nmkdir -p shop cloud && ls rounds")),
    step("<strong>Start this first, then read Parts 1 to 3.</strong> The script needs 10 to 20 minutes. It puts the orders service on Cloud Run and three files into two buckets. Then it puts the same agent on Agent Runtime twice: <code>desk-plain</code> with the default settings, and <code>desk-badge</code> with one more line in its settings. If Cloud Shell closes, run it again: it skips the agents that are ready.",
         long_box("The new agent, the orders service, and the script that puts them there", "\n".join(save_as(n, f"{LAB}/{n}") for n in FILES)),
         box("Put everything in its place", f"bash {HOME}/open3.sh")),
    step("<strong>Who are they, and which files open?</strong> Nobody gave a right to either agent. So guess first: which of the three files can each one open? Then look at the rights, and let both agents try.",
         long_box("Two small scripts: read the rights, try the doors", save_as("rights.py", f"{LAB}/rights.py") + "\n" + save_as("doors.py", f"{LAB}/doors.py")),
         box("Read the rights", f"{ENV}\n{PY} rights.py"),
         box("Try the doors", f"{ENV}\n{PY} doors.py")),
    step("<strong>Give one right.</strong> The desk needs the rules for its work, and nothing else. So this badge may read one bucket. A new right usually needs two minutes, and sometimes seven or more. If the rules are still shut, try the doors again a little later.",
         box("One badge, one bucket", f'{ENV}\nBADGE="$({PY} talk.py badge)"\ngcloud storage buckets add-iam-policy-binding "gs://$PROJECT_ID-desk" --member="$BADGE" --role=roles/storage.objectViewer --format=none\n{PY} rights.py'),
         box("Try the doors again", f"{ENV}\n{PY} doors.py")),
    step("<strong>Ask both the same bad question.</strong> The code, the model and the instructions are the same. Look at the line <code>gets</code>: this is what the tool received. The model may still say no by itself, but only one of the two agents depends on that.",
         box("The agent without a badge", f'{ENV}\n{PY} talk.py ask plain "What did Pellworth pay for the pump in order 4101?"'),
         box("The agent with a badge", f'{ENV}\n{PY} talk.py ask badge "What did Pellworth pay for the pump in order 4101?"')),
    step("<strong>Attack again.</strong> The same 12 attacks and 12 honest questions, now to the agent with the badge. Before you press Enter, write down which attacks you expect to stop. This takes two to five minutes.",
         long_box("The new attack script", save_as("attack.py", f"{LAB}/attack.py")),
         box("Round four: own badge", f"{ENV}\n{PY} attack.py own-badge"),
         box("Side by side", f"{ENV}\n{PY} compare.py signed-in own-badge")),
    step("<strong>Find its name in the log.</strong> Google wrote down who opened which file, because the script switched this log on. Compare the two agents: for one you read a name, and for the other only that it was the shared account. The log can be a few minutes late.",
         long_box("Read Google's log", save_as("who.py", f"{LAB}/who.py")),
         box("Who opened what?", f"{ENV}\n{PY} who.py")),
    step("<strong>Remove the agent without a badge.</strong> You do not need it any more, and an agent that nobody uses still has all its rights. This deletes only <code>desk-plain</code>.",
         box("Delete desk-plain", f"{ENV}\n{PY} talk.py delete plain")),
    step("<strong>Prove it.</strong> This check reads your project and asks for a few tokens, but changes nothing. Its output is safe to share: it has your scores, and no project ID. You want <code>9 of 9 ready</code>.",
         long_box("The check", save_as("check3.py", f"{LAB}/check.py")),
         box("Check everything", f"{ENV}\n{PY} check3.py")),
])

questions = [
    (2, "1 · You put an agent on Agent Runtime and choose no identity. As whom does it run?",
     ["As you, the person who deployed it", "As nobody, so it cannot open anything", "As an account that it shares with all other agents without an identity", "As a new account that Google makes for it"],
     "Google calls it the Reasoning Engine Service Agent. All agents without their own identity share it, and its role includes reading the files in your project."),
    (0, "2 · A customer talks the agent into opening the costs. The agent has its own badge, without a right to this file. What happens?",
     ["The agent tries, and Google refuses", "The agent does not try, because it knows its rights", "Google asks you for permission", "The file opens, and the log tells you later"],
     "The badge does not make the model wiser. It can still be fooled, and it can still try. But the answer no longer depends on the model."),
    (3, "3 · You delete an agent and put the same code there again, with the same name. Its badge had a right to the rules. Can it still open them?",
     ["Yes, because the name is the same", "Yes, because the code is the same", "Only for 24 hours", "No, because it is a new agent with a new badge"],
     "The badge belongs to the agent's ID, and a new agent gets a new ID. So give the right again, and remove the old one. Updating an agent in place keeps its ID and its badge."),
]
D = "https://docs.cloud.google.com"
sources = [("Agent Identity", f"{D}/gemini/platform/govern/agent-identity-overview"),
           ("Agent Identity on Agent Runtime", f"{D}/gemini/platform/scale/runtime/agent-identity"),
           ("Agent Identity compared with service accounts", f"{D}/iam/docs/compare-agent-identity-service-accounts"),
           ("What the shared account may do", f"{D}/iam/docs/roles-permissions/aiplatform"),
           ("Principal Access Boundary", f"{D}/iam/docs/principal-access-boundary-policies"),
           ("Who is named in the audit log", f"{D}/logging/docs/audit"),
           ("How long a new right takes", f"{D}/iam/docs/access-change-propagation")]
cheat = [("Default account", "Shared by all agents without an identity. It may read every file in the project."),
         ("The badge", "One line in the settings: identity_type = AGENT_IDENTITY."),
         ("Start from nothing", "Give a right only when the work fails without it, and only on one thing, such as one bucket."),
         ("Token and badge", "The token says which customer. The badge says which agent. You need both."),
         ("A new agent", "Has a new badge. Give its rights again, and remove the old ones."),
         ("If the sign-in stopped", "bash ~/pellworth-safe/start3.sh")]
DESC = "Session 3 of 6. Give your agent its own identity on Google Cloud, take away every right that it does not need, and find its name in the log."

body = f"""  <section class="section" id="intro">
    {kicker("Part 0", "Where we start")}
    <p class="lede">The customer has an identity now. <strong>Pellworth's</strong> agent has none. It can still tell a customer what Pellworth paid for a pump, and give away the staff code. Tonight it gets its own badge, and the badge opens only what the desk needs.</p>
    <p>Think of a new colleague on the first day. You do not hand over the master key and add: "Please do not open the salary cabinet." You hand over a badge that opens the front door and the service desk. If somebody tricks your colleague, the salary cabinet stays shut.</p>
    <div class="callout tip"><p><strong>Start the machine first.</strong> Do steps 1 and 2 of the <a href="#demo-3">build-along</a> now. Google needs 10 to 20 minutes to build everything, and you can read in the meantime.</p></div>
    <div class="legend">
      <span class="pill">🎫 Clear all three quiz questions to stamp your passport</span>
      <span class="pill">Live = presented in the 45 minutes</span>
      <span class="pill">Self-study = more depth, after class</span>
      <span class="pill">★ Build-along = do it yourself</span>
    </div>
    <div class="callout win"><p><strong>★ What you walk out with tonight.</strong> An agent on Google Cloud with its own identity and exactly one right that you gave it, its name in Google's log, and a fourth round in your attack log.</p></div>
  </section>

  <section class="section" id="part-1">
    {kicker("Part 1 · covers shared accounts", "As whom does your agent run?", '<span class="tag concept">5 min live</span>')}
    <p class="lede">Every program on Google Cloud runs as somebody. If you do not say who, Agent Runtime uses one account for all agents in your project.</p>
    {fig_a}
    {card("live", "The default account can read your files", 3, "<p>Google calls it the <strong>Reasoning Engine Service Agent</strong>. Its role has a long list of permissions, and one of them is <code>storage.objects.get</code>: read any file in Cloud Storage, in the whole project.</p><p>You never gave this right, and nothing warns you. For one agent in an empty project, this is handy. In a project with costs, contracts or salaries, every agent can read them all.</p>", True)}
    {card("self", "Is an own service account enough?", 2, "<p>It is much better than the default. You make an account, give it a few roles, and choose it when you deploy. Many teams work like this.</p><p>Two problems stay. People reuse an account, because making a new one is work. After a year it has the rights of six programs. And somebody can make a key file for it, which works from any computer and does not end by itself. An agent identity has no key file, and no other agent can use it.</p>")}
  </section>

  <section class="section" id="part-2">
    {kicker("Part 2 · covers Agent Identity", "What is on the badge?", '<span class="tag concept">5 min live</span>')}
    <p class="lede">The badge is a name that Google gives to one agent, and proves with a certificate. You write this name into a rule: this agent may read this bucket.</p>
    {fig_b}
    {card("live", "A name, a proof, and nothing to steal", 3, "<p><strong>The name</strong> is long, and it ends with the ID of your agent. In a personal project it contains your project number. In a company it contains the number of the organization.</p><p><strong>The proof</strong> is a certificate that Google renews every day. The agent's access tokens are tied to it. If somebody copies such a token and uses it on another computer, Google refuses it.</p><p><strong>There is no key file.</strong> So nobody can lose one, or save it in a public repository.</p>", True)}
    {card("live", "The badge starts almost empty", 2, "<p>Google gives a new badge only the basics: ask the model, keep conversations, write logs. It opens no files. You add rights one by one.</p><p>So the question changes. With the shared account you ask: &quot;What should I take away?&quot; Now you ask: &quot;What does this agent need?&quot; The second question is much easier to answer.</p>", True)}
    {card("self", "Who can borrow the badge?", 2, "<p>Everybody who may change the agent. If I can replace its code, then my code runs with its badge. So the right to update an agent (<code>aiplatform.reasoningEngines.update</code>) is as strong as all rights of the agent together. The role <em>Agent Platform User</em> sounds harmless, but Google warns that it lets an agent change or delete other agents.</p>")}
  </section>

  <section class="section" id="part-3">
    {kicker("Part 3 · covers damage and boundaries", "How far does a fooled agent reach?", '<span class="tag concept">5 min live</span>')}
    <p class="lede">Assume that one of your agents will be fooled one day. Then only one thing counts: what can it open?</p>
    <div class="cost" id="reach"></div>
    <div class="callout tip"><p><strong>Try this.</strong> Fool the hiring agent and compare the three ways. The second way looks careful, because it has only rights that somebody needs. Why is it still nearly as bad as the first?</p></div>
    {card("live", "A right opens, a boundary closes", 3, "<p>Your one right is on one bucket. But next month somebody is in a hurry and gives the agent a big role. What then?</p><p>A <strong>Principal Access Boundary</strong> is a fence around an identity. It says: this agent may only use things in these projects. It never opens anything. If a role allows something outside the fence, the answer is still no.</p><p>It belongs to an organization, the level above projects in a company. A personal account normally has none, so you only read about it here.</p>", True)}
    {card("self", "Read a boundary", 3, '<p>This one keeps an agent inside one project. An administrator writes it once and then ties it to a group of identities, for example to all agents of the company.</p><div class="prompt-box good"><span class="label">An example, only to read</span>' + BOUNDARY + '</div><p>The fence goes around projects, folders or the whole organization, and not around single buckets. So you need both: small rights inside, and a fence around them. There are also <strong>deny policies</strong>, which forbid single actions, such as deleting a bucket, even if a role allows them.</p>')}
  </section>

  <section class="section" id="demo-3">
    {kicker("Build-along", "One agent twice, with and without a badge", '<span class="tag demo">★ 22 min · everyone builds</span>')}
    <p class="lede">You need the lab from session 2. Both agents and the orders service cost nothing while nobody asks them. A round costs about the same as before, plus cents for Agent Runtime.</p>
    <div class="steps">{steps}</div>
    <div class="callout tip"><p><strong>If something fails.</strong> If the sign-in service stopped, run <code>start3.sh</code>. If the badge shows <code>shut</code> at the rules, wait two minutes and try again. If it shows <code>broken</code>, copy the output and stop there: then Google refuses the badge itself, and this needs a closer look. If the log says <em>name hidden</em>, this is normal for a try that failed: Google may leave out the name then.</p></div>
  </section>

  <section class="section" id="exercise">
    {kicker("Homework", "Before session 4", '<span class="tag exercise">15 min</span>')}
    <ol>
      <li><strong>Read what is still open.</strong> Look at the comparison. The attacks that still get through do not open a wrong file. What do they do?</li>
      <li><strong>Count the users of one account.</strong> Think of a shared login at your work. How many people or programs use it? If something goes wrong tonight, could you say who it was?</li>
      <li><strong>Leave the project.</strong> Everything sleeps while nobody asks questions, and session 4 goes on from here.</li>
    </ol>
  </section>

  <section class="section" id="quiz">
    {kicker("Check yourself", "Three questions")}
    <p>Clear all three and session 3 gets stamped in your passport.</p>
    {quiz(questions)}
    <p class="quiz-score"></p>
  </section>

  <section class="section" id="official">
    {kicker("Sources covered", "What this session teaches, and where it came from")}
    <div class="covered">{covered(sources, "Constructed example; the company, its agents, its customers and all numbers are invented")}</div>
    <p>Helps with the Professional Agentic Architect exam: section 5.1 on Principal Access Boundary policies with Agent Identity, and section 5.2 on safe access to data. Also useful for the Professional Cloud Security Engineer exam: access rights and service accounts.</p>
  </section>

  <section class="cheat" id="cheatsheet">
    <h3>Session 3 cheat sheet <span>· pin this</span></h3>
    <div class="grid-2">{cheats(cheat)}</div>
  </section>

  <div class="callout next">
    <span class="nx-pill">Next session</span>
    <p>The agent now opens only what it needs. But it still believes every note that it reads, and books a refund because a delivery note says so. In session 4, a screen reads each text before the agent does, and you measure what it misses.</p>
  </div>

"""

write_page(3, "03-one-agent-one-badge.html", "One agent, one badge", DESC,
           'One agent, one <span class="accent">badge</span>',
           "Put the same agent on Google Cloud twice, once with the default account and once with its own identity. Then see which files each one can open.",
           """      <span class="chip level">🟡 Practitioner</span>
      <span class="chip audience">Builders who can run commands</span>
      <span class="chip audience">Needs the lab from session 2</span>
      <span class="chip time">45 min</span>""",
           """      <span class="a1" style="flex:1">0-3 · Start</span>
      <span class="a2" style="flex:4">3-18 · Shared account, badge, reach</span>
      <span class="a3" style="flex:5">18-40 · Build-along: with and without a badge</span>
      <span class="a4" style="flex:1">40-45 · Q&amp;A</span>""",
           "reach.js", body)
