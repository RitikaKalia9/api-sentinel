// Stop double clicks while a check is running.
document.querySelectorAll(".run-form").forEach(function (form) {
  form.addEventListener("submit", function () {
    var button = form.querySelector("button");
    button.disabled = true;
    button.textContent = "Running...";
  });
});
