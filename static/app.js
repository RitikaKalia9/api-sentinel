// Stop double clicks while a check is running.
document.querySelectorAll(".run-form").forEach(function (form) {
  form.addEventListener("submit", function () {
    var button = form.querySelector("button");
    button.disabled = true;
    button.textContent = "Running...";
  });
});

// "Run all": one request per endpoint, waiting for each one before the next,
// so a slow API cannot make one long request time out.
var runAll = document.getElementById("run-all");
if (runAll) {
  runAll.addEventListener("click", async function () {
    var forms = document.querySelectorAll("table .run-form");
    var status = document.getElementById("run-all-status");
    var passed = 0, failed = 0, deleted = 0, errors = 0;
    document.querySelectorAll("#run-all, table .run-form button").forEach(function (button) {
      button.disabled = true;
    });
    for (var i = 0; i < forms.length; i++) {
      status.textContent = "Checking " + (i + 1) + " of " + forms.length + "...";
      try {
        var response = await fetch(forms[i].action, {
          method: "POST",
          body: new FormData(forms[i]), // includes the CSRF token
          headers: { "Accept": "application/json" }
        });
        var data = await response.json();
        if (data.deleted) { deleted++; }
        else if (data.passed) { passed++; }
        else { failed++; }
      } catch (error) {
        errors++; // carry on with the next endpoint
      }
    }
    status.textContent = "Done: " + passed + " passed, " + failed + " failed" +
      (deleted ? ", " + deleted + " deleted during the run" : "") +
      (errors ? ", " + errors + " could not be run. Reload the page." : ".");
    if (!errors) {
      setTimeout(function () { window.location.reload(); }, 1500);
    }
  });
}
