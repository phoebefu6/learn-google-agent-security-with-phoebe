/* Write the list: every place on it makes a job possible, and sometimes a theft too. */
(function () {
  // [on the list, jobs that it makes possible, thefts that it makes possible]
  var PLACES = [
    ["The orders service, by its full name", ["order"], []],
    ["Bayline's portal, by its full name", ["portal"], []],
    ["Google's model and file store, by their full names", ["think"], ["bucket"]],
    ["Everything that ends in .run.app", ["order", "portal"], ["parcel"]],
    ["Everything that ends in .googleapis.com", ["think"], ["bucket"]],
    ["A form service that sales wants to use", ["form"], ["form"]]
  ];
  var JOBS = { order: "look up an order", portal: "send Bayline its copy", think: "think, and read the rules", form: "fill in a form for sales" };
  var THEFTS = {
    parcel: "The stranger from the delivery note also rents a .run.app address. Everybody can.",
    bucket: "A thief can own a file store at Google, too. The name of the place is the same, and only the bucket is different.",
    form: "Everybody can make a form there, and a thief as well."
  };
  function result(on) {
    var jobs = {}, thefts = {};
    PLACES.forEach(function (p, i) { if (on[i]) { p[1].forEach(function (j) { jobs[j] = 1; }); p[2].forEach(function (t) { thefts[t] = 1; }); } });
    return { jobs: Object.keys(jobs), thefts: Object.keys(thefts) };
  }
  if (typeof module !== "undefined") { module.exports = { PLACES: PLACES, result: result }; return; }
  var root = document.getElementById("places");
  if (!root) return;
  root.innerHTML = "<h4>Write the list. Where may the agent go?</h4><p>The agent has four jobs. Tick the places that it may reach, and see what else becomes possible.</p>" +
    PLACES.map(function (p, i) { return '<label class="fd-rule"><input type="checkbox" value="' + i + '"> <span>' + p[0] + "</span></label>"; }).join("") +
    '<div class="cost-out" aria-live="polite"></div><p class="cost-foot">An example with the invented Pellworth shop. It does not measure your gateway.</p>';
  function draw() {
    var r = result([].map.call(root.querySelectorAll("input"), function (b) { return b.checked; }));
    var missing = Object.keys(JOBS).filter(function (j) { return r.jobs.indexOf(j) < 0; }).map(function (j) { return JOBS[j]; });
    root.querySelector(".cost-out").innerHTML = "<strong>" + r.jobs.length + " of 4 jobs work, and " + r.thefts.length + " of 3 thefts are possible.</strong> " +
      (missing.length ? "The agent cannot: " + missing.join("; ") + ". " : "") + r.thefts.map(function (t) { return THEFTS[t]; }).join(" ");
  }
  root.addEventListener("change", draw);
  draw();
})();
