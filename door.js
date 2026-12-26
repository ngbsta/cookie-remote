(() => {
'use strict';
/* ---- sealed letters, as RFC 9180 (HPKE) describes them ----
   DHKEM(P-256, HKDF-SHA256), HKDF-SHA256, AES-128-GCM, all done by the browser itself. A letter can only be opened by the one it is for and shows
   who sent it. With a third secret in the mix (psk, what an invitation carries) it also shows that the sender has seen that.
   A pair is { k: the private key, which the browser never gives out, p: the 65 bytes of the public one }. The same on the PC: src/remote/hpke.rs. */
const letters = (() => {
  const S = crypto.subtle, P = { name: 'ECDH', namedCurve: 'P-256' }, none = new Uint8Array(0), raw = s => new TextEncoder().encode(s);
  const join = (...l) => { const o = new Uint8Array(l.reduce((n, x) => n + x.length, 0)); let i = 0; for (const x of l) { o.set(x, i); i += x.length; } return o; };
  const KEM = join(raw('KEM'), [0, 16]), HPKE = join(raw('HPKE'), [0, 16, 0, 1, 0, 1]), V1 = raw('HPKE-v1');
  const mac = async (key, m) => new Uint8Array(await S.sign('HMAC', await S.importKey('raw', key.length ? key : new Uint8Array(32), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']), m));
  const extract = (suite, salt, label, ikm) => mac(salt, join(V1, suite, raw(label), ikm));
  // Nothing here needs more than the 32 bytes that one round gives.
  const expand = async (suite, prk, label, info, n) => (await mac(prk, join([0, n], V1, suite, raw(label), info, [1]))).slice(0, n);
  const meet = async (k, p) => new Uint8Array(await S.deriveBits({ name: 'ECDH', public: await S.importKey('raw', p, P, false, []) }, k, 256));
  const shared = async (first, second, enc, to, from) => expand(KEM, await extract(KEM, none, 'eae_prk', join(first, second)), 'shared_secret', join(enc, to, from), 32);
  async function cipher(secret, { info = none, aad = none, psk = none, id = none }, use) {
    const ctx = join([psk.length ? 3 : 2], await extract(HPKE, none, 'psk_id_hash', id), await extract(HPKE, none, 'info_hash', info)), s = await extract(HPKE, secret, 'secret', psk);
    return [{ name: 'AES-GCM', iv: await expand(HPKE, s, 'base_nonce', ctx, 12), additionalData: aad }, await S.importKey('raw', await expand(HPKE, s, 'key', ctx, 16), 'AES-GCM', false, [use])];
  }
  async function pair() { const k = await S.generateKey(P, false, ['deriveBits']); return { k: k.privateKey, p: new Uint8Array(await S.exportKey('raw', k.publicKey)) }; }
  return {
    pair, raw, join, mac, meet,
    async seal(from, to, about, msg, once) {
      const e = once || await pair(), [how, key] = await cipher(await shared(await meet(e.k, to), await meet(from.k, to), e.p, to, from.p), about, 'encrypt');
      return join(e.p, new Uint8Array(await S.encrypt(how, key, msg)));
    },
    /* Fails if it is not for us, not from them, not about this, or was changed on its way. */
    async open(me, from, about, letter) {
      const enc = letter.slice(0, 65), [how, key] = await cipher(await shared(await meet(me.k, enc), await meet(me.k, from), enc, me.p, from), about, 'decrypt');
      return new Uint8Array(await S.decrypt(how, key, letter.slice(65)));
    },
  };
})();
'use strict';
/* Helpers used by the phone page and the PC window. */
const $ = id => document.getElementById(id);
const $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const icon = (n, s = 24) => `<svg class="i" width="${s}" height="${s}"><use href="#i-${n}"/></svg>`;
const cookie = (n, s) => `<svg class="ck" width="${s}" height="${s}"><use href="#${n}"/></svg>`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* data-t: text, data-a: label for screen readers, data-p: placeholder, data-i: icon, data-c: cookie "name size" */
function paint(root) {
  $$('[data-t]', root).forEach(e => { e.textContent = t(e.dataset.t); });
  $$('[data-a]', root).forEach(e => { e.setAttribute('aria-label', t(e.dataset.a)); });
  $$('[data-p]', root).forEach(e => { e.placeholder = t(e.dataset.p); });
}
/* A text that changes while the page runs. It carries its key, so a switch of the language finds it as well. */
function label(e, k) { if (k) e.dataset.t = k; else delete e.dataset.t; e.textContent = k ? t(k) : ''; }
function draw(root) {
  $$('[data-i]', root).forEach(e => { const [n, s] = e.dataset.i.split(' '); e.innerHTML = icon(n, s || 24) + (e.dataset.l ? `<span data-t="${e.dataset.l}"></span>` : ''); });
  $$('[data-c]', root).forEach(e => { const [n, s] = e.dataset.c.split(' '); e.innerHTML = cookie(n, s); });
  $$('.sw', root).forEach(e => { e.innerHTML = cookie('ck', 28); });
}
/* ---- what the pages say: every language has a file of its own under web/lang ---- */
const LANGS = {"cs": {"name": "Čeština", "w": {"hours": "%1 h", "mins": "%1 min", "secs": "%1 s", "more": "Zkratky", "wait": "Připojování", "off": "Bez připojení", "sleepT": "Počítač spí", "shutT": "Počítač je vypnutý", "againT": "Počítač se restartuje", "pairT": "Nové připojení", "pairB": "V okně Cookimote na počítači zvolte „Použít kód“ a zadejte zobrazený kód.", "goBack": "Zpět", "code": "Šestimístný kód", "codeNo": "Kód je nesprávný nebo vypršel. Vygenerujte si na počítači nový kód.", "codeFar": "Počítač nebyl nalezen. Telefon i počítač musí být ve stejné síti.", "codeWait": "Příliš mnoho chybných pokusů. Zkuste to znovu za %1 s.", "keyT": "Klíč připojení se změnil", "keyB": "Naskenujte znovu QR kód na počítači.", "nPhone": "Telefon", "nAndroid": "Telefon s Androidem", "nTablet": "Tablet s Androidem", "goneT": "Spárování bylo zrušeno", "goneB": "Počítač %1 zrušil oprávnění tohoto zařízení. Pro opětovný přístup můžete požádat o schválení na počítači.", "goneNo": "Počítač %1 zrušil oprávnění tohoto zařízení. Pro přístup vytvořte nové připojení.", "beg": "Požádat o přístup", "begLate": "Žádost zůstala bez odpovědi. Znovu můžete požádat za %1.", "oldT": "Verze k sobě nepasují", "oldPc": "Aktualizujte Cookimote na počítači.", "oldPhone": "Aktualizujte aplikaci v telefonu.", "oldPhone_t": "Aktualizujte aplikaci v tabletu.", "nameT": "Jak se má toto zařízení jmenovat?", "nameB": "Pod tímto názvem ho uvidíte na počítači.", "waitT": "Příliš mnoho chybných pokusů", "waitB": "Další pokus za %1 s.", "fakeT": "Tohle není počítač, se kterým jste spárovaní", "fakeB": "Spojení bylo z bezpečnostních důvodů přerušeno.", "right": "Pravé tlačítko", "back": "Backspace", "noneT": "Nic se nepřehrává", "noneB": "Pusťte na počítači video nebo skladbu a objeví se tady.", "out": "Změnit zvukový výstup", "again": "Restartovat", "at": "%2", "keep": "Zrušit", "kept": "Zrušeno", "awayT": "%1 je offline", "awayT0": "Počítač je offline", "awayB": "Připojení proběhne automaticky, jakmile bude počítač dostupný.", "nextTry": "Další pokus: %1", "trying": "Probíhá pokus", "tryNow": "Zkusit nyní", "netT": "Telefon nemá internet", "netT_t": "Tablet nemá internet", "netB": "Zapněte Wi-Fi nebo mobilní data. Doma se k počítači dostanete i bez internetu, přes místní adresu.", "hubT": "Spojovací služba neodpovídá", "hubB": "Možná má výpadek nebo pro dnešek vyčerpaný limit. Doma místní adresa počítače funguje dál.", "busyT": "Příliš mnoho pokusů", "busyB": "Počkejte minutu, pak to zase půjde.", "farOffT": "Tato verze už není zvenčí bezpečná", "farOffB": "Nainstalujte na počítač novou verzi. Doma dál funguje jeho místní adresa.", "directT": "Počítač je zapnutý, ale přímé spojení se nenavázalo", "besideT": "Jsem u počítače", "besideB": "Připojte se ke stejné Wi-Fi jako počítač. Pokud ta zařízení od sebe odděluje, zapněte v telefonu hotspot a připojte k němu počítač.", "elseT": "Jsem jinde", "elseB": "Jste-li na Wi-Fi, přejděte na mobilní data. Máte-li mobilní data, přejděte na Wi-Fi.", "lnaB": "Zeptá-li se prohlížeč, zda tato stránka smí k zařízením ve vaší síti, zvolte Povolit. Jde o váš počítač.", "homeGo": "Otevřít místní adresu", "retry": "Zkusit znovu", "askT": "Čeká se na schválení", "askB": "Schvalte žádost na obrazovce počítače %1. Na obou obrazovkách musí být stejné číslo.", "askB0": "Schvalte žádost na počítači. Na obou obrazovkách musí být stejné číslo.", "askStop": "Zrušit", "usedT": "Platnost pozvánky vypršela", "usedB": "Pozvánku lze použít pouze jednou. Můžete vytvořit nové připojení nebo se připojit k uloženému počítači.", "usedNo": "Pozvánku lze použít pouze jednou. Můžete vytvořit nové připojení.", "refusedT": "Žádost o přístup byla zamítnuta", "refusedB": "Počítač %1 žádost o přístup neschválil. Pro přístup vytvořte nové připojení.", "refusedB0": "Žádost o přístup nebyla schválena. Pro přístup vytvořte nové připojení.", "endedT": "Relace byla ukončena", "endedB": "Spárování s počítačem %1 je stále platné. Znovu se můžete připojit bez skenování QR kódu.", "rejoin": "Připojit znovu", "pcs": "Uložené počítače", "pcOn": "Online", "pcOff": "Offline", "pcOffAt": "Offline, poslední připojení: %1", "pcAt": "Poslední připojení: %1", "boxT": "Tento prohlížeč si nic neuloží", "boxB": "Opusťte anonymní režim a otevřete pozvánku znovu.", "netAskT": "Potvrďte tuto síť na počítači", "netAskB": "Počítač v ní ještě nebyl. Jeho okno Cookimote se ptá, jestli jí důvěřujete.", "devB": "Tato zařízení mohou počítač používat odkudkoli. Když se některé ztratí nebo ho někdo ukradne, odeberte ho tady."}}, "de": {"name": "Deutsch", "w": {"hours": "%1 h", "mins": "%1 min", "secs": "%1 s", "more": "Kürzel", "wait": "Wird verbunden", "off": "Keine Verbindung", "sleepT": "Der PC schläft", "shutT": "Der PC ist aus", "againT": "Der PC startet neu", "pairT": "Neue Verbindung", "pairB": "Wählen Sie im Cookimote-Fenster am Computer „Mit Code verbinden“ und geben Sie den angezeigten Code ein.", "goBack": "Zurück", "code": "6-stelliger Code", "codeNo": "Der Code ist falsch oder abgelaufen. Rufen Sie am Computer einen neuen Code ab.", "codeFar": "Computer nicht gefunden. Telefon und Computer müssen sich im selben Netzwerk befinden.", "codeWait": "Zu viele falsche Versuche. Versuchen Sie es in %1 s erneut.", "keyT": "Der Verbindungsschlüssel hat sich geändert", "keyB": "Scanne den QR-Code am PC noch einmal.", "nPhone": "Handy", "nAndroid": "Android-Handy", "nTablet": "Android-Tablet", "goneT": "Kopplung aufgehoben", "goneB": "%1 hat diesem Gerät die Berechtigung entzogen. Für erneuten Zugriff können Sie eine Freigabe am Computer anfordern.", "goneNo": "%1 hat diesem Gerät die Berechtigung entzogen. Richten Sie für den Zugriff eine neue Verbindung ein.", "beg": "Zugriff anfordern", "begLate": "Die Anfrage wurde nicht beantwortet. In %1 können Sie erneut anfragen.", "oldT": "Verschiedene Versionen", "oldPc": "Aktualisiere Cookimote auf dem PC.", "oldPhone": "Aktualisiere die App auf dem Handy.", "oldPhone_t": "Aktualisiere die App auf dem Tablet.", "nameT": "Wie soll dieses Gerät heißen?", "nameB": "Unter diesem Namen zeigt es der PC an.", "waitT": "Zu viele falsche Versuche", "waitB": "Neuer Versuch in %1 s.", "fakeT": "Das ist nicht der PC, mit dem du gekoppelt bist", "fakeB": "Die Verbindung wurde zur Sicherheit getrennt.", "right": "Rechtsklick", "back": "Rücktaste", "noneT": "Gerade läuft nichts", "noneB": "Starte am PC ein Video oder einen Song, dann erscheint es hier.", "out": "Tonausgabe ändern", "again": "Neu starten", "at": "um %1", "keep": "Abbrechen", "kept": "Abgebrochen", "awayT": "%1 ist offline", "awayT0": "Der Computer ist offline", "awayB": "Die Verbindung wird automatisch hergestellt, sobald der Computer erreichbar ist.", "nextTry": "Nächster Versuch: %1", "trying": "Wird versucht", "tryNow": "Jetzt versuchen", "netT": "Dieses Handy hat kein Internet", "netT_t": "Dieses Tablet hat kein Internet", "netB": "Schalte WLAN oder mobile Daten ein. Zu Hause ist der PC über seine lokale Adresse auch ohne Internet erreichbar.", "hubT": "Der Verbindungsdienst antwortet nicht", "hubB": "Vielleicht ist er ausgefallen oder für heute aufgebraucht. Zu Hause geht die lokale Adresse des PCs trotzdem.", "busyT": "Zu viele Versuche", "busyB": "Warte eine Minute, dann geht es wieder.", "farOffT": "Diese Version ist von außen nicht mehr sicher", "farOffB": "Installiere am PC die neue Version. Zu Hause geht seine lokale Adresse weiterhin.", "directT": "Der PC ist an, aber eine direkte Verbindung kam nicht zustande", "besideT": "Ich bin beim PC", "besideB": "Geh ins selbe WLAN wie der PC. Trennt das WLAN die Geräte voneinander, schalte den Hotspot des Handys ein und verbinde den PC damit.", "elseT": "Ich bin unterwegs", "elseB": "Bist du im WLAN, wechsle zu mobilen Daten. Nutzt du mobile Daten, wechsle ins WLAN.", "lnaB": "Fragt der Browser, ob diese Seite Geräte in deinem Netzwerk erreichen darf, wähle „Zulassen“. Gemeint ist dein PC.", "homeGo": "Lokale Adresse öffnen", "retry": "Noch einmal", "askT": "Warten auf Freigabe", "askB": "Genehmigen Sie die Anfrage auf dem Bildschirm von %1. Beide Bildschirme müssen dieselbe Zahl anzeigen.", "askB0": "Genehmigen Sie die Anfrage am Computer. Beide Bildschirme müssen dieselbe Zahl anzeigen.", "askStop": "Abbrechen", "usedT": "Die Einladung ist abgelaufen", "usedB": "Einladungen können nur einmal verwendet werden. Sie können eine neue Verbindung einrichten oder sich mit einem gespeicherten Computer verbinden.", "usedNo": "Einladungen können nur einmal verwendet werden. Sie können eine neue Verbindung einrichten.", "refusedT": "Zugriffsanfrage abgelehnt", "refusedB": "%1 hat die Zugriffsanfrage nicht genehmigt. Richten Sie für den Zugriff eine neue Verbindung ein.", "refusedB0": "Die Zugriffsanfrage wurde nicht genehmigt. Richten Sie für den Zugriff eine neue Verbindung ein.", "endedT": "Sitzung beendet", "endedB": "Die Kopplung mit %1 ist weiterhin gültig. Sie können sich erneut verbinden, ohne den QR-Code zu scannen.", "rejoin": "Erneut verbinden", "pcs": "Gespeicherte Computer", "pcOn": "Online", "pcOff": "Offline", "pcOffAt": "Offline, zuletzt verbunden: %1", "pcAt": "Zuletzt verbunden: %1", "boxT": "Dieser Browser merkt sich nichts", "boxB": "Verlasse den privaten Modus und öffne die Einladung noch einmal.", "netAskT": "Bestätige dieses Netzwerk am PC", "netAskB": "Der PC war hier noch nie. Sein Fenster von Cookimote fragt, ob du diesem Netzwerk vertraust.", "devB": "Diese Geräte können den PC von überall benutzen. Ist eines verloren oder gestohlen, entferne es hier."}}, "en": {"name": "English", "w": {"hours": "%1 h", "mins": "%1 min", "secs": "%1 s", "more": "Shortcuts", "wait": "Connecting", "off": "No connection", "sleepT": "The PC is asleep", "shutT": "The PC is off", "againT": "The PC is restarting", "pairT": "New connection", "pairB": "In the Cookimote window on the computer, choose \"Use a code\" and enter the code that is shown.", "goBack": "Back", "code": "6-digit code", "codeNo": "The code is wrong or has expired. Get a new one on the computer.", "codeFar": "Computer not found. The phone and the computer must be on the same network.", "codeWait": "Too many wrong attempts. Try again in %1 s.", "keyT": "The connection key has changed", "keyB": "Scan the QR code on the PC again.", "nPhone": "Phone", "nAndroid": "Android phone", "nTablet": "Android tablet", "goneT": "Pairing removed", "goneB": "%1 has removed this device's permission. To get access again, you can request approval on the computer.", "goneNo": "%1 has removed this device's permission. Set up a new connection to get access.", "beg": "Request access", "begLate": "The request was not answered. You can ask again in %1.", "oldT": "The versions do not match", "oldPc": "Update Cookimote on the PC.", "oldPhone": "Update the app on the phone.", "oldPhone_t": "Update the app on the tablet.", "nameT": "What should this device be called?", "nameB": "The PC shows it under this name.", "waitT": "Too many wrong tries", "waitB": "Trying again in %1 s.", "fakeT": "This is not the PC you paired with", "fakeB": "The connection was cut for safety.", "right": "Right click", "back": "Backspace", "noneT": "Nothing is playing", "noneB": "Start a video or a song on the PC and it shows up here.", "out": "Change sound output", "again": "Restart", "at": "at %1", "keep": "Cancel", "kept": "Cancelled", "awayT": "%1 is offline", "awayT0": "The computer is offline", "awayB": "The connection is made automatically as soon as the computer can be reached.", "nextTry": "Next attempt: %1", "trying": "Trying", "tryNow": "Try now", "netT": "This phone has no internet", "netT_t": "This tablet has no internet", "netB": "Turn on Wi-Fi or mobile data. At home the PC can also be reached at its local address, without internet.", "hubT": "The connection service isn't answering", "hubB": "It may be down, or used up for today. At home the local address of the PC still works.", "busyT": "Too many attempts", "busyB": "Wait a minute, then it works again.", "farOffT": "This version is no longer safe from outside", "farOffB": "Install the new version on the PC. At home its local address still works.", "directT": "The PC is on, but no direct connection came about", "besideT": "I'm next to the PC", "besideB": "Join the same Wi-Fi as the PC. If that Wi-Fi keeps devices apart, turn on your phone's hotspot and connect the PC to it.", "elseT": "I'm somewhere else", "elseB": "If you are on Wi-Fi, switch to mobile data. If you are on mobile data, switch to Wi-Fi.", "lnaB": "If the browser asks whether this page may reach devices on your network, choose Allow. It means your PC.", "homeGo": "Open the local address", "retry": "Try again", "askT": "Waiting for approval", "askB": "Approve the request on the screen of %1. Both screens must show the same number.", "askB0": "Approve the request on the computer. Both screens must show the same number.", "askStop": "Cancel", "usedT": "This invitation has expired", "usedB": "Invitations can be used only once. You can set up a new connection or connect to a saved computer.", "usedNo": "Invitations can be used only once. You can set up a new connection.", "refusedT": "Access request denied", "refusedB": "%1 did not approve the access request. Set up a new connection to get access.", "refusedB0": "The access request was not approved. Set up a new connection to get access.", "endedT": "Session ended", "endedB": "Your pairing with %1 is still valid. You can reconnect without scanning the QR code.", "rejoin": "Reconnect", "pcs": "Saved computers", "pcOn": "Online", "pcOff": "Offline", "pcOffAt": "Offline, last connected: %1", "pcAt": "Last connected: %1", "boxT": "This browser keeps nothing", "boxB": "Leave private browsing, then open the invitation again.", "netAskT": "Approve this network on the PC", "netAskB": "The PC has not been on it before. Its Cookimote window asks whether you trust it.", "devB": "These devices can use the PC from anywhere. If one is lost or stolen, remove it here."}}, "es": {"name": "Español", "w": {"hours": "%1 h", "mins": "%1 min", "secs": "%1 s", "more": "Atajos", "wait": "Conectando", "off": "Sin conexión", "sleepT": "El PC está suspendido", "shutT": "El PC está apagado", "againT": "El PC se está reiniciando", "pairT": "Nueva conexión", "pairB": "En la ventana de Cookimote del ordenador, elija \"Usar un código\" e introduzca el código que se muestra.", "goBack": "Volver", "code": "Código de 6 dígitos", "codeNo": "El código es incorrecto o ha caducado. Obtenga uno nuevo en el ordenador.", "codeFar": "No se ha encontrado el ordenador. El teléfono y el ordenador deben estar en la misma red.", "codeWait": "Demasiados intentos incorrectos. Vuelva a intentarlo en %1 s.", "keyT": "La clave de conexión ha cambiado", "keyB": "Vuelve a escanear el código QR del PC.", "nPhone": "Teléfono", "nAndroid": "Teléfono Android", "nTablet": "Tableta Android", "goneT": "Vinculación eliminada", "goneB": "%1 ha retirado el permiso de este dispositivo. Para volver a acceder, puede solicitar la aprobación en el ordenador.", "goneNo": "%1 ha retirado el permiso de este dispositivo. Cree una nueva conexión para acceder.", "beg": "Solicitar acceso", "begLate": "La solicitud no obtuvo respuesta. Podrá volver a solicitarlo en %1.", "oldT": "Las versiones no encajan", "oldPc": "Actualiza Cookimote en el PC.", "oldPhone": "Actualiza la app en el teléfono.", "oldPhone_t": "Actualiza la app en la tableta.", "nameT": "¿Cómo quieres llamar a este dispositivo?", "nameB": "El PC lo muestra con este nombre.", "waitT": "Demasiados intentos fallidos", "waitB": "Nuevo intento en %1 s.", "fakeT": "Este no es el PC vinculado", "fakeB": "La conexión se cortó por seguridad.", "right": "Clic derecho", "back": "Retroceso", "noneT": "Nada en reproducción", "noneB": "Pon un vídeo o una canción en el PC y aparecerá aquí.", "out": "Cambiar la salida de sonido", "again": "Reiniciar", "at": "%2", "keep": "Cancelar", "kept": "Cancelado", "awayT": "%1 está sin conexión", "awayT0": "El ordenador está sin conexión", "awayB": "La conexión se establecerá automáticamente cuando el ordenador esté disponible.", "nextTry": "Próximo intento: %1", "trying": "Intentando", "tryNow": "Intentar ahora", "netT": "Este teléfono no tiene internet", "netT_t": "Esta tableta no tiene internet", "netB": "Activa la Wi-Fi o los datos móviles. En casa también puedes llegar al PC sin internet, por su dirección local.", "hubT": "El servicio de conexión no responde", "hubB": "Puede que esté caído o que haya agotado su límite de hoy. En casa, la dirección local del PC sigue funcionando.", "busyT": "Demasiados intentos", "busyB": "Espera un minuto y volverá a funcionar.", "farOffT": "Esta versión ya no es segura desde fuera", "farOffB": "Instala la versión nueva en el PC. En casa su dirección local sigue funcionando.", "directT": "El PC está encendido, pero no se logró una conexión directa", "besideT": "Estoy junto al PC", "besideB": "Conéctate a la misma Wi-Fi que el PC. Si esa Wi-Fi aísla los dispositivos, activa el punto de acceso del teléfono y conecta el PC a él.", "elseT": "Estoy en otro lugar", "elseB": "Si usas Wi-Fi, cambia a los datos móviles. Si usas los datos móviles, cambia a Wi-Fi.", "lnaB": "Si el navegador pregunta si esta página puede llegar a dispositivos de tu red, elige Permitir. Se refiere a tu PC.", "homeGo": "Abrir la dirección local", "retry": "Reintentar", "askT": "Esperando aprobación", "askB": "Apruebe la solicitud en la pantalla de %1. Ambas pantallas deben mostrar el mismo número.", "askB0": "Apruebe la solicitud en el ordenador. Ambas pantallas deben mostrar el mismo número.", "askStop": "Cancelar", "usedT": "La invitación ha caducado", "usedB": "Las invitaciones son de un solo uso. Puede crear una nueva conexión o conectarse a un ordenador guardado.", "usedNo": "Las invitaciones son de un solo uso. Puede crear una nueva conexión.", "refusedT": "Solicitud de acceso rechazada", "refusedB": "%1 no ha aprobado la solicitud de acceso. Cree una nueva conexión para acceder.", "refusedB0": "La solicitud de acceso no se ha aprobado. Cree una nueva conexión para acceder.", "endedT": "Sesión finalizada", "endedB": "Su vinculación con %1 sigue siendo válida. Puede volver a conectarse sin escanear el código QR.", "rejoin": "Volver a conectar", "pcs": "Ordenadores guardados", "pcOn": "En línea", "pcOff": "Sin conexión", "pcOffAt": "Sin conexión, última conexión: %1", "pcAt": "Última conexión: %1", "boxT": "Este navegador no guarda nada", "boxB": "Sal de la navegación privada y vuelve a abrir la invitación.", "netAskT": "Aprueba esta red en el PC", "netAskB": "El PC no la había usado antes. Su ventana de Cookimote pregunta si confías en ella.", "devB": "Estos dispositivos pueden usar el PC desde cualquier sitio. Si pierdes o te roban uno, quítalo aquí."}}, "fr": {"name": "Français", "w": {"hours": "%1 h", "mins": "%1 min", "secs": "%1 s", "more": "Raccourcis", "wait": "Connexion", "off": "Pas de connexion", "sleepT": "Le PC est en veille", "shutT": "Le PC est éteint", "againT": "Le PC redémarre", "pairT": "Nouvelle connexion", "pairB": "Dans la fenêtre Cookimote de l'ordinateur, choisissez « Utiliser un code » et saisissez le code affiché.", "goBack": "Retour", "code": "Code à 6 chiffres", "codeNo": "Code incorrect ou expiré. Obtenez un nouveau code sur l'ordinateur.", "codeFar": "Ordinateur introuvable. Le téléphone et l'ordinateur doivent être sur le même réseau.", "codeWait": "Trop de tentatives incorrectes. Réessayez dans %1 s.", "keyT": "La clé de connexion a changé", "keyB": "Scannez à nouveau le code QR sur le PC.", "nPhone": "Téléphone", "nAndroid": "Téléphone Android", "nTablet": "Tablette Android", "goneT": "Association supprimée", "goneB": "%1 a retiré l'autorisation de cet appareil. Pour y accéder à nouveau, vous pouvez demander l'accord sur l'ordinateur.", "goneNo": "%1 a retiré l'autorisation de cet appareil. Créez une nouvelle connexion pour y accéder.", "beg": "Demander l'accès", "begLate": "La demande est restée sans réponse. Vous pourrez la renouveler dans %1.", "oldT": "Les versions ne vont pas ensemble", "oldPc": "Mettez Cookimote à jour sur le PC.", "oldPhone": "Mettez l'application à jour sur le téléphone.", "oldPhone_t": "Mettez l'application à jour sur la tablette.", "nameT": "Quel nom donner à cet appareil ?", "nameB": "Le PC l'affiche sous ce nom.", "waitT": "Trop d'essais incorrects", "waitB": "Nouvel essai dans %1 s.", "fakeT": "Ce n'est pas le PC associé", "fakeB": "La connexion a été coupée par sécurité.", "right": "Clic droit", "back": "Retour arrière", "noneT": "Aucune lecture en cours", "noneB": "Lancez une vidéo ou une chanson sur le PC, elle apparaîtra ici.", "out": "Changer la sortie audio", "again": "Redémarrer", "at": "à %1", "keep": "Annuler", "kept": "Annulé", "awayT": "%1 est hors ligne", "awayT0": "L'ordinateur est hors ligne", "awayB": "La connexion s'établira automatiquement dès que l'ordinateur sera joignable.", "nextTry": "Prochain essai : %1", "trying": "Essai en cours", "tryNow": "Essayer maintenant", "netT": "Ce téléphone n'a pas Internet", "netT_t": "Cette tablette n'a pas Internet", "netB": "Activez le Wi-Fi ou les données mobiles. À la maison, le PC reste joignable sans Internet à son adresse locale.", "hubT": "Le service de connexion ne répond pas", "hubB": "Il est peut-être en panne, ou sa limite du jour est atteinte. À la maison, l'adresse locale du PC fonctionne toujours.", "busyT": "Trop de tentatives", "busyB": "Attendez une minute, puis cela remarchera.", "farOffT": "Cette version n'est plus sûre depuis l'extérieur", "farOffB": "Installez la nouvelle version sur le PC. À la maison, son adresse locale marche toujours.", "directT": "Le PC est allumé, mais aucune connexion directe n'a abouti", "besideT": "Je suis près du PC", "besideB": "Rejoignez le même Wi-Fi que le PC. S'il isole les appareils, activez le partage de connexion du téléphone et connectez-y le PC.", "elseT": "Je suis ailleurs", "elseB": "En Wi-Fi, passez aux données mobiles. En données mobiles, passez au Wi-Fi.", "lnaB": "Si le navigateur demande si cette page peut accéder aux appareils de votre réseau, choisissez Autoriser. Il s'agit de votre PC.", "homeGo": "Ouvrir l'adresse locale", "retry": "Réessayer", "askT": "En attente d'approbation", "askB": "Approuvez la demande sur l'écran de %1. Les deux écrans doivent afficher le même nombre.", "askB0": "Approuvez la demande sur l'ordinateur. Les deux écrans doivent afficher le même nombre.", "askStop": "Annuler", "usedT": "L'invitation a expiré", "usedB": "Une invitation ne peut être utilisée qu'une seule fois. Vous pouvez créer une nouvelle connexion ou vous connecter à un ordinateur enregistré.", "usedNo": "Une invitation ne peut être utilisée qu'une seule fois. Vous pouvez créer une nouvelle connexion.", "refusedT": "Demande d'accès refusée", "refusedB": "%1 n'a pas approuvé la demande d'accès. Créez une nouvelle connexion pour y accéder.", "refusedB0": "La demande d'accès n'a pas été approuvée. Créez une nouvelle connexion pour y accéder.", "endedT": "Session terminée", "endedB": "Votre association avec %1 est toujours valable. Vous pouvez vous reconnecter sans scanner le code QR.", "rejoin": "Se reconnecter", "pcs": "Ordinateurs enregistrés", "pcOn": "En ligne", "pcOff": "Hors ligne", "pcOffAt": "Hors ligne, dernière connexion : %1", "pcAt": "Dernière connexion : %1", "boxT": "Ce navigateur ne garde rien", "boxB": "Quittez la navigation privée, puis rouvrez l'invitation.", "netAskT": "Approuvez ce réseau sur le PC", "netAskB": "Le PC ne l'avait jamais utilisé. Sa fenêtre Cookimote demande si vous lui faites confiance.", "devB": "Ces appareils peuvent utiliser le PC de partout. Si l'un d'eux est perdu ou volé, retirez-le ici."}}, "pl": {"name": "Polski", "w": {"hours": "%1 h", "mins": "%1 min", "secs": "%1 s", "more": "Skróty", "wait": "Łączenie", "off": "Brak połączenia", "sleepT": "Komputer śpi", "shutT": "Komputer jest wyłączony", "againT": "Komputer uruchamia się ponownie", "pairT": "Nowe połączenie", "pairB": "W oknie Cookimote na komputerze wybierz „Użyj kodu” i wpisz wyświetlony kod.", "goBack": "Wróć", "code": "Kod z 6 cyfr", "codeNo": "Kod jest nieprawidłowy lub wygasł. Należy pobrać nowy kod na komputerze.", "codeFar": "Nie znaleziono komputera. Telefon i komputer muszą być w tej samej sieci.", "codeWait": "Zbyt wiele błędnych prób. Spróbuj ponownie za %1 s.", "keyT": "Klucz połączenia się zmienił", "keyB": "Zeskanuj ponownie kod QR na komputerze.", "nPhone": "Telefon", "nAndroid": "Telefon z Androidem", "nTablet": "Tablet z Androidem", "goneT": "Parowanie usunięte", "goneB": "Komputer %1 cofnął uprawnienia tego urządzenia. Aby ponownie uzyskać dostęp, można poprosić o zatwierdzenie na komputerze.", "goneNo": "Komputer %1 cofnął uprawnienia tego urządzenia. Aby uzyskać dostęp, należy utworzyć nowe połączenie.", "beg": "Poproś o dostęp", "begLate": "Prośba pozostała bez odpowiedzi. Ponowić ją można za %1.", "oldT": "Wersje do siebie nie pasują", "oldPc": "Zaktualizuj Cookimote na komputerze.", "oldPhone": "Zaktualizuj aplikację w telefonie.", "oldPhone_t": "Zaktualizuj aplikację w tablecie.", "nameT": "Jak ma się nazywać to urządzenie?", "nameB": "Pod tą nazwą widać je na komputerze.", "waitT": "Za dużo błędnych prób", "waitB": "Kolejna próba za %1 s.", "fakeT": "To nie jest komputer, z którym sparowano telefon", "fakeB": "Połączenie przerwano ze względów bezpieczeństwa.", "right": "Prawy przycisk", "back": "Backspace", "noneT": "Nic nie jest odtwarzane", "noneB": "Włącz na komputerze film lub piosenkę, a pojawi się tutaj.", "out": "Zmień wyjście dźwięku", "again": "Uruchom ponownie", "at": "o %1", "keep": "Anuluj", "kept": "Anulowano", "awayT": "%1 jest offline", "awayT0": "Komputer jest offline", "awayB": "Połączenie zostanie nawiązane automatycznie, gdy komputer będzie dostępny.", "nextTry": "Następna próba: %1", "trying": "Trwa próba", "tryNow": "Spróbuj teraz", "netT": "Telefon nie ma internetu", "netT_t": "Tablet nie ma internetu", "netB": "Włącz Wi-Fi albo dane komórkowe. W domu z komputerem połączysz się też bez internetu, przez adres lokalny.", "hubT": "Usługa łącząca nie odpowiada", "hubB": "Może nie działa albo wyczerpała dzisiejszy limit. W domu adres lokalny komputera nadal działa.", "busyT": "Zbyt wiele prób", "busyB": "Poczekaj minutę, potem znowu zadziała.", "farOffT": "Ta wersja nie jest już bezpieczna z zewnątrz", "farOffB": "Zainstaluj na komputerze nową wersję. W domu jego adres lokalny nadal działa.", "directT": "Komputer jest włączony, ale nie udało się połączyć bezpośrednio", "besideT": "Jestem przy komputerze", "besideB": "Połącz się z tą samą siecią Wi-Fi co komputer. Jeśli ta sieć oddziela urządzenia od siebie, włącz hotspot w telefonie i połącz z nim komputer.", "elseT": "Jestem gdzie indziej", "elseB": "Jeśli korzystasz z Wi-Fi, przełącz się na dane komórkowe. Jeśli z danych komórkowych, przełącz się na Wi-Fi.", "lnaB": "Jeśli przeglądarka zapyta, czy ta strona może łączyć się z urządzeniami w Twojej sieci, wybierz Zezwól. Chodzi o Twój komputer.", "homeGo": "Otwórz adres lokalny", "retry": "Spróbuj ponownie", "askT": "Oczekiwanie na zatwierdzenie", "askB": "Zatwierdź prośbę na ekranie komputera %1. Na obu ekranach musi być widoczna ta sama liczba.", "askB0": "Zatwierdź prośbę na komputerze. Na obu ekranach musi być widoczna ta sama liczba.", "askStop": "Anuluj", "usedT": "Zaproszenie wygasło", "usedB": "Zaproszenia można użyć tylko raz. Można utworzyć nowe połączenie lub połączyć się z zapisanym komputerem.", "usedNo": "Zaproszenia można użyć tylko raz. Można utworzyć nowe połączenie.", "refusedT": "Prośba o dostęp odrzucona", "refusedB": "Komputer %1 nie zatwierdził prośby o dostęp. Aby uzyskać dostęp, należy utworzyć nowe połączenie.", "refusedB0": "Prośba o dostęp nie została zatwierdzona. Aby uzyskać dostęp, należy utworzyć nowe połączenie.", "endedT": "Sesja zakończona", "endedB": "Parowanie z komputerem %1 jest nadal ważne. Można połączyć się ponownie bez skanowania kodu QR.", "rejoin": "Połącz ponownie", "pcs": "Zapisane komputery", "pcOn": "Online", "pcOff": "Offline", "pcOffAt": "Offline, ostatnie połączenie: %1", "pcAt": "Ostatnie połączenie: %1", "boxT": "Ta przeglądarka niczego nie zapisuje", "boxB": "Wyjdź z trybu prywatnego i otwórz zaproszenie ponownie.", "netAskT": "Zatwierdź tę sieć na komputerze", "netAskB": "Komputer jest w niej po raz pierwszy. Jego okno Cookimote pyta, czy jej ufasz.", "devB": "Te urządzenia mogą używać komputera z każdego miejsca. Jeśli któreś zginie lub ktoś je ukradnie, usuń je tutaj."}}, "sk": {"name": "Slovenčina", "w": {"hours": "%1 h", "mins": "%1 min", "secs": "%1 s", "more": "Skratky", "wait": "Pripája sa", "off": "Bez pripojenia", "sleepT": "Počítač spí", "shutT": "Počítač je vypnutý", "againT": "Počítač sa reštartuje", "pairT": "Nové pripojenie", "pairB": "V okne Cookimote na počítači zvoľte „Použiť kód“ a zadajte zobrazený kód.", "goBack": "Späť", "code": "Šesťmiestny kód", "codeNo": "Kód je nesprávny alebo jeho platnosť vypršala. Vygenerujte si na počítači nový kód.", "codeFar": "Počítač sa nenašiel. Telefón aj počítač musia byť v rovnakej sieti.", "codeWait": "Príliš veľa nesprávnych pokusov. Skúste to znova o %1 s.", "keyT": "Kľúč pripojenia sa zmenil", "keyB": "Znova naskenujte QR kód na počítači.", "nPhone": "Telefón", "nAndroid": "Telefón s Androidom", "nTablet": "Tablet s Androidom", "goneT": "Spárovanie bolo zrušené", "goneB": "Počítač %1 zrušil oprávnenie tohto zariadenia. Na opätovný prístup môžete požiadať o schválenie na počítači.", "goneNo": "Počítač %1 zrušil oprávnenie tohto zariadenia. Na prístup vytvorte nové pripojenie.", "beg": "Požiadať o prístup", "begLate": "Žiadosť zostala bez odpovede. Znova môžete požiadať o %1.", "oldT": "Verzie k sebe nepasujú", "oldPc": "Aktualizujte Cookimote na počítači.", "oldPhone": "Aktualizujte aplikáciu v telefóne.", "oldPhone_t": "Aktualizujte aplikáciu v tablete.", "nameT": "Ako sa má toto zariadenie volať?", "nameB": "Pod týmto názvom ho uvidíte na počítači.", "waitT": "Priveľa nesprávnych pokusov", "waitB": "Ďalší pokus o %1 s.", "fakeT": "Toto nie je počítač, s ktorým ste spárovaní", "fakeB": "Spojenie bolo z bezpečnostných dôvodov prerušené.", "right": "Pravé tlačidlo", "back": "Backspace", "noneT": "Nič sa neprehráva", "noneB": "Pustite na počítači video alebo skladbu a objaví sa tu.", "out": "Zmeniť zvukový výstup", "again": "Reštartovať", "at": "o %1", "keep": "Zrušiť", "kept": "Zrušené", "awayT": "%1 je offline", "awayT0": "Počítač je offline", "awayB": "Pripojenie prebehne automaticky, hneď ako bude počítač dostupný.", "nextTry": "Ďalší pokus: %1", "trying": "Prebieha pokus", "tryNow": "Skúsiť teraz", "netT": "Telefón nemá internet", "netT_t": "Tablet nemá internet", "netB": "Zapnite Wi-Fi alebo mobilné dáta. Doma sa k počítaču dostanete aj bez internetu, cez miestnu adresu.", "hubT": "Spojovacia služba neodpovedá", "hubB": "Možno má výpadok alebo na dnes vyčerpaný limit. Doma miestna adresa počítača funguje ďalej.", "busyT": "Príliš veľa pokusov", "busyB": "Počkajte minútu, potom to zase pôjde.", "farOffT": "Táto verzia už nie je zvonka bezpečná", "farOffB": "Nainštalujte na počítač novú verziu. Doma ďalej funguje jeho miestna adresa.", "directT": "Počítač je zapnutý, ale priame spojenie sa nenadviazalo", "besideT": "Som pri počítači", "besideB": "Pripojte sa k rovnakej Wi-Fi ako počítač. Ak tá zariadenia od seba oddeľuje, zapnite v telefóne hotspot a pripojte k nemu počítač.", "elseT": "Som inde", "elseB": "Ak ste na Wi-Fi, prejdite na mobilné dáta. Ak máte mobilné dáta, prejdite na Wi-Fi.", "lnaB": "Ak sa prehliadač spýta, či táto stránka smie k zariadeniam vo vašej sieti, zvoľte Povoliť. Ide o váš počítač.", "homeGo": "Otvoriť miestnu adresu", "retry": "Skúsiť znova", "askT": "Čaká sa na schválenie", "askB": "Schváľte žiadosť na obrazovke počítača %1. Na oboch obrazovkách musí byť rovnaké číslo.", "askB0": "Schváľte žiadosť na počítači. Na oboch obrazovkách musí byť rovnaké číslo.", "askStop": "Zrušiť", "usedT": "Platnosť pozvánky vypršala", "usedB": "Pozvánku možno použiť iba raz. Môžete vytvoriť nové pripojenie alebo sa pripojiť k uloženému počítaču.", "usedNo": "Pozvánku možno použiť iba raz. Môžete vytvoriť nové pripojenie.", "refusedT": "Žiadosť o prístup bola zamietnutá", "refusedB": "Počítač %1 žiadosť o prístup neschválil. Na prístup vytvorte nové pripojenie.", "refusedB0": "Žiadosť o prístup nebola schválená. Na prístup vytvorte nové pripojenie.", "endedT": "Relácia bola ukončená", "endedB": "Spárovanie s počítačom %1 je stále platné. Znova sa môžete pripojiť bez skenovania QR kódu.", "rejoin": "Pripojiť znova", "pcs": "Uložené počítače", "pcOn": "Online", "pcOff": "Offline", "pcOffAt": "Offline, posledné pripojenie: %1", "pcAt": "Posledné pripojenie: %1", "boxT": "Tento prehliadač si nič neuloží", "boxB": "Opustite anonymný režim a otvorte pozvánku znova.", "netAskT": "Potvrďte túto sieť na počítači", "netAskB": "Počítač v nej ešte nebol. Jeho okno Cookimote sa pýta, či jej dôverujete.", "devB": "Tieto zariadenia môžu počítač používať odkiaľkoľvek. Ak sa niektoré stratí alebo ho niekto ukradne, odoberte ho tu."}}, "tr": {"name": "Türkçe", "w": {"hours": "%1 sa", "mins": "%1 dk", "secs": "%1 sn", "more": "Kısayollar", "wait": "Bağlanılıyor", "off": "Bağlantı yok", "sleepT": "PC uyuyor", "shutT": "PC kapandı", "againT": "PC yeniden başlıyor", "pairT": "Yeni bağlantı", "pairB": "Bilgisayardaki Cookimote penceresinde \"Kodla bağlan\" seçeneğini kullanın ve görüntülenen kodu girin.", "goBack": "Geri", "code": "6 haneli kod", "codeNo": "Kod hatalı veya süresi dolmuş. Bilgisayardan yeni bir kod alın.", "codeFar": "Bilgisayar bulunamadı. Telefon ve bilgisayar aynı ağda olmalıdır.", "codeWait": "Çok sayıda hatalı deneme yapıldı. %1 saniye sonra yeniden deneyin.", "keyT": "Bağlantı anahtarı değişmiş", "keyB": "PC'deki QR kodu yeniden okut.", "nPhone": "Telefon", "nAndroid": "Android telefon", "nTablet": "Android tablet", "goneT": "Eşleştirme kaldırıldı", "goneB": "%1 bu cihazın yetkisini kaldırdı. Yeniden erişim için bilgisayardan onay isteyebilirsiniz.", "goneNo": "%1 bu cihazın yetkisini kaldırdı. Erişim için yeni bağlantı oluşturun.", "beg": "Erişim iste", "begLate": "İstek yanıtlanmadı. %1 sonra yeniden isteyebilirsiniz.", "oldT": "Sürümler birbirine uymuyor", "oldPc": "PC'deki Cookimote'u güncelle.", "oldPhone": "Telefondaki uygulamayı güncelle.", "oldPhone_t": "Tabletteki uygulamayı güncelle.", "nameT": "Bu cihazın adı ne olsun?", "nameB": "PC'de bu adla görünür.", "waitT": "Çok fazla yanlış deneme", "waitB": "%1 saniye sonra yeniden denenecek.", "fakeT": "Bu, eşleştiğin PC değil", "fakeB": "Bağlantı güvenlik için kesildi.", "right": "Sağ tık", "back": "Sil", "noneT": "Şu an bir şey çalmıyor", "noneB": "PC'de bir video ya da şarkı başlat, burada görünsün.", "out": "Ses çıkışını değiştir", "again": "Yeniden başlat", "at": "%2", "keep": "Vazgeç", "kept": "Vazgeçildi", "awayT": "%1 çevrimdışı", "awayT0": "Bilgisayar çevrimdışı", "awayB": "Bilgisayar ulaşılabilir olduğunda otomatik olarak bağlanılır.", "nextTry": "Sonraki deneme: %1", "trying": "Deneniyor", "tryNow": "Şimdi dene", "netT": "Bu telefonun interneti yok", "netT_t": "Bu tabletin interneti yok", "netB": "Wi-Fi'ı ya da mobil veriyi aç. Evdeysen PC'ye internet olmadan yerel adresinden de ulaşabilirsin.", "hubT": "Bağlantı hizmeti yanıt vermiyor", "hubB": "Çalışmıyor ya da bugünkü sınırı dolmuş olabilir. Evdeysen PC'nin yerel adresi yine çalışır.", "busyT": "Çok fazla deneme", "busyB": "Bir dakika bekle, sonra yeniden çalışır.", "farOffT": "Bu sürüm dışarıdan bağlantı için artık güvenli değil", "farOffB": "PC'ye yeni sürümü kur. Evdeyken yerel adresi yine çalışır.", "directT": "PC açık ama doğrudan bağlantı kurulamadı", "besideT": "PC'nin yanındayım", "besideB": "PC ile aynı Wi-Fi'a bağlan. Wi-Fi cihazları birbirine göstermiyorsa telefonun hotspot'unu aç, PC'yi ona bağla.", "elseT": "Uzaktayım", "elseB": "Wi-Fi'daysan mobil veriye, mobil verideysen Wi-Fi'a geç.", "lnaB": "Tarayıcı bu sayfanın ağındaki cihazlara ulaşmasına izin sorarsa İzin ver'i seç. Kastettiği cihaz senin PC'n.", "homeGo": "Yerel adresi aç", "retry": "Yeniden dene", "askT": "Onay bekleniyor", "askB": "%1 ekranındaki isteği onaylayın. İki ekranda da aynı sayı görüntülenmelidir.", "askB0": "Bilgisayar ekranındaki isteği onaylayın. İki ekranda da aynı sayı görüntülenmelidir.", "askStop": "İptal", "usedT": "Davetin süresi doldu", "usedB": "Davetler tek kullanımlıktır. Yeni bağlantı oluşturabilir veya kayıtlı bir bilgisayara bağlanabilirsiniz.", "usedNo": "Davetler tek kullanımlıktır. Yeni bağlantı oluşturabilirsiniz.", "refusedT": "Erişim isteği reddedildi", "refusedB": "%1 erişim isteğini onaylamadı. Erişim için yeni bağlantı oluşturun.", "refusedB0": "Erişim isteği onaylanmadı. Erişim için yeni bağlantı oluşturun.", "endedT": "Oturum sonlandırıldı", "endedB": "%1 ile eşleştirmeniz geçerli. QR kodu taramadan yeniden bağlanabilirsiniz.", "rejoin": "Yeniden bağlan", "pcs": "Kayıtlı bilgisayarlar", "pcOn": "Çevrimiçi", "pcOff": "Çevrimdışı", "pcOffAt": "Çevrimdışı, son bağlantı: %1", "pcAt": "Son bağlantı: %1", "boxT": "Bu tarayıcı hiçbir şey saklamıyor", "boxB": "Gizli sekmeden çık, sonra daveti yeniden aç.", "netAskT": "PC'de bu ağı onayla", "netAskB": "PC bu ağı ilk kez kullanıyor. Cookimote penceresi bu ağa güvenip güvenmediğini soruyor.", "devB": "Bu cihazlar PC'yi her yerden kullanabilir. Biri kaybolur ya da çalınırsa buradan sil."}}};      // { tr: { name: 'Türkçe', w: { key: text, … } }, … }
let LANG = 'en';
/* Some texts are different on a tablet: those have a second one with "_t" behind the key. */
let onTablet = false;
/* Text in the current language. %1, %2 … are filled in. */
function t(k, ...a) {
  const all = (LANGS[LANG] || LANGS.en).w, w = (onTablet && all[k + '_t']) || all[k];
  return w === undefined ? k : filled(w, a);
}
const filled = (w, a) => w.replace(/Wi-Fi/g, 'Wi-\u2060Fi').replace(/%(\d)/g, (_, i) => a[i - 1] ?? '');      // no line may end in the middle of Wi-Fi
/* The same for words that belong to somebody else, a theme for example: { key: { en: text, … }, … } */
const sayer = words => (k, ...a) => filled(words[k][LANG] || words[k].en, a);
/* "25 min", "2 h", "1 h 25 min". A line may end between the two, but not between a number and its unit. */
const duration = m => [m >= 60 && t('hours', Math.floor(m / 60)), (m % 60 || m < 60) && t('mins', m % 60)].filter(Boolean).map(x => x.replace(' ', '\u00a0')).join(' ');
/* The same out of milliseconds, down to seconds near the end. */
const span = ms => ms >= 90000 ? duration(Math.round(ms / 60000)) : t('secs', Math.max(0, Math.ceil(ms / 1000)));
/* "40%", "%40", "40 %" and "1.5", "1,5": every language writes numbers its own way. */
const FMT = {}, fmt = o => FMT[LANG + o] || (FMT[LANG + o] = new Intl.NumberFormat(LANG, JSON.parse(o)));
const pct = v => fmt('{"style":"percent"}').format(v / 100), dec = v => fmt('{"maximumFractionDigits":2}').format(v), dec1 = v => fmt('{"minimumFractionDigits":1,"maximumFractionDigits":1}').format(v);
/* A text around a time of day. %1 is the time, %2 the time together with what has to change along with it: the Turkish ending
   ("23:41'de", "22:10'da") follows how the last number is read aloud, Czech and Spanish have two forms of "at". */
const SAID = {
  tr: (c, h, m) => { const n = m || h, ONE = ['', 'de', 'de', 'te', 'te', 'te', 'da', 'de', 'de', 'da'], TEN = ['', 'da', 'de', 'da', 'ta', 'de']; return c + "'" + (n === 0 ? 'da' : n % 10 ? ONE[n % 10] : TEN[n / 10 | 0]); },
  cs: (c, h) => (/^([234]|1[234]|2\d)$/.test(h) ? 've' : 'v') + '\u00a0' + c,
  es: (c, h) => (h === 1 ? 'a la' : 'a las') + '\u00a0' + c,
};
const when = (k, d) => { const c = d.toTimeString().slice(0, 5); return t(k, c, SAID[LANG] ? SAID[LANG](c, d.getHours(), d.getMinutes()) : c); };
/* "now", "5 minutes ago", "yesterday", "3 weeks ago", as the language puts it */
const RTF = {};
function ago(ms) {
  const f = RTF[LANG] || (RTF[LANG] = new Intl.RelativeTimeFormat(LANG, { numeric: 'auto' })), s = Math.max(0, (Date.now() - ms) / 1000), day = d => new Date(d).setHours(0, 0, 0, 0), days = Math.round((day(Date.now()) - day(ms)) / 864e5);
  return s < 60 ? f.format(0, 'second') : s < 3600 ? f.format(-Math.floor(s / 60), 'minute') : days < 1 || s < 21600 ? f.format(-Math.floor(s / 3600), 'hour') : days < 7 ? f.format(-days, 'day') : days < 31 ? f.format(-Math.floor(days / 7), 'week') : days < 365 ? f.format(-Math.floor(days / 30.5), 'month') : f.format(-Math.floor(days / 365), 'year');
}
/* ---- the screen while there is no connection ----
   There is one, and two places where it is seen: the page that comes from the PC, and the little page on the internet as long as that one is not here (door/). Both show it with this file,
   off.html and off.css. It says what is the matter, leads to every PC that this phone knows and to a new connection. Nobody is ever left without a button.
   What can be done depends on where it stands. `off.at` is told by whoever uses it, and what is missing there is left out:
     name()           what the PC is called, "" if nobody knows yet
     pcs()            all that this phone knows, the one that was used last first: [{ id, name, used, gone, me }]
     look(id)         promises whether one of them is there: true, false, or null if that cannot be found out
     home()           the PC's address at home
     turn(why, more)  shows another reason. Goes through whoever uses this, as there is more on the page than this screen
     rest()           nothing may try to connect by itself now: somebody types, or waits for an answer
     again()          tries to connect now
     to(id)           connects to another PC
     meet(digits)     promises to connect to the PC that shows these, or fails with { why, s }
     beg(tell)        asks the PC to let this phone in again, gives what takes that back. tell.wait(digits), tell.yes(), tell.no(why, ms)
     sized()          it has another size now
     alone            there is nothing else on the page. steady: it tries all the time. aside: a word of advice for a PC that is not there */
const off = (() => {
  /* title, text, and what can be done, in the order in which it stands there. What comes first is the main thing. */
  const WHY = {
    wait: ['wait', '', ''], late: ['wait', '', 'pcs new'], asks: ['askT', 'askB', 'stop'], pair: ['pairT', 'pairB', ''],
    away: ['awayT', 'awayB', 'again:tryNow home pcs new'], ended: ['endedT', 'endedB', 'again:rejoin pcs new'], used: ['usedT', 'usedB', 'new pcs'],
    gone: ['goneT', 'goneB', 'beg new pcs'], refused: ['refusedT', 'refusedB', 'new pcs'],
    net: ['netT', 'netB', 'again home'], hub: ['hubT', 'hubB', 'again home'], busy: ['busyT', 'busyB', 'again home'], faroff: ['farOffT', 'farOffB', 'again home pcs new'],
    direct: ['directT', '', 'tips again home pcs new'], oldPc: ['oldT', 'oldPc', 'again pcs new'], oldPhone: ['oldT', 'oldPhone', 'again pcs new'], fake: ['fakeT', 'fakeB', 'again pcs new'],
    key: ['keyT', 'keyB', 'new'], ask: ['netAskT', 'netAskB', 'again'], blocked: ['waitT', '', 'again'], box: ['boxT', 'boxB', 'again'],
  }, SLEEPS = { sleep: 'sleepT', shut: 'shutT', again: 'againT' };
  let is = '', more = {}, was = '', drawn = '', seen = {}, rows = [], tries = 0, next = 0, clock = 0, slow = 0, busy = 0, empty = 0, bad = false;
  const me = { at: {}, get why() { return is; }, get more() { return more; }, get tries() { return tries; } }, note = s => { $('lostw').textContent = s; $('lostw').hidden = !s; };
  /* With the name of the PC. As long as nobody knows that, some texts have another form. */
  const named = k => { const n = me.at.name ? me.at.name() : ''; return !n && t(k + '0') !== k + '0' ? t(k + '0') : t(k, n || 'PC'); };
  const button = (k, label, look) => `<button class="btn${look}" data-do="${k}">${esc(t(label))}</button>`, tip = k => `<div class="tip"><b>${esc(t(k + 'T'))}</b><span>${esc(t(k + 'B'))}</span></div>`;

  /* ---- the PCs that this phone knows. Whether they are there is asked once for each, when the screen opens: every such question costs somebody a call ---- */
  const told = p => { const on = seen[p.id], at = p.used ? ago(p.used) : ''; return p.gone ? t('goneT') : on ? t('pcOn') : on === false ? at ? t('pcOffAt', at) : t('pcOff') : at ? t('pcAt', at) : ''; };
  const row = (p, i) => `<button class="dev${seen[p.id] === false ? ' no' : ''}" data-do="to" data-n="${i}"><i class="dk">${icon('pc', 21)}</i><span class="dn"><b>${esc(p.name || 'PC')}</b><span>${esc(told(p))}</span></span>${icon('right', 18)}</button>`;
  function look() {
    for (const p of rows.slice(0, 8)) if (!(p.id in seen)) { seen[p.id] = null; me.at.look(p.id).then(v => { seen[p.id] = v; const i = rows.findIndex(q => q.id === p.id), e = $('losto').querySelector(`.dev[data-n="${i}"]`); if (!e) return; e.classList.toggle('no', v === false); e.querySelector('.dn span').textContent = told(rows[i]); drawn = ''; }, () => {}); }
  }

  /* ---- all of it ---- */
  function show(why, m = {}) {
    clearTimeout(slow); if (why !== is) note(''); const sleeps = SLEEPS[why]; is = why; more = m; let [title, text, does] = WHY[sleeps ? 'away' : why] || WHY.away; does = does.split(' ').filter(Boolean); const goesOn = why === 'away' || !!sleeps;
    rows = does.includes('pcs') && me.at.pcs ? me.at.pcs().filter(p => why === 'used' || !p.me) : []; const can = { beg: !!me.at.beg, home: !!(me.at.home && me.at.home()), pcs: rows.length > 0, new: !!me.at.meet };
    if (why === 'used' && !rows.length) text = 'usedNo'; if (why === 'gone' && !can.beg) text = 'goneNo';
    $('app').classList.toggle('out', why !== 'wait' || !!me.at.alone); $('lost').dataset.why = why; delete $('lost').dataset.hint;
    const calm = ['wait', 'late', 'asks', 'pair'].includes(why); if ($('lostc').dataset.c !== (calm ? 'ckl' : 'ckm')) $('lostc').innerHTML = cookie($('lostc').dataset.c = calm ? 'ckl' : 'ckm', 98);
    const say = (id, s) => { if ($(id).textContent !== s) $(id).textContent = s; }; say('lostt', named(title)); say('lostb', (sleeps ? t(sleeps) + '. ' : '') + (m.text || (text ? named(text) : ['wait', 'late'].includes(why) && me.at.name ? me.at.name() : '')));
    $('lostn').hidden = !m.n; $('lostn').innerHTML = m.n ? `<b aria-hidden="true">${esc(m.n)}</b><span class="hear">${esc([...m.n].join(' '))}</span>` : ''; if (m.note) note(m.note()); else if (goesOn && me.at.steady) note(t('trying'));
    const list = does.map(d => d.split(':')).filter(([d]) => can[d] !== false); if (!list.length && (!calm || why === 'late')) list.push(['again']);
    const html = list.map(([d, label], i) => {
      const main = d !== 'stop' && i === list.findIndex(x => x[0] !== 'tips') ? ' main' : '';
      return d === 'tips' ? tip('beside') + tip('else') : d === 'home' ? `<a class="btn" href="${esc(me.at.home())}">${esc(t('homeGo'))}</a>` : d === 'pcs' ? `<h2>${esc(t('pcs'))}</h2>` + rows.map(row).join('')
        : button(d, { again: label || 'retry', beg: 'beg', new: 'pairT', stop: 'askStop' }[d], main || (d === 'new' && i === list.length - 1 ? ' ghost' : ''));
    }).join('') + (why === 'pair' && m.back ? button('back', 'goBack', ' ghost') : '') + (goesOn && me.at.aside ? `<div class="tip"><span>${esc(t(me.at.aside))}</span></div>` : '');
    if (html !== drawn) { drawn = html; $('losto').innerHTML = html; $$('[data-do]', $('losto')).forEach(e => { e.onclick = () => DO[e.dataset.do](e.dataset.n); }); }
    const field = why === 'pair'; if ($('codef').hidden === field) { $('codef').hidden = !field; $('code').value = ''; fault(''); } if (field && m.fault) fault(t(m.fault));
    if (rows.length) look(); if (why === 'wait') slow = setTimeout(() => me.at.turn('late', m), 4000); if (me.at.sized) me.at.sized();
  }
  const DO = {
    again() { note(t('trying')); me.at.again(); }, to(i) { me.at.to(rows[i].id); }, stop() { more.stop(); },
    /* The keyboard only comes for somebody who has just tapped, so the field is there at once. */
    new() { was = is; me.at.rest(); me.at.turn('pair', { back: true }); $('code').focus({ preventScroll: true }); },
    back() { busy++; if (more.back.call) return more.back(); me.at.turn(was); if (/^(late|away|sleep|shut|again|net|hub|busy|direct|faroff|ask)$/.test(was)) me.at.again(); },
    beg() {
      me.at.rest(); me.at.turn('wait'); let over = false; const end = f => (...a) => { if (!over) { over = true; f(...a); } }, stop = end(() => { back_(); me.at.turn('gone'); });
      const back_ = me.at.beg({ wait: n => { if (!over) me.at.turn('asks', { n, stop }); }, yes: end(() => { me.at.turn('wait'); me.at.again(); }),
        no: end((why, ms) => { if (why === 'old') { was = 'gone'; me.at.turn('pair', { back: true }); } else if (why === 'late') me.at.turn('gone', { note: () => t('begLate', span(Math.max(1000, ms || 0))) }); else me.at.turn(why); }) });
    },
  };

  /* ---- the next attempt comes by itself. From afar each one costs somebody a call, so they come less and less often, until something changes or somebody asks for one. The first
     one comes soon: a network that has just come back often needs a moment. That there is no direct way does not change by itself, only with the network, and then nobody waits ---- */
  function later(go) {
    clearTimeout(clock); next = Date.now() + (is === 'direct' ? 30 : [1.2, 4, 8, 15, 30][tries++] || 60) * 1000;
    const step = () => { const ms = next - Date.now(), shows = is === 'away' || is in SLEEPS; if (ms <= 0) { if (shows) note(t('trying')); if (!document.hidden) go(); return; } if (shows) note(t('nextTry', t('secs', Math.ceil(ms / 1000)))); clock = setTimeout(step, ms % 1000 || 1000); }; step();
  }

  /* ---- the six digits. With the last one it tries by itself ---- */
  const fault = (s, calm, quiet) => { const e = $('codee'); bad = false; e.textContent = s; e.classList.toggle('calm', !!calm); if (!quiet) $('losth').textContent = calm ? '' : s; };
  async function enter(d) {
    const mine = ++busy, over = () => mine !== busy || is !== 'pair', f = $('code'); f.blur(); f.readOnly = true; fault(t('trying'), true); let e = null;
    try { await me.at.meet(d); } catch (x) { e = x || {}; }
    if (mine === busy) f.readOnly = false; if (!e || over()) return;
    // Nobody is there who shows this code. Most likely it is a slip or too old. If the next one leads nowhere either, the PC cannot be found this way: it has no internet, or an older version.
    empty = e.why === 'empty' ? empty + 1 : 0; if (e.why !== 'wait') { fault(t({ far: 'codeFar', net: 'netT', hub: 'hubT', busy: 'busyT' }[e.why] || (empty > 1 ? 'codeFar' : 'codeNo'))); bad = true; return; }
    // Nobody has looked at these digits yet. So once the time is over they are tried by themselves.
    const end = Date.now() + e.s * 1000, step = first => { if (over() || f.value.replace(/\D/g, '') !== d) return; const s = Math.ceil((end - Date.now()) / 1000); if (s <= 0) return enter(d); fault(t('codeWait', s), false, !first); setTimeout(step, 1000); }; step(true);
  }
  $('code').addEventListener('input', e => { const f = e.target, d = f.value.replace(/\D/g, '').slice(0, 6); f.value = d.length > 3 ? d.slice(0, 3) + ' ' + d.slice(3) : d; fault(''); if (d.length === 6) enter(d); });
  $('code').addEventListener('focus', e => { if (bad) e.target.value = ''; });      // what was wrong is gone as soon as somebody touches the field
  $('codef').addEventListener('submit', e => { e.preventDefault(); const d = $('code').value.replace(/\D/g, ''); if (d.length === 6 && !$('code').readOnly) enter(d); });

  return Object.assign(me, {
    show, later, note,
    /* What the browser may be asking right now, which nobody understands without a word about it. */
    hint(k) { if (is !== 'wait' && is !== 'late') return; $('lostb').textContent = t(k); $('lost').dataset.hint = k; },
    /* Somebody asked for the next attempt, or something has changed: no more waiting. */
    soon() { tries = 0; clearTimeout(clock); }, stop() { clearTimeout(clock); clearTimeout(slow); busy++; rows = []; },
    /* It gives way. With `on` there is a connection, and the next time everything is asked anew. */
    hide(on) { clearTimeout(slow); is = drawn = ''; more = {}; $('app').classList.remove('out'); note(''); if (on) { clearTimeout(clock); tries = 0; seen = {}; } },
  });
})();
/* ---- the way to a PC over the internet, and past its web server at home ----
   First a letter goes to the PC through the introduction service. It is sealed (seal.js) and says how this phone can be reached. The PC answers in the
   same manner, the two look for each other, and from then on everything goes directly from one to the other, encrypted from end to end.
   What a way has to be able to do says web/way.js: the page that comes from the PC does not notice which one it has. See docs/remote.md. */
const SIGNAL = 'wss://cookimote-signal.pages.dev', STUN = ["stun:stun.cloudflare.com:3478", "stun:stun.l.google.com:19302"], SPEAKS_DOOR = 1, PIECE = 16000;
const b64 = b => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64 = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const later = (ms, v) => new Promise(r => setTimeout(r, ms, v));
/* What a letter is about: it only opens for that. And the four digits that the window on the PC and this phone both show for a letter in which somebody asks to be let in. */
const aboutOf = (p, slot) => what => ({ info: letters.raw('cookimote remote 1'), aad: letters.raw([what, p.hub, slot].join('\n')) });
const digitsOf = async l => String(new DataView(await crypto.subtle.digest('SHA-256', l)).getUint32(0) % 10000).padStart(4, '0');
const lineTo = (hub, slot) => new WebSocket(`${SIGNAL}/1/${hub}/${slot}`), slotOf = p => p.slot || p.ticket.slot;

/* Whether it is this phone that has no internet, or the introduction service that does not answer. */
const missing = async () => navigator.onLine && await Promise.race([fetch('manifest.webmanifest?' + Date.now(), { cache: 'no-store' }).then(r => r.ok, () => false), later(4000, false)]) ? 'hub' : 'net';
/* Whether a PC is there. If it is not, the introduction service says so at once, and otherwise nothing. Nobody is woken for this, but it costs a call. */
const there = p => new Promise(ok => {
  const w = lineTo(p.hub, slotOf(p)), end = v => { w.onopen = w.onmessage = w.onerror = w.onclose = null; clearTimeout(k); w.close(); ok(v); }; let k = setTimeout(end, 6000, null);
  w.onopen = () => { clearTimeout(k); k = setTimeout(end, 900, true); }; w.onmessage = e => end(JSON.parse(e.data).t === 'away' ? false : null); w.onerror = w.onclose = () => end(null);
});
/* Asks a PC that has taken this phone off its list to let it in again. Only the letter with the key it knows us by can do that. on: wait(digits) while the window there asks, yes(), and
   no(why, ms): refused, late if nobody answered or it is too soon to ask again (in ms), old if it does not know of this, or what is in the way. What comes back takes the question back. */
function plead(p, keep, on) {
  let line = null, n = 0, over = false, limit = 0; const slot = p.slot, about = aboutOf(p, slot), quit = () => { over = true; clearTimeout(limit); if (line) { line.onclose = line.onerror = line.onmessage = null; line.close(); } };
  const end = (k, ...a) => { if (!over) { quit(); on[k](...a); } }, soon = ms => { clearTimeout(limit); limit = setTimeout(end, ms, 'no', 'away'); }, seal = async (what, o) => JSON.stringify({ t: 'letter', m: b64(await letters.seal(p.me, p.pc, about(what), letters.raw(JSON.stringify(o)))) });
  (async () => {
    const open = new Promise((ok, no) => { line = lineTo(p.hub, slot); line.onopen = ok; line.onerror = line.onclose = no; }); soon(12000); try { await open; } catch (e) { return end('no', await missing()); }
    n = p.n = Math.max(Date.now(), (p.n || 0) + 1); await keep(); const m = await seal('offer', { v: SPEAKS_DOOR, min: 1, n, beg: true }), digits = await digitsOf(unb64(JSON.parse(m).m)); if (over) return;
    line.onmessage = async e => {
      const v = JSON.parse(e.data); if (v.t !== 'letter') return end('no', { away: 'away', busy: 'busy' }[v.t] || 'hub');
      let a; try { a = JSON.parse(new TextDecoder().decode(await letters.open(p.me, p.pc, about('answer ' + n), unb64(v.m)))); } catch (x) { return; } if (over) return;
      if (a.yes) end('yes'); else if (a.no) end('no', { gone: 'old', used: 'late' }[a.no] || a.no, a.ms); else if (a.wait) { soon(330000); on.wait(digits); }      // the window on the PC does not wait for a phone that sleeps
    };
    line.onclose = async () => end('no', await missing()); line.onerror = null; soon(9000); line.send(m);
  })().catch(() => end('no', 'hub'));
  return async () => { if (over) return; over = true; try { line.send(await seal('more', { n, stop: true })); } catch (e) {} setTimeout(quit, 300); };
}

/* One attempt to reach a PC. `p` is what is kept about it, see door.js. `on` hears: wait(digits) while the window on the PC asks, up(answer) once the
   channels stand, text(string), frame(buffer), hint(key) if the browser may be asking something, and over(why, more) exactly once, when it failed or came to its end. */
function call(p, keep, on) {
  let done = false, up = false, line = null, rtc = null, half = [], long = '', digits = '', limit = 0; const asks = new Map(); let number = 0;
  /* How long something may take. Only the time counts in which the page was awake: a phone that is locked, or lays a menu of its own over the page, lets it stand still. */
  const soon = (ms, why) => { clearTimeout(limit); const step = () => { if (ms <= 0) return over(why); const d = Math.min(ms, 500); ms -= d; limit = setTimeout(step, d); }; step(); };
  const talk = {}, joining = !p.slot, slot = joining ? p.ticket.slot : p.slot, about = aboutOf(p, slot);
  const seal = async (what, o, more) => { const l = await letters.seal(p.me, p.pc, { ...about(what), ...more }, letters.raw(JSON.stringify(o))); return joining ? letters.join(p.me.p, l) : l; };
  const post = l => { if (line && line.readyState === 1) line.send(JSON.stringify({ t: 'letter', m: b64(l) })); };

  const dead = async () => { if (!done) over(await missing()); };
  function heard(a) {
    if (a.no) return over(a.no, a.who);
    if (a.wait) { clearTimeout(limit); limit = setTimeout(() => over('used'), 330000); return on.wait(digits); }      // the window on the PC does not wait for a phone that sleeps
    for (const c of a.also || []) rtc.addIceCandidate({ candidate: c, sdpMid: '0', sdpMLineIndex: 0 }).catch(() => {});
    if (!a.sdp) return;
    talk.answer = a; soon(15000, 'direct');
    // Chrome may ask whether this page can reach devices at home, and until somebody answers nothing happens there.
    setTimeout(async () => { if (up || done || !navigator.permissions) return; const s = await navigator.permissions.query({ name: 'local-network' }).catch(() => null); if (s && s.state !== 'granted' && !up && !done) on.hint('lnaB'); }, 2000);
    rtc.setRemoteDescription({ type: 'answer', sdp: a.sdp }).catch(() => over('direct'));
  }
  async function go() {
    rtc = new RTCPeerConnection({ iceServers: STUN.length ? [{ urls: STUN }] : [] });
    const ch = ['talk', 'screen', 'asks'].map(n => { const c = rtc.createDataChannel(n); c.binaryType = 'arraybuffer'; return c; }); [talk.c, , talk.asks] = ch; let open = 0, n = 0, sent = false;
    for (const c of ch) { c.onopen = () => { if (++open === 3 && !done) { up = true; clearTimeout(limit); line.onclose = null; line.close(); on.up(talk.answer); } }; c.onclose = () => over('lost'); }
    ch[0].onmessage = e => { const c = e.data[0]; if (c !== '\u0001' && c !== '\u0002') return on.text(e.data); long += e.data.slice(1); if (c === '\u0002') { const l = long; long = ''; on.text(l); } };
    ch[1].onmessage = e => { const b = new Uint8Array(e.data); half.push(b.subarray(1)); if (b[0]) { const f = letters.join(...half); half = []; on.frame(f.buffer); } };
    ch[2].onmessage = e => answered(new Uint8Array(e.data));
    // A moment without an answer may pass. If it does not, a new connection is there sooner than the old one comes back.
    rtc.oniceconnectionstatechange = () => { const s = rtc.iceConnectionState; if (s === 'failed') over(up ? 'lost' : 'direct'); else if (s === 'disconnected' && up) setTimeout(() => { if (!done && rtc.iceConnectionState === s) over('lost'); }, 900); };
    // What finds the way home comes at once, what others see of us a moment later. Whatever is still missing then goes after the letter.
    const gathered = new Promise(r => { rtc.onicecandidate = async e => {
      const c = e.candidate && e.candidate.candidate; if (!e.candidate) r(); else if (/ srflx /.test(c)) setTimeout(r, 120);
      if (c && sent && !up) post(await seal('more', { n, also: [c] }));
    }; });
    await rtc.setLocalDescription(await rtc.createOffer());
    const there = new Promise((ok, no) => { line = lineTo(p.hub, slot); line.onopen = ok; line.onerror = line.onclose = no; });
    soon(12000, 'hub'); try { await there; } catch (e) { return dead(); }
    let read = Promise.resolve();
    line.onmessage = e => { const v = JSON.parse(e.data); if (v.t !== 'letter') return over({ away: 'away', busy: 'busy' }[v.t] || 'hub');
      // One after the other, as they were sent. One that does not open is not from our PC, and nothing follows from it.
      read = read.then(async () => { let a; try { a = JSON.parse(new TextDecoder().decode(await letters.open(p.me, p.pc, about('answer ' + n), unb64(v.m)))); } catch (x) { return; } if (!done && !up) heard(a); }); };
    line.onclose = () => { if (!talk.answer) dead(); }; line.onerror = null;
    await Promise.race([gathered, later(1100)]); if (done) return;
    n = p.n = Math.max(Date.now(), (p.n || 0) + 1); await keep();
    const o = { v: SPEAKS_DOOR, min: 1, n, sdp: rtc.localDescription.sdp, ...(joining ? p.says : {}) }, l = await seal(joining ? 'join' : 'offer', o, joining ? { psk: p.ticket.psk, id: letters.raw('invitation') } : {});
    digits = joining ? await digitsOf(l) : ''; if (done) return;
    // A PC that does not know us says nothing at all. So silence means the same as "nobody there".
    soon(9000, 'away'); post(l); sent = true;
  }

  /* ---- requests: a number, what this piece is, and the piece ---- */
  const put = (id, kind, b) => { const o = new Uint8Array(5 + b.length); new DataView(o.buffer).setUint32(0, id); o[4] = kind; o.set(b, 5); talk.asks.send(o); };
  function answered(b) {
    const id = new DataView(b.buffer).getUint32(0), a = asks.get(id), d = b.subarray(5); if (!a) return;
    if (b[4] === 3) { a.got = +new TextDecoder().decode(d); a.pace(); if (a.more) a.more(); return; }
    if (b[4] === 0) a.head = JSON.parse(new TextDecoder().decode(d)); else { a.parts.push(d); a.have += d.length; }
    if (a.head && a.have >= a.head.size) { asks.delete(id); a.over = true; if (a.more) a.more(); const body = letters.join(...a.parts); if (a.head.code === 200) a.ok({ kind: a.head.kind, body }); else { let why = a.head.code; try { why = JSON.parse(new TextDecoder().decode(body)).why || why; } catch (e) {} a.no({ why: a.head.code === 507 ? 'full' : why }); } }
  }
  /* The answer to a path, as { kind, body }. With `blob` something is handed in: never more than the PC has written down, plus as much as the network carries
     without a queue. For behind such a queue the finger on the touchpad would have to wait as well. */
  function ask(path, blob, how) {
    return new Promise((ok, no) => {
      if (!up || done) return no({ why: 'failed' });
      const id = ++number, a = { ok, no, parts: [], have: 0, got: 0, room: 1 << 16, marks: [], quick: 1e9, cut: 0, pace() {
        const t = performance.now(); let ms = 0; while (a.marks.length && a.marks[0][0] <= a.got) ms = t - a.marks.shift()[1];
        if (!ms) return; a.quick = Math.min(a.quick, ms);
        if (ms < a.quick + 40) a.room = Math.min(1 << 20, a.room + PIECE); else if (t - a.cut > ms) { a.cut = t; a.room = Math.max(2 * PIECE, a.room * .8); }
      } }; asks.set(id, a); put(id, 0, letters.raw(JSON.stringify({ p: path, ...(blob && { size: blob.size }) })));
      if (blob) (async () => {
        for (let at = 0; at < blob.size && !a.over && !done;) {
          const part = new Uint8Array(await blob.slice(at, at + (1 << 18)).arrayBuffer());
          for (let i = 0; i < part.length && !a.over && !done; i += PIECE) {
            while (!a.over && !done && (at + i - a.got > a.room || talk.asks.bufferedAmount > 1 << 18)) { if (how) how(a.got / blob.size); await Promise.race([new Promise(r => { a.more = r; }), later(100)]); }
            if (!a.over && !done) { put(id, 1, part.subarray(i, i + PIECE)); a.marks.push([Math.min(at + i + PIECE, blob.size), performance.now()]); }
          }
          at += part.length;
        }
      })().catch(() => { asks.delete(id); if (!done) put(id, 2, new Uint8Array(0)); no({ why: 'failed' }); });
    });
  }
  const quit = () => { done = true; clearTimeout(limit); if (line) { line.onclose = line.onerror = line.onmessage = null; line.close(); } if (rtc) rtc.close(); for (const a of asks.values()) a.no({ why: 'failed' }); asks.clear(); };
  const over = (why, more) => { if (!done) { quit(); on.over(why, more); } };
  go().catch(() => over('direct'));
  return { ask, close: quit, send: m => { if (up && !done) talk.c.send(m); } };
}

/* The address of the PC at home, for when something on the internet is missing. Not every Android knows what to do with a name there, so it gets the number. */
function atHome(p) {
  const l = p.addr || [], a = /iPhone|iPad|Mac/.test(navigator.platform) ? l[0] : l.find(x => /^http:\/\/\d/.test(x)) || l[0];
  return p.home && a ? a + '/#k=' + p.home : '';
}

/* The way itself, for the page that comes from the PC. `page(v)` sees to it that the one that belongs to the version on the PC is here, and says whether this one here
   can stay. The first attempt may be made before there is any: `lend` then hands the connection over, with everything that has been said meanwhile. */
function wayTo(p, { keep, lose, ask: wait, page, ...more }) {
  let link = null, tell = null, spare = false, said = [], hello = null, moved = null, shown = null; const urls = [];
  const url = r => { const u = URL.createObjectURL(new Blob([r.body], { type: r.kind })); urls.push(u); if (urls.length > 12) URL.revokeObjectURL(urls.shift()); return u; };
  const start = () => {
    let fresh = false, seen = false;
    const mine = link = call(p, keep, {
      wait, hint(k) { if (tell && tell.hint) tell.hint(k); },
      up(a) { if (a.slot) { p.slot = a.slot; if (p.ticket) p.by = p.ticket.slot; delete p.ticket; delete p.made; delete p.says; fresh = !!a.new; keep(); } },
      text(m) {
        if (!seen) {
          const v = JSON.parse(m); if (v.t !== 'ok') { if (v.t === 'no') { if (v.why === 'gone') lose(); end(v.why); } return; }
          seen = true; p.name = v.pc; p.used = Date.now(); p.addr = v.addr; delete p.gone;
          // What went wrong before there was a page that could say it.
          if (p.trouble) mine.send(JSON.stringify({ t: 'oops', l: p.trouble.map(([at, why]) => [Math.round((Date.now() - at) / 1000), 'the first page: ' + why]) })); delete p.trouble; keep(); if (!p.home) mine.send('{"t":"home"}');
          page(v, path => mine.ask(path).then(r => r.body)).then(stays => { if (!stays || link !== mine) return; hello = { v, fresh }; if (tell) { const l = said; said = []; tell.ready(v, fresh); for (const x of l) if (tell) tell.text(x); else said.push(x); } }, () => end('away')); return;
        }
        if (m[0] === '{') { const v = JSON.parse(m); if (v.t === 'home') { p.home = v.k; keep(); return; } if (v.t === 'move') { if (moved) moved(v.i); return; } if (v.t === 'no' && v.why === 'gone') lose(); }
        if (tell && hello) tell.text(m); else said.push(m);
      },
      frame(b) { if (tell) tell.frame(b); },
      over(why, more) { if (why === 'gone') lose(); end(why, more); },
    });
  };
  const end = (why, more) => { const s = tell; been(); if (link) link.close(); link = hello = null; said = []; spare = false; if (s) { if (why === 'lost') s.lost(); else s.refused(why, more); } };
  const been = () => { if (hello) { p.used = Date.now(); keep(); } };      // the last time it was there
  const far = path => link ? link.ask(path) : Promise.reject({ why: 'failed' });
  return {
    home: false, lend() { spare = true; tell = null; },
    open(t) { if (spare && link) { spare = false; tell = t; if (hello) { const { v, fresh } = hello, l = said; said = []; queueMicrotask(() => { t.ready(v, fresh); l.forEach(m => t.text(m)); }); } return; } this.close(); tell = t; start(); },
    close() { if (spare) return; tell = null; been(); if (link) link.close(); link = hello = null; said = []; },
    send(m) { if (link) link.send(m); },
    paired: () => true, code() {},
    src: path => far(path).then(url),
    /* Files of the themes stay here for as long as the PC has this version. */
    async keep(path) {
      const at = '/keep/' + hello.v.build + path, box = await caches.open('cookimote-themes').catch(() => null); let r = box && await box.match(at);
      if (!r) { const a = await far(path); r = new Response(a.body, { headers: { 'Content-Type': a.kind } }); if (box) { for (const k of await box.keys()) if (!k.url.includes('/keep/' + hello.v.build + '/')) box.delete(k); box.put(at, r.clone()); } }
      return URL.createObjectURL(await r.blob());
    },
    get: path => far(path).then(r => r.body.buffer),
    post: (path, body) => link ? link.ask(path, new Blob([body])).then(() => {}) : Promise.reject({ why: 'failed' }),
    put: (file, name, how) => link ? link.ask('/up?n=' + encodeURIComponent(name), file, how).then(r => JSON.parse(new TextDecoder().decode(r.body)).name) : Promise.reject({ why: 'failed' }),
    settle: async () => 'name', where: () => ({ at: location.host + location.pathname.replace(/\/$/, '') }), carried: p.carried,
    local: () => atHome(p), get name() { return p.name || ''; }, ...more,
    /* An iPhone keeps what an icon on the home screen knows apart from Safari. So while the page shows how to make one, the address carries an invitation for
       it, good for one time. Nothing of it stays behind here. */
    async icon(on, kept) {
      const mine = shown = on && {}; if (!on) { if (location.hash) history.replaceState(history.state, '', location.pathname); return; }
      // The connection may break in between. An icon without an invitation would lead nowhere, so it asks until it has one.
      for (let m = ''; !m && shown === mine;) {
        m = await Promise.race([new Promise(r => { moved = r; if (link) link.send('{"t":"move"}'); }), later(3000, '')]);
        if (m && shown === mine) history.replaceState(history.state, '', `${location.pathname}#${m.replace(/^i=/, 'm=')}&s=${encodeURIComponent(JSON.stringify(kept))}`);
      }
    },
  };
}
/* ---- the six digits ----
   Whoever looks at the PC types what its window shows, and out of that this phone gets an ordinary invitation, as if it had scanned the QR code. Whether it is let in is decided afterwards,
   as always: at home it is, and from anywhere else somebody has to compare the four digits. The first two digits only say where the two meet: in one of a hundred rooms at the introduction
   service, which anybody may enter. The other four never leave this phone, nor does anything out of which they could be found.
   How that goes is called CPace (draft-irtf-cfrg-cpace), here on the curve P-256 and with nothing but the first half of each point, as that is what a browser gives out. Both make the same
   starting point out of the digits, each multiplies it with a number of its own, and what both get out of the two results is their key. Whoever listens learns nothing that a list of all codes
   could be tried on. Whoever takes the place of one of them, the service included, has one guess, and after that the PC shows another code. The same on the PC: src/remote/code.rs. */
const curve = (() => {
  const P = 2n ** 256n - 2n ** 224n + 2n ** 192n + 2n ** 96n - 1n, B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604bn;
  const num = a => a.reduce((n, x) => n * 256n + BigInt(x), 0n), pow = (n, e) => { let r = 1n; for (; e; e >>= 1n, n = n * n % P) if (e & 1n) r = r * n % P; return r; }, bytes = n => Uint8Array.from(n.toString(16).padStart(64, '0').match(/../g), h => parseInt(h, 16));
  /* The whole point out of its first half: y² = x³ − 3x + b. odd: which of the two. Null if there is none. */
  function lift(half, odd = 0) { const x = num(half); if (x >= P) return null; const q = ((x ** 3n - 3n * x + B) % P + P) % P, y = pow(q, (P + 1n) / 4n); return y * y % P === q ? letters.join([4], half, bytes((y & 1n) === BigInt(odd) ? y : P - y)) : null; }
  return { lift };
})();
/* Promises { i, pc }: the invitation as it would stand in the QR code, and what the PC is called. Or fails with { why, s }: code (wrong or too old), empty (nobody
   is there who shows it), wait for so many seconds, or what is in the way of a call. */
async function meet(d) {
  const { raw, join, mac } = letters, hash = async s => new Uint8Array(await crypto.subtle.digest('SHA-256', raw(s))), KIND = 'cookimote code 1', room = 'cookimote-code-' + d.slice(0, 2), fail = (why, s) => { throw { why, s }; };
  let start = null; for (let i = 0; !start; i++) start = curve.lift(await hash([KIND, d, i].join('\n')));
  const me = await letters.pair(), mine = await letters.meet(me.k, start), line = lineTo(b64((await hash(room)).slice(0, 16)), b64((await hash(room + '-slot')).slice(0, 16))), said = []; let open = false, shut = false, wake = null;
  const stir = () => { if (wake) wake(); }, until = async is => { const end = Date.now() + 9000; while (!is() && !shut && Date.now() < end) await Promise.race([new Promise(r => { wake = r; }), later(end - Date.now())]); return is(); };
  line.onopen = () => { open = true; stir(); }; line.onmessage = e => { said.push(JSON.parse(e.data)); stir(); }; line.onerror = line.onclose = () => { shut = true; stir(); };
  /* What the PC answers. If nobody is there who shows this code, the service says so at once. */
  const say = o => line.send(JSON.stringify({ t: 'letter', m: JSON.stringify(o) })), answer = async () => {
    await until(() => said.length); const v = said.shift(); if (!v || v.t !== 'letter') fail(v ? { away: 'empty', busy: 'busy' }[v.t] || 'code' : 'code'); const a = JSON.parse(v.m); if (a.no) fail(a.no === 'wait' ? 'wait' : 'code', a.s); return a;
  };
  try {
    if (!await until(() => open)) fail(await missing());
    say({ v: 1, a: b64(mine) }); const theirs = unb64((await answer()).b), point = theirs.length === 32 && curve.lift(theirs); if (!point) fail('code');
    const key = await mac(await letters.meet(me.k, point), join(raw(KIND + '\n' + d.slice(0, 2) + '\n'), mine, theirs)); say({ p: b64(await mac(key, raw('phone'))) });
    const sealed = unb64((await answer()).i), k = await crypto.subtle.importKey('raw', (await mac(key, raw('key'))).slice(0, 16), 'AES-GCM', false, ['decrypt']);
    try { return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: (await mac(key, raw('iv'))).slice(0, 12) }, k, sealed))); } catch (e) { return fail('code'); }
  } finally { line.onopen = line.onmessage = line.onerror = line.onclose = null; line.close(); }
}
/* ---- the door ----
   A small page on the internet that finds the way to a PC of one's own. The page one really uses comes from that PC, over the connection that was made
   here, and is kept for the next time. Whoever can change this page can use the PCs of everybody who opens it. So it is small, takes nothing from
   anywhere else, and knows no more than which PCs this phone may reach.
   A phone is paired once. What it knows of a PC is never given up here, whatever the PC answers and whatever link somebody opens. */
(async () => {
  /* Where the page has moved to, if it ever does. Every phone that opens this one then takes its permission along to the new address. */
  const MOVED = 'https://cookimote.github.io/';
  const ua = navigator.userAgent, ios = /iPhone|iPad|iPod/.test(ua) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1), pad = /iPad/.test(ua) || (ios && !/iPhone|iPod/.test(ua)) || (/Android/.test(ua) && !/Mobile/.test(ua)), icon_ = navigator.standalone === true;
  let own = ''; try { own = JSON.parse(localStorage.getItem('pclang')); } catch (e) {}      // the language of the page that came from a PC
  onTablet = pad; LANG = [own, ...(navigator.languages || [navigator.language])].map(x => String(x).slice(0, 2).toLowerCase()).find(x => LANGS[x]) || 'en'; document.documentElement.lang = LANG; paint();

  /* What this phone knows: for each PC the name of its hub, its public key, a pair of keys of our own that the browser never gives out, the slot our letters go through, the number of the last
     letter, the page that came from it, and since when it has us off its list (gone). As long as an invitation is still open there is a ticket in the place of the slot. */
  const box = (() => {
    const db = new Promise((ok, no) => { const q = indexedDB.open('cookimote', 1); q.onupgradeneeded = () => q.result.createObjectStore('pcs', { keyPath: 'hub' }); q.onsuccess = () => ok(q.result); q.onerror = no; });
    const run = async (mode, f) => { const t = (await db).transaction('pcs', mode), r = f(t.objectStore('pcs')); return new Promise((ok, no) => { t.oncomplete = () => ok(r.result); t.onerror = t.onabort = no; }); };
    return { all: () => run('readonly', s => s.getAll()), put: p => run('readwrite', s => s.put(p)), drop: hub => run('readwrite', s => s.delete(hub)) };
  })();
  let all = [], now = null, way = null, inside = false, resting = false, go = null;      // now: the PC this is about. go: the next attempt to reach it
  const known = () => all.filter(p => p.slot), byUse = (a, b) => !!a.gone - !!b.gone || (b.used || 0) - (a.used || 0), latest = () => known().sort(byUse)[0] || all[0];
  const keepIt = async p => { const i = all.findIndex(q => q.hub === p.hub); if (i < 0) all.push(p); else all[i] = p; await box.put(p); };
  /* An invitation that did not lead to anything is not a PC that this phone knows. */
  const forget = async p => { if (p.slot || !all.includes(p)) return; all = all.filter(q => q !== p); await box.drop(p.hub); };

  function show(why, more) {
    const busy = why === 'wait' || why === 'late'; $('app').className = `sky out ${busy ? 'wait slow' : why === 'pair' ? 'pair' : 'off'}`; $('moon').innerHTML = cookie(busy ? 'ck' : 'ckm', 32); $('stt').textContent = t(busy ? 'wait' : 'off'); off.show(why, more);
  }
  /* To another PC, to an invitation, or to the start again. From inside the page of a PC only by way of the address, as there is no way back out of it. */
  const leave = to => { history.replaceState(null, '', location.pathname + (to ? '#' + to : '')); location.reload(); return new Promise(() => {}); };
  const offers = {
    pcs: () => known().sort(byUse).map(p => ({ id: p.hub, name: p.name || '', used: p.used, gone: !!p.gone, me: p === now })), look: id => there(all.find(p => p.hub === id)),
    to: id => inside ? leave('p=' + id) : visit(all.find(p => p.hub === id)), beg: tell => plead(now, () => keepIt(now), tell),
    async meet(d) { const { i, pc } = await meet(d); return inside ? leave(`i=${i}&c=1&n=${encodeURIComponent(pc)}`) : invited(i, { code: true, name: pc }); },
  };
  off.at = {
    alone: true, name: () => now && now.name || '', home: () => now ? atHome(now) : '', turn: show, ...offers, rest() { resting = true; off.soon(); if (way) way.close(); },
    again() { resting = false; if (['box', 'oldPhone'].includes(off.why) || !go) return leave(''); if (off.why === 'direct' || !off.why) show('wait'); off.soon(); go(); },
  };
  const back = () => latest() ? visit(latest()) : show('pair');

  /* The invitation from a QR code, a link or an icon: version, hub, secret, and the PC's public key in its short form. */
  async function read(text) {
    let b; try { b = unb64(text); } catch (e) { return null; }
    if (b.length !== 82 || b[0] !== 1) return b[0] > 1 ? 'new' : null;
    const mac = s => letters.mac(b.slice(17, 49), letters.raw(s)), pc = curve.lift(b.slice(50), b[49] & 1); return pc && { hub: b64(b.slice(1, 17)), pc, ticket: { slot: b64((await mac('slot')).slice(0, 16)), psk: await mac('psk') } };
  }
  /* Puts the page that came from the PC in the place of this one, part by part, so that for the browser it is still the page that was opened. It keeps the rules of this
     one (only its own code, nothing from elsewhere), and finds its way under WAY. */
  function enter(html) {
    inside = true; off.stop(); window.WAY = way; const page = new DOMParser().parseFromString(html, 'text/html'), js = [...page.querySelectorAll('script')].map(e => (e.remove(), e.textContent)), links = document.querySelectorAll('link');
    page.querySelectorAll('link').forEach(e => e.remove()); for (const a of page.documentElement.attributes) document.documentElement.setAttribute(a.name, a.value);
    document.head.replaceChildren(...page.head.childNodes, ...links); document.body.replaceWith(page.body);
    for (const s of js) { const e = document.createElement('script'); e.async = false; e.src = URL.createObjectURL(new Blob([s], { type: 'text/javascript' })); document.body.append(e); }
  }
  /* Whether a page knows this screen itself. One from before 3.2 does not: then this one stays until there is a connection, and comes back when the PC has us off its list. */
  const modern = p => p.ui.html.includes('id="losto"');

  /* Goes to a PC. spare: an invitation from there that somebody has just opened. This phone is in already, so it goes in with its own key, and the invitation only counts if the PC does not
     know that one any more. code: it comes from the six digits. was: what this phone knew already, and how that failed. */
  async function visit(p, { spare = null, code = false, was = null } = {}) {
    if (way) way.close(); resting = false; now = p; if (p.slot) delete p.carried;      // it is in already: what it took along then has been changed there since
    const keep = () => was && !p.slot ? Promise.resolve() : keepIt(p);      // nothing takes the place of what still works before it works itself
    const mine = way = wayTo(p, {
      ...offers, keep, lose() { p.gone = p.gone || Date.now(); keep().then(() => { if (inside && !modern(p)) location.reload(); }); }, ask: n => show('asks', { n, stop() { way.close(); forget(p); show('pair', { back: known().length ? back : null }); } }),
      /* The page belongs to the version on the PC, and to the theme that is worn there. It is packed, for browsers that can open that. */
      async page(v, get) {
        const fetched = async () => {
          const z = !!window.DecompressionStream, b = await get(z ? '/' : '/?plain=1');
          p.ui = { build: v.build, skin: v.skin, html: await new Response(z ? new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip')) : b).text() }; await keep();
        };
        if (!p.ui || p.ui.build !== v.build) { await fetched(); if (inside) location.reload(); return !inside; }
        if (p.ui.skin !== v.skin) fetched().catch(() => {});
        return true;
      },
    });
    let misses = 0; const fail = async (w, more) => {
      if (mine !== way || inside) return; const why = { lost: 'away', old: more === 'pc' ? 'oldPc' : 'oldPhone' }[w] || w;
      if (spare && (why === 'gone' || why === 'away')) return visit({ ...spare, me: p.me, n: p.n, says: says(), carried: p.carried, name: p.name, used: p.used, home: p.home, addr: p.addr, ui: p.ui }, { code, was: { p, why } });
      // An invitation out of a link lives for a few minutes, and after that the PC does not know it any more. So if nobody is there for it, and a moment later nobody either, it is too old.
      if (why === 'away' && !p.slot && !p.its && !code && !was) { if (++misses > 2) { await forget(p); return show('used'); } show('wait'); setTimeout(() => { if (mine === way && !resting) first(); }, misses * misses * 1200); return; }
      if (!p.slot && (code || why === 'used' || why === 'refused')) { if (!was) await forget(p); }
      if (code && (why === 'away' || why === 'direct')) return show('pair', { back: known().length ? back : null, fault: 'codeFar' });
      if (was) { if (why === 'used' && was.why === 'gone' || why === 'away') { now = was.p; go = () => visit(was.p); } if (why === 'away' || why === 'used') return tell(why === 'used' && was.why === 'away' ? 'used' : was.why); }
      else { p.trouble = [...(p.trouble || []).slice(-5), [Date.now(), w]]; if (all.includes(p)) box.put(p); }
      tell(why);
    };
    const tell = why => { show(why); if (['away', 'net', 'hub', 'busy', 'direct', 'faroff'].includes(why)) off.later(() => { if (!resting) go(); }); };
    const first = go = () => mine.open({ ready() { if (mine !== way) return; if (MOVED) return away(); mine.lend(); enter(p.ui.html); }, text() {}, frame() {}, hint: k => off.hint(k), lost: () => fail('away'), refused: fail });
    // The page is here already: it shows by itself that it is connecting, and says what is wrong if it cannot.
    if (p.ui && p.slot && !p.gone && !spare && !MOVED && modern(p)) return enter(p.ui.html);
    show('wait'); first();
  }
  /* Takes the permission along to another address of this page. */
  async function away() { await way.icon(true, {}); location.replace(MOVED + location.hash.replace('#m=', '#i=')); }

  const says = () => ({ name: ios ? (pad ? 'iPad' : 'iPhone') : t(pad ? 'nTablet' : /Android/.test(ua) ? 'nAndroid' : 'nPhone'), tablet: pad });
  /* Somebody has opened an invitation. its: it is the one that an icon carries in its address for ever. */
  async function invited(text, { its = false, code = false, name = '', kept = '' } = {}) {
    const v = await read(text); if (v === 'new') return show('oldPhone'); if (!v) return show('used');
    const old = all.find(p => p.hub === v.hub);
    // Once an icon is in, its address means nothing any more. And in a browser, where such a link may have got, it stays unused for its icon.
    if (its && icon_ && known().length) return visit(latest()); if (its && !icon_) return old && old.slot ? visit(old) : show('used');
    if (old && old.slot) return visit(old, { spare: old.by === v.ticket.slot ? null : v, code });
    if (old && old.ticket.slot === v.ticket.slot) return visit(old, { code });
    const p = { ...v, me: old ? old.me : await letters.pair(), n: old ? old.n : 0, made: Date.now(), its, says: says(), carried: kept, name }; await keepIt(p); visit(p, { code });
  }

  // An icon on an iPhone remembers nothing of this page. All it takes along is the address it was made from, and with a manifest not even that.
  if (!ios) { const m = document.createElement('link'); m.rel = 'manifest'; m.href = 'manifest.webmanifest'; document.head.append(m); }
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).catch(() => {});
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  const frag = new URLSearchParams(location.hash.slice(1)), given = frag.get('i') || frag.get('m');
  // Nothing that is worth anything stays in the address.
  if (location.hash) history.replaceState(null, '', location.pathname);
  // Another link that is opened in this same tab only changes what stands behind the #, and no browser loads a page again for that.
  addEventListener('hashchange', () => { if (/^#[im]=/.test(location.hash)) location.reload(); });
  // Back from the lock screen, or in another network: no reason to wait any longer.
  const wake = () => { if (!inside && !resting && !document.hidden && go && /^(away|net|hub|busy|direct|faroff)$/.test(off.why)) off.at.again(); }; document.addEventListener('visibilitychange', wake); addEventListener('online', wake);
  try { all = await box.all(); } catch (e) { return show('box'); }
  // An invitation that was never used is worth nothing after a day.
  for (const p of all) if (!p.slot && !(p.made > Date.now() - 864e5)) if (p.made) forget(p); else keepIt({ ...p, made: Date.now() });
  if (given) return invited(given, { its: !frag.get('i'), code: !!frag.get('c'), name: frag.get('n') || '', kept: frag.get('s') || '' });
  const p = all.find(p => p.hub === frag.get('p')) || latest(); if (p) visit(p); else show('pair');
})();
})();
