/* Avviso "nuova versione" dentro l'app: uguale in tutte le app di Daniele (Capacitor + @capawesome/capacitor-app-update).
   Se su Google Play (o App Store) c'è una versione più nuova compare una barra in alto con "Aggiorna".
   Su Android l'aggiornamento si fa senza uscire dall'app (schermata di Google Play, poi l'app si riavvia da sola).
   Sul sito (browser) non fa nulla. Viene aggiunto alle pagine solo dentro l'app, al momento di copiare i file in www/. */
(function () {
  var C = window.Capacitor;
  if (!C || typeof C.isNativePlatform !== "function" || !C.isNativePlatform()) return;
  var U = C.Plugins && C.Plugins.AppUpdate;
  if (!U) return;

  var L = String(document.documentElement.lang || navigator.language || "en").slice(0, 2).toLowerCase();
  var TESTI = {
    it: ["Nuova versione disponibile", "Con le ultime novità", "Pronta da installare", "Aggiorna", "Installa", "Più tardi", "Scarico l'aggiornamento…"],
    en: ["New version available", "With the latest improvements", "Ready to install", "Update", "Install", "Later", "Downloading the update…"],
    es: ["Nueva versión disponible", "Con las últimas novedades", "Lista para instalar", "Actualizar", "Instalar", "Más tarde", "Descargando la actualización…"],
    de: ["Neue Version verfügbar", "Mit den neuesten Verbesserungen", "Bereit zur Installation", "Aktualisieren", "Installieren", "Später", "Update wird geladen…"],
    fr: ["Nouvelle version disponible", "Avec les dernières nouveautés", "Prête à installer", "Mettre à jour", "Installer", "Plus tard", "Téléchargement de la mise à jour…"],
    pt: ["Nova versão disponível", "Com as últimas novidades", "Pronta para instalar", "Atualizar", "Instalar", "Mais tarde", "A transferir a atualização…"]
  };
  var T = TESTI[L] || TESTI.en;
  var ultimo = 0, rimandato = false;

  function controlla() {
    if (rimandato || Date.now() - ultimo < 30 * 60 * 1000) return;
    ultimo = Date.now();
    U.getAppUpdateInfo().then(function (info) {
      // 3 = aggiornamento lasciato a metà: lo riprende
      if (info.updateAvailability === 3 && info.immediateUpdateAllowed) return U.performImmediateUpdate();
      if (info.updateAvailability !== 2) return; // 2 = c'è una versione nuova
      barra(info, info.installStatus === 11); // 11 = già scaricata in background
    }).catch(function () {});
  }

  function barra(info, pronta) {
    var vecchia = document.getElementById("agg-app");
    if (vecchia) vecchia.remove();
    var b = document.createElement("div");
    b.id = "agg-app";
    b.setAttribute("role", "status");
    b.style.cssText = "position:fixed;z-index:2147483000;left:10px;right:10px;top:calc(10px + env(safe-area-inset-top,0px));" +
      "max-width:560px;margin:0 auto;display:flex;align-items:center;gap:10px;padding:10px 10px 10px 14px;border-radius:16px;" +
      "background:#ffffff;color:#1d1b26;border:1.5px solid #d9a521;box-shadow:0 8px 30px rgba(20,10,30,.25);" +
      "font:15px/1.3 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;";
    b.innerHTML =
      '<span style="font-size:24px;line-height:1" aria-hidden="true">⬆️</span>' +
      '<span style="flex:1;min-width:0;display:flex;flex-direction:column"><b style="font-weight:700"></b><small style="color:#6b6577;font-size:12.5px"></small></span>' +
      '<button type="button" data-ok style="border:0;border-radius:12px;padding:10px 14px;font:inherit;font-weight:700;color:#fff;background:#1d1b26;cursor:pointer"></button>' +
      '<button type="button" data-no style="border:0;background:none;font-size:18px;color:#6b6577;padding:6px 8px;cursor:pointer">✕</button>';
    b.querySelector("b").textContent = T[0];
    b.querySelector("small").textContent = pronta ? T[2] : T[1];
    var ok = b.querySelector("[data-ok]"), no = b.querySelector("[data-no]");
    ok.textContent = pronta ? T[4] : T[3];
    no.setAttribute("aria-label", T[5]);
    document.body.appendChild(b);

    no.onclick = function () { rimandato = true; b.remove(); };
    ok.onclick = function () {
      if (pronta) return U.completeFlexibleUpdate().catch(apriStore);
      b.remove();
      if (info.immediateUpdateAllowed) {
        return U.performImmediateUpdate().then(function (r) { if (r && r.code !== 0) ultimo = 0; }).catch(apriStore);
      }
      if (info.flexibleUpdateAllowed) {
        avviso(T[6]);
        U.addListener("onFlexibleUpdateStateChange", function (s) { if (s && s.installStatus === 11) barra(info, true); });
        return U.startFlexibleUpdate().catch(apriStore);
      }
      apriStore();
    };
  }

  function apriStore() { U.openAppStore().catch(function () {}); }

  function avviso(testo) {
    var t = document.createElement("div");
    t.textContent = testo;
    t.style.cssText = "position:fixed;z-index:2147483000;left:50%;transform:translateX(-50%);bottom:calc(24px + env(safe-area-inset-bottom,0px));" +
      "background:#1d1b26;color:#fff;padding:10px 16px;border-radius:999px;font:14px system-ui,sans-serif;box-shadow:0 6px 20px rgba(0,0,0,.25)";
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 3500);
  }

  // all'apertura e ogni volta che l'app torna in primo piano
  setTimeout(controlla, 1500);
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") { rimandato = false; controlla(); }
  });
})();
