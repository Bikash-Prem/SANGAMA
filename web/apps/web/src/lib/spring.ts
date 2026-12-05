import { useEffect, useRef, useState } from "react";
import { prefersReducedMotion } from "./motion";

/**
 * Critically-damped-ish spring (stiffness 120, damping 18, mass 1) without Framer Motion, so the
 * maker bundle stays small. Jumps to the target under reduced motion.
 */
export function useSpring(target: number, stiffness = 120, damping = 18): number {
  const [v, setV] = useState(prefersReducedMotion() ? target : 0);
  const state = useRef({ x: v, vel: 0 });
  useEffect(() => {
    if (prefersReducedMotion()) {
      state.current = { x: target, vel: 0 };
      setV(target);
      return;
    }
    let raf = 0;
    let last = performance.now();
    const tick = (now: number) => {
      const dt = Math.min(0.064, (now - last) / 1000);
      last = now;
      const s = state.current;
      const force = -stiffness * (s.x - target) - damping * s.vel;
      s.vel += force * dt;
      s.x += s.vel * dt;
      if (Math.abs(s.x - target) < 0.001 && Math.abs(s.vel) < 0.001) {
        s.x = target;
        s.vel = 0;
        setV(target);
        return;
      }
      setV(s.x);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, stiffness, damping]);
  return v;
}
