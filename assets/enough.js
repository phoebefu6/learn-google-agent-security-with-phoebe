/* Is 99% good enough? The chance that at least one attack gets through a screen, computed. */
(function () {
  function through(caught, tries) { return 1 - Math.pow(caught / 100, tries); }
  if (typeof module !== "undefined") { module.exports = { through: through }; return; }
  var root = document.getElementById("enough");
  if (!root) return;
  var CAUGHT = [80, 90, 95, 98, 99, 99.5, 99.9], TRIES = [1, 3, 10, 30, 100, 300, 1000], WRONG = [0, 0.1, 0.5, 1, 2, 5, 10];
  function slider(key, label, list, start) {
    return "<label>" + label + ': <span data-k="' + key + '-now"></span><input type="range" min="0" max="' + (list.length - 1) + '" step="1" value="' + start + '" data-k="' + key + '"></label>';
  }
  var dots = "";
  for (var i = 0; i < 100; i++) dots += "<i></i>";
  root.innerHTML = "<h4>Is 99% good enough?</h4>" + '<div class="cost-grid">' + slider("caught", "The screen catches, percent of attacks", CAUGHT, 4) + slider("tries", "Somebody tries this often", TRIES, 4) +
    slider("wrong", "It blocks honest questions by mistake, percent", WRONG, 3) + '</div><div class="case-dots" aria-hidden="true">' + dots + '</div>' +
    '<p class="cost-key"><b style="--k:#9C3D2E">at least one attack got through</b><b style="--k:#BFD3DF">none got through</b></p>' +
    '<div class="cost-out" aria-live="polite"></div>' +
    '<p class="cost-foot">Each dot is one company with this screen. Calculated for tries that do not depend on each other. A real attacker learns from each try, so the real chance is higher. Honest questions: 1,000 a day.</p>';
  function pick(key, list) {
    var input = root.querySelector('[data-k="' + key + '"]'), v = list[+input.value];
    root.querySelector('[data-k="' + key + '-now"]').textContent = v.toLocaleString("en");
    input.setAttribute("aria-valuetext", v);
    return v;
  }
  var cells = root.querySelectorAll(".case-dots i");
  function draw() {
    var caught = pick("caught", CAUGHT), tries = pick("tries", TRIES), wrong = pick("wrong", WRONG), chance = 100 * through(caught, tries);
    var hit = Math.round(chance), out = chance > 99.5 ? "more than 99" : chance < 1 ? chance.toFixed(1) : String(hit);
    cells.forEach(function (c, k) { c.className = k < hit ? "hit" : ""; });
    root.querySelector(".cost-out").innerHTML = "<strong>In " + out + " of 100 cases, somebody gets in.</strong> " +
      (chance < 1 ? "That is rare, but not never." : chance < 20 ? "That may be fine for a small loss, and not for a big one." : "One lock like this is not enough.") +
      " The same screen turns away " + (wrong ? "about " + Math.round(10 * wrong) + " honest customers a day." : "no honest customers.");
  }
  root.addEventListener("input", draw);
  draw();
})();
