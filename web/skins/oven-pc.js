/* ---- Oven in the window: when a phone connects the light goes on, and the tray is done ---- */
SKINS.oven = (() => {
  let door = null;
  const PIC = n => `/skin/${n}.webp?v=%BUILD%`;
  function on_() {
    door = document.createElement('div'); door.className = 'ov-door';
    door.innerHTML = `<div class="ov-in"><div class="ov-pic"><img class="ov-base" alt="" src="${PIC('oven')}"><img class="ov-tray" alt="" src="${PIC('bake-done')}" style="left:2.98%;top:16.026%;width:93.942%;height:58.077%"><img class="ov-cold" alt="" src="${PIC('cold')}"></div><div class="ov-heat"></div><div class="ov-steam" style="opacity:.8">${[[17, 0], [44, -2.6], [70, -5]].map(([x, d]) => `<i style="left:${x}%;animation-delay:${d}s"></i>`).join('')}</div><div class="ov-barshade"></div><div class="ov-glass"></div></div><div class="ov-frame"></div><div class="ov-bar"></div>`;
    $('show').insertBefore(door, $('show').firstChild); size();
  }
  function size() { if (!door) return; const w = door.clientWidth - 18, h = door.clientHeight - 18, pw = Math.max(w, h * 4 / 3), p = door.querySelector('.ov-pic'); p.style.width = pw + 'px'; p.style.height = pw * .75 + 'px'; p.style.top = (h - pw * .75) * .5 + 'px'; }
  addEventListener('resize', size);
  return { bar: '#1f6d66', on: on_, off() { if (door) door.remove(); door = null; }, size };
})();
