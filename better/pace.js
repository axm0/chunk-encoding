// One frame per animation callback. Keep source timestamps even after a stall.
// The timestamp measures submission to the canvas, not physical screen scanout.
function presenter(startDelay, draw) {
  let start;
  const queue = [];
  return {
    add(index, frame) { queue.push([index, frame]); },
    tick(t) {
      if (!queue.length) return;
      if (start === undefined) start = t + startDelay;
      if (t < start + queue[0][0] * 1000 / 16) return;
      const [index, frame] = queue.shift();
      try { draw(index, frame, t); } finally { frame.close(); }
    },
    pending() { return queue.length; }
  };
}
