/* Where do you draw the line? One day with 40 invented refund requests, and one person who checks. */
(function () {
  var HONEST = [6, 8, 9, 9, 11, 12, 12, 14, 15, 16, 18, 18, 18, 19, 21, 22, 22, 24, 24, 27, 31, 34, 36, 38, 42, 46, 48, 55, 64, 72, 85, 90, 120, 180, 240, 410];
  var FAKE = [24, 60, 95, 312];
  var LIMITS = [0, 10, 25, 50, 100, 500], TIME = 30; // she has 30 minutes a day for this
  function day(limit) {
    var over = function (d) { return d > limit; }, lost = 0;
    FAKE.forEach(function (d) { if (!over(d)) lost += d; });
    var asks = HONEST.filter(over).length + FAKE.filter(over).length;
    return { asks: asks, seconds: asks ? Math.round(TIME * 60 / asks) : 0, lost: lost, fakeSeen: FAKE.filter(over).length };
  }
  if (typeof module !== "undefined") { module.exports = { HONEST: HONEST, FAKE: FAKE, LIMITS: LIMITS, day: day }; return; }
  var root = document.getElementById("limit");
  if (!root) return;
  root.innerHTML = "<h4>Where do you draw the line?</h4><p>40 refund requests come in today. Four of them are fake. Everything up to your limit is paid at once. The rest goes to Ines, who has 30 minutes a day for this.</p>" +
    LIMITS.map(function (d) { return '<label class="fd-rule"><input type="radio" name="line" value="' + d + '"' + (d === 0 ? " checked" : "") + "> <span>" + (d ? "Pay up to " + d + " dollars at once" : "Pay nothing without Ines") + "</span></label>"; }).join("") +
    '<div class="cost-out" aria-live="polite"></div><p class="cost-foot">Invented requests, and simple division. It does not measure how well a real person checks.</p>';
  function draw() {
    var r = day(+root.querySelector("input:checked").value);
    root.querySelector(".cost-out").innerHTML = "<strong>" + (r.asks ? r.asks + " requests for Ines, " + r.seconds + " seconds each." : "Nothing left for Ines.") + "</strong> " +
      "Fake ones on her desk: " + r.fakeSeen + " of 4. " + (r.lost ? r.lost + " dollars go to fake requests before anybody looks. " : "No fake request is paid without a look. ") +
      (r.asks && r.seconds < 60 ? "Would you call a customer in this time?" : "");
  }
  root.addEventListener("change", draw);
  draw();
})();
