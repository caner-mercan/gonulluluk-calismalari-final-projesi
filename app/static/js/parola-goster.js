// Parola kutularındaki göz düğmesi: parolayı gösterir / gizler. JavaScript kapalıysa düğme hiç görünmez.
document.querySelectorAll(".kd-goz").forEach(function (dugme) {
  var kutu = document.getElementById(dugme.getAttribute("aria-controls"));
  function ayarla(goster) {
    var ad = goster ? "Parolayı gizle" : "Parolayı göster";
    kutu.type = goster ? "text" : "password";
    dugme.setAttribute("aria-pressed", String(goster));
    dugme.setAttribute("aria-label", ad);
    dugme.title = ad;
  }
  dugme.hidden = false;
  dugme.addEventListener("click", function () {
    ayarla(kutu.type === "password");
    kutu.focus();
  });
  // Gönderirken yeniden gizle: tarayıcı parolayı düz metin olarak hatırlamasın
  kutu.form.addEventListener("submit", function () { ayarla(false); });
});
