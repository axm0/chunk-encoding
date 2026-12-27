import {test, expect} from "bun:test";
import {readFileSync} from "node:fs";
const presenter = Function(readFileSync(import.meta.dir + "/pace.js", "utf8") + "\nreturn presenter;")();
test("a burst of twelve decoded frames gets twelve distinct presentation times", () => {
  let closed = 0;
  const times = [];
  const p = presenter(100, (i, frame, t) => { expect(i).toBe(times.length); times.push(t); });
  for (let i=0; i<12; i++) p.add(i, {close(){closed++;}});
  for (let t=0; t<900; t+=10) p.tick(t);
  expect(times[0]).toBe(100);
  expect(times[11]).toBe(790);
  expect(new Set(times).size).toBe(12);
  expect(closed).toBe(12);
  expect(p.pending()).toBe(0);
});
test("a stall does not overwrite delayed frames in the same callback", () => {
  const p = presenter(0, ()=>{});
  for(let i=0;i<3;i++) p.add(i,{close(){}});
  p.tick(0); p.tick(500);
  expect(p.pending()).toBe(1);
  p.tick(517);
  expect(p.pending()).toBe(0);
});
