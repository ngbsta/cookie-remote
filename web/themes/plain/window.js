/* ---- Plain in the window: the cookie with a bite, and the word on the button that waits for Enter ---- */
const said = () => $('pc').style.setProperty('--send', JSON.stringify(say('send')));
return { on() { $('moon').innerHTML = cookie('ck', 216); said(); }, state: said, off() { $('moon').innerHTML = cookie('ckl', 226); $('pc').style.removeProperty('--send'); } };
