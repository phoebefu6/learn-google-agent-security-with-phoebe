/* Skip a check at the door, and see who gets in. */
(function () {
  var CHECKS = [["signature", "Is the signature from our sign-in service?"], ["service", "Is the token made for this service?"], ["time", "Is it still good?"],
    ["scope", "Does it allow this action?"], ["owner", "Does the order belong to this customer?"]];
  var CALLERS = [["Bayline opens its own order", []], ["Bayline asks for an order of Northpier", ["owner"]], ["Bayline writes another name into its token", ["signature"]],
    ["A stranger makes a perfect copy, with an own key", ["signature"]], ["Bayline's token for the newsletter service", ["service"]],
    ["Yesterday's token, found in an old log", ["time"]], ["A token for reading asks for a refund", ["scope"]]];
  function opens(caller, on) { return !caller[1].some(function (c) { return on.indexOf(c) >= 0; }); }
  if (typeof module !== "undefined") { module.exports = { CHECKS: CHECKS, CALLERS: CALLERS, opens: opens }; return; }
  var root = document.getElementById("doorcheck");
  if (!root) return;
  root.innerHTML = "<h4>Which checks does your door need?</h4>" + CHECKS.map(function (c) {
    return '<label class="fd-rule"><input type="checkbox" value="' + c[0] + '"' + (c[0] === "signature" ? " checked" : "") + "> " + c[1] + "</label>";
  }).join("") + '<div class="fd-rows"></div><div class="cost-out" aria-live="polite"></div>' +
    '<p class="cost-foot">Every caller fails at most one check here. Real attackers combine them, so a door needs all five.</p>';
  function draw() {
    var on = Array.prototype.map.call(root.querySelectorAll("input:checked"), function (i) { return i.value; }), wrong = 0;
    root.querySelector(".fd-rows").innerHTML = CALLERS.map(function (c) {
      var open = opens(c, on), bad = open && c[1].length > 0;
      if (bad) wrong++;
      return '<div class="fd-row gate-row"><span>' + c[0] + '</span><b class="' + (bad ? "fd-wrong" : open ? "fd-right" : "fd-ask") + '">' + (bad ? "gets in, wrongly" : open ? "gets in" : "stays out") + "</b></div>";
    }).join("");
    root.querySelector(".cost-out").innerHTML = wrong ? "<strong>" + wrong + " of 6 " + (wrong === 1 ? "caller gets" : "callers get") + " in without a right.</strong> Tick one more check, and see who disappears." :
      "<strong>Only the right customer gets in.</strong> Now take one check away again. Each one stops somebody that no other check stops.";
  }
  root.addEventListener("change", draw);
  draw();
})();
