/* ---- the next attempt comes by itself ----
   From afar each one costs somebody a call, so they come less and less often, until something changes or somebody asks for one. The first one comes soon: a network that has
   just come back often needs a moment. That there is no direct way does not change by itself, only with the network, and then nobody waits. */
const retry = (() => {
  const SECONDS = [1.2, 4, 8, 15, 30], MOST = 60, DIRECT = 30;
  let clock = 0, tries = 0;
  return {
    get tries() { return tries; },
    /* Calls go() when it is time, and left(ms) once a second until then, with 0 at the end. Nobody goes while the page cannot be seen. */
    later(why, go, left = () => {}) {
      clearTimeout(clock);
      const next = Date.now() + (why === 'direct' ? DIRECT : SECONDS[tries++] || MOST) * 1000;
      function step() {
        const ms = next - Date.now();
        left(Math.max(0, ms));
        if (ms <= 0) { if (!host.hidden()) go(); return; }
        clock = setTimeout(step, ms % 1000 || 1000);
      }
      step();
    },
    stop() { clearTimeout(clock); },
    /* Somebody asked for the next attempt, or something has changed: no more waiting. */
    anew() { tries = 0; clearTimeout(clock); },
  };
})();
