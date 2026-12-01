// Apollo 11 shots, site metres east/north of the LM. f is the frame within the kept part (negative in pre-roll).
const lm = 'S.site(0, 0, 2.2)';
module.exports = {
  // 0-3.2s hook: rover boosts past, LM behind
  s1: { at: [-13, -28], heading: 0, frames: 96, pre: 0,
    keys: f => [ 'ArrowUp', ...(f < 40 ? ['KeyB'] : []) ],
    cam: S => { const p = S.site(-17.5, -3, 0.45); S.cam.position.copy(p);
      const c = S.car(0.9), l = S.site(0, 0, 1.8); S.cam.lookAt(c.lerp(l, 0.2)); } },
  // 3.2-5.6s slow hero orbit of the LM with the flag in front
  s2: { at: [70, 60], heading: 0, frames: 72,
    keys: f => [],
    cam: S => { const k = S.t / 2.4, th = (205 - 50 * k) * Math.PI / 180, r = 14 - 2 * k;
      S.cam.position.copy(S.site(r * Math.cos(th), r * Math.sin(th), 1.4 + 1.2 * k)); S.cam.lookAt(S.site(-1, 0, 2.0)); } },
  // 5.6-9.0s side tracking at speed, LM in the background
  s3: { at: [-62, -16], heading: 90, frames: 102, pre: 20,
    keys: f => [ 'ArrowUp', ...(f < 10 ? ['KeyB'] : []), ...(f >= 40 && f < 52 ? ['ArrowLeft'] : []), ...(f >= 58 && f < 70 ? ['ArrowRight'] : []) ],
    cam: S => { const c = S.car(0); const target = c.clone().add(new S.V(-3, 1.1, -7.5));
      if (!S.mem.p || S.f <= 0) S.mem.p = target.clone(); S.mem.p.lerp(target, 0.25); S.cam.position.copy(S.mem.p); S.cam.lookAt(S.car(0.9)); } },
  // 9.0-10.7s boulder field: big low-gravity hop past a ground-level camera
  s4: { at: [-140, -30], heading: 90, frames: 51, pre: 40,
    keys: f => [ 'ArrowUp', ...(f < 0 ? ['KeyB'] : []), ...(f >= 2 && f < 4 ? ['Space'] : []) ],
    cam: S => { if (S.f === 0 || !S.mem.p) { const c = S.car(0); S.mem.p = c.clone().add(new S.V(-24, 0.3, -6)); }
      S.cam.position.copy(S.mem.p); S.cam.lookAt(S.car(1)); } },
  // 10.7-13.5s drift round, drone above
  s5: { at: [-22, -18], heading: 0, frames: 84, pre: 30,
    keys: f => [ 'ArrowUp', ...(f >= 0 ? ['Space', 'ArrowRight'] : []) ],
    cam: S => { const c = S.car(0); const target = c.clone().add(new S.V(6, 9, -10));
      if (!S.mem.p || S.f <= 0) S.mem.p = target.clone(); S.mem.p.lerp(target, 0.12); S.cam.position.copy(S.mem.p);
      S.cam.lookAt(S.car(0.5).lerp(S.site(0, 0, 1.5), 0.3)); } },
  // 13.5-17.1s push in on the flag, rover streaks behind
  s6: { at: [-24, -14], heading: 0, frames: 108, pre: 0,
    keys: f => f >= 12 ? ['ArrowUp', ...(f < 30 ? ['KeyB'] : [])] : [],
    cam: S => { const k = S.ease(S.t / 3.6); S.cam.position.copy(S.site(S.lerp(-3, -5.6, k), S.lerp(-3.5, -0.9, k), 1.0)); S.cam.lookAt(S.site(-8, 2, 1.0)); } },
  // 17.1-21.4s the laser reflector, crane up to reveal the site, rover hops across
  s7: { at: [-48, -9], heading: 90, frames: 129, pre: 0,
    keys: f => f >= 10 ? ['ArrowUp', ...(f >= 10 && f < 28 ? ['KeyB'] : []), ...(f >= 50 && f < 52 ? ['Space'] : [])] : [],
    cam: S => { const k = S.ease((S.t - 0.6) / 3.4);
      S.cam.position.copy(S.site(S.lerp(1.2, 6, k), S.lerp(-23.2, -33, k), S.lerp(0.35, 7, k)));
      S.cam.lookAt(S.site(S.lerp(0, 0, k), S.lerp(-21, -4, k), S.lerp(0.15, 1.5, k))); } },
  // 21.4-26.5s CTA: chase that rises into a drone pull-back over the site
  s8: { at: [-30, -28], heading: 20, frames: 153, pre: 25,
    keys: f => [ 'ArrowUp', ...(f < -10 ? ['KeyB'] : []), ...(f >= 0 ? ['Space', 'ArrowRight'] : []) ],
    cam: S => { const k = S.ease(S.t / 5.0);
      S.cam.position.copy(S.site(S.lerp(-14, -27, k), S.lerp(-26, -40, k), S.lerp(3, 15, k)));
      S.cam.lookAt(S.car(0.5).lerp(S.site(0, 0, 1), 0.5)); } },
};
