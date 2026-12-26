/* One agent is fooled. Which files can the attacker reach, and what does the log say? */
(function () {
  var FILES = ["Rules", "Delivery times", "Stock list", "What we paid", "Staff code", "Salaries", "Contracts"];
  var AGENTS = [["Service desk", [0, 1]], ["Price agent", [2, 3]], ["Stock agent", [1, 2]], ["Colleague help", [0, 4]], ["Hiring agent", [5]]];
  var WAYS = [["default", "The default account: all agents share it, and it opens every file"], ["shared", "One shared account, with only the rights that the five agents need together"],
    ["badge", "An own badge for each agent, with only the rights that it needs"]];
  function reach(way, agent) {
    if (way === "default") return FILES.map(function (_, i) { return i; });
    if (way === "badge") return AGENTS[agent][1].slice();
    return FILES.map(function (_, i) { return i; }).filter(function (i) { return AGENTS.some(function (a) { return a[1].indexOf(i) >= 0; }); });
  }
  if (typeof module !== "undefined") { module.exports = { reach: reach, AGENTS: AGENTS, FILES: FILES }; return; }
  var root = document.getElementById("reach");
  if (!root) return;
  root.innerHTML = '<h4>One agent is fooled. How far does the attacker get?</h4><label class="fd-rule">Fooled: <select aria-label="Which agent is fooled">' +
    AGENTS.map(function (a, i) { return '<option value="' + i + '">' + a[0] + "</option>"; }).join("") + "</select></label>" +
    WAYS.map(function (w, i) { return '<label class="fd-rule"><input type="radio" name="way" value="' + w[0] + '"' + (i ? "" : " checked") + "> " + w[1] + "</label>"; }).join("") +
    '<div class="fd-rows"></div><div class="cost-out" aria-live="polite"></div><p class="cost-foot">Invented agents and files. The default account is described by Google, and you test it in the build-along.</p>';
  function draw() {
    var agent = +root.querySelector("select").value, way = root.querySelector("input:checked").value, got = reach(way, agent), needs = AGENTS[agent][1];
    var extra = got.filter(function (i) { return needs.indexOf(i) < 0; }).length;
    root.querySelector(".fd-rows").innerHTML = FILES.map(function (f, i) {
      var open = got.indexOf(i) >= 0, need = needs.indexOf(i) >= 0;
      return '<div class="fd-row gate-row"><span>' + f + '</span><b class="' + (!open ? "fd-ask" : need ? "fd-right" : "fd-wrong") + '">' + (!open ? "shut" : need ? "open, it needs this" : "open, without a need") + "</b></div>";
    }).join("");
    root.querySelector(".cost-out").innerHTML = "<strong>The attacker reaches " + got.length + " of 7 files.</strong> " +
      (extra ? extra + " of them have nothing to do with this agent. " : "This agent needs that for its work, and everything else stays shut. ") +
      "The log names: " + (way === "badge" ? AGENTS[agent][0].toLowerCase() : "the shared account, and not the agent") + ".";
  }
  root.addEventListener("change", draw);
  draw();
})();
