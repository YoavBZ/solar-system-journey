/* Blend the authored orbit into a comparison shot for the relevant
   caption. Bounds include the limbs of the worlds and their depth.
   Return to the original path when an end time is supplied. */
function withComparison(path, duration, shot, camera) {
  'use strict';
  const {start, end, center, halfWidth, halfHeight, front, distance} = shot;
  const ease = x => {
    x = Math.max(0, Math.min(1, x));
    return x * x * (3 - 2 * x);
  };
  return function pose(progress, aspect = camera.aspect, fov = camera.fov) {
    const original = path(progress);
    const seconds = progress * duration;
    const enter = ease((seconds - start + 5) / 5);
    const exit = end ? ease((end - seconds) / 3.5) : 1;
    const weight = enter * exit;
    if (!weight) return original;

    const tan = Math.tan(fov * Math.PI / 360);
    const fit = front + Math.max(halfWidth / (aspect * tan * .87), halfHeight / (tan * .72));
    const depth = Math.max(distance, fit) + .15 * ((end || duration) - seconds);
    const target = [center[0], center[1], center[2] + depth];
    const blend = (a,b) => a.map((v,i) => v + (b[i] - v) * weight);
    return {pos: blend(original.pos, target), look: blend(original.look, center)};
  };
}
