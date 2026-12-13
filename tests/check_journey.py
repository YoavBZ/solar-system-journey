"""Browser regressions for the static tour. Run with Python and Playwright."""
from pathlib import Path
import os
import sys
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]).resolve()
assert (root / "index.html").is_file(), "Pass the solar-system-journey checkout directory"
base = "http://localhost:3000/"
failures = []

def serve(route):
    url = route.request.url
    if not url.startswith(base):
        return route.abort()
    asset = (root / (url[len(base):] or "index.html")).resolve()
    if asset.is_relative_to(root) and asset.is_file():
        return route.fulfill(path=asset)
    return route.fulfill(status=404, body="")

def check(description, ok, detail):
    print("PASS" if ok else "FAIL", description, "|", detail)
    if not ok:
        failures.append(description)

def page_for(browser, **context):
    page = browser.new_page(**context)
    page.on("pageerror", lambda e: failures.append(str(e)))
    page.route("**/*", serve)
    return page

# Use Three's sphere/frustum test. Any intersection counts, including a
# partial limb. No occlusion or UI masking is tested. Sample the unmodified
# stop paths before beginning the tour. This page is discarded after use.
VISIBILITY = """
() => {
  const results = [];
  for (const [w,h] of [[1280,720],[390,844]]) {
    const camera = new THREE.PerspectiveCamera(42,w/h,0.1,3000)
    const frustum = new THREE.Frustum(), matrix = new THREE.Matrix4()
    for (const [i, start, end, names] of [
      [2,16,20,['Ariel','Miranda','Titania','Oberon','Umbriel']], [5,20,26,['Ceres']], [6,14.4,18,['Phobos','Deimos']],
      [7,15,23.5,['Earth','The Moon']], [1,16,20,['Triton']],
      [3,20,26,['Titan','Enceladus']], [4,20,26,['Io','Europa','Ganymede','Callisto']]
    ]) {
      const stop = __J.stops[i]
      const bodies = names.map(n => stop.hover.find(o => o.userData.name === n))
      const base = stop.rocks?.map(r => r.userData.o.th)
      const counts = names.map(() => 0)
      const samples = Math.round((end-start)*60) + 1
      let together = 0
      for (let k=0; k<samples; ++k) {
        const t = start + k/60
        // The belt advances during its incoming 7.4 second flight.
        if (base) stop.rocks.forEach((r,j) => {
          const orbit = r.userData.o
          orbit.th = base[j] + (7.4+t)*orbit.sp
        })
        stop.update(0,t)
        stop.group.updateMatrixWorld(true)
        const pose = stop.path(t/stop.camDur,w/h,42)
        camera.position.set(...pose.pos).add(stop.group.position)
        camera.lookAt(new THREE.Vector3(...pose.look).add(stop.group.position))
        camera.updateMatrixWorld()
        frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
        const hits = bodies.map((o,j) => {
          const hit = frustum.intersectsObject(o)
          if (hit) counts[j]++
          return hit
        })
        if (hits.every(Boolean)) together++
      }
      if (base) stop.rocks.forEach((r,j)=>{r.userData.o.th=base[j]})
      results.push({w,h,names,counts,together,samples})
    }
  }
  return results
}
"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"), args=["--enable-unsafe-swiftshader"])
    page = page_for(browser, viewport={"width": 900, "height": 540})
    page.goto(base)
    page.wait_for_function("!!window.__J", timeout=60000)
    page.keyboard.press("Tab")
    first = page.evaluate("document.activeElement.title || document.activeElement.id")
    check("First Tab reaches Begin", first == "begin", first)
    page.wait_for_selector("#credit.on")
    maps = page.evaluate("""performance.getEntriesByType('resource')
        .filter(r => r.name.endsWith('.webp')).map(r => r.name.split('/').pop())""")
    check("Startup skips inner planet maps", "neptune.webp" in maps and set(maps) <= {"milkyway.webp", "neptune.webp"}, maps)
    for row in page.evaluate(VISIBILITY):
        label = f"{row['w']}x{row['h']} " + ", ".join(row["names"])
        detail = f"individual {row['counts']}, together {row['together']} of {row['samples']}"
        check(label + " together for at least 3 seconds", row["together"] >= 180, detail)
    page.close()

    page = page_for(browser, viewport={"width": 640, "height": 420})
    page.goto(base)
    page.wait_for_selector("#credit.on", timeout=60000)
    page.uncheck("#musicChk")
    page.click("#begin")
    page.wait_for_function("__J.st().stopClock > 0")
    check("Muted start skips graph construction", page.evaluate("__J.audio.ctx === null"), "")
    page.keyboard.press("ArrowRight")
    page.wait_for_function("__J.st().TR")
    page.keyboard.press("Space")
    page.locator(".dot").nth(4).click()
    page.wait_for_function("__J.st().cur===4 && !fader.classList.contains('on')")
    state = page.evaluate("__J.st()")
    check("Paused flight accepts a jump to Jupiter", not state["TR"] and state["stopClock"] == 0, state)
    page.focus("#btnMusic")
    page.keyboard.press("Tab")
    check("Hidden controls skipped after Music",
          page.evaluate("!facts.contains(document.activeElement) && !splash.contains(document.activeElement)"),
          page.evaluate("document.activeElement.id"))
    page.keyboard.press("d")
    page.keyboard.press("Escape")
    check("Closing notes restores focus", page.evaluate("facts.inert && document.activeElement === btnFacts"), "")
    page.click("#btnMusic")
    check("Music can start at Jupiter", page.evaluate("__J.audio.on && !!__J.audio.ctx"), "")
    page.mouse.move(430,200)
    page.mouse.down()
    page.mouse.move(410,200)
    page.wait_for_timeout(65)
    page.mouse.move(300,200)
    page.wait_for_timeout(500)
    page.mouse.up()
    check("Holding still cancels inertia", page.evaluate("__J.look.vy === 0 && __J.look.phase===2"), "")
    page.wait_for_function("__J.stops[4].hover[0].material.map.image.width > 192")
    check("No shader or script errors", page.locator("#diagbox").count() == 0, "")
    page.close()

    # Simulate an unavailable audio device and missing photographic maps.
    page = page_for(browser, reduced_motion="reduce", viewport={"width": 390, "height": 844},
                    has_touch=True, is_mobile=True)
    page.route("**/*.webp", lambda route: route.fulfill(status=404, body=""))
    page.add_init_script("""window.AudioContext = class {
        constructor() { throw new DOMException('Audio unavailable', 'NotSupportedError') }
    }""")
    page.goto(base)
    page.tap("#begin")
    page.wait_for_selector("#cap.show")
    check("Audio failure allows a silent start", page.evaluate("__J.st().cur===0 && !__J.audio.on"), "")
    check("Reduced motion starts paused", page.evaluate("__J.st().stopClock===0 && !!hint.textContent"), "")
    page.keyboard.press("Space")
    page.wait_for_function("__J.st().stopClock>0")
    check("Play removes only the hint", page.evaluate("!hint.textContent && cap.textContent==='Deep Space'"), "")
    page.keyboard.press("Space")
    page.locator(".dot").nth(7).tap()
    page.wait_for_function("__J.st().cur===7 && !fader.classList.contains('on')")
    levels = page.evaluate("""() => {
      const cloud=__J.stops[7].group.children.find(o=>o.material?.uniforms?.uOp)
      const image=cloud.material.uniforms.map.value.image
      const data=image.getContext('2d').getImageData(0,0,image.width,image.height).data
      return new Set(data.filter((_,i)=>i%4===1)).size
    }""")
    check("Fallback cloud density is continuous", levels > 100, levels)
    check("Fallback has no diagnostic", page.locator("#diagbox").count() == 0, "")
    page.close()

    # Freeze only the application's animation callback. Advance its real
    # clock and matrices deterministically, skipping intermediate GPU draws.
    page = page_for(browser, reduced_motion="reduce", viewport={"width": 390, "height": 844})
    page.add_init_script("""
      const raf=window.requestAnimationFrame.bind(window);
      window.requestAnimationFrame=fn=>{
        if(fn.name!=='tick')return raf(fn);
        window.step=fn;
        return 1;
      };
      window.locks=0;
      Object.defineProperty(navigator,'wakeLock',{value:{
        async request(){
          locks++;
          return Object.assign(new EventTarget(),{async release(){locks--}});
        }
      }});
    """)
    page.goto(base)
    page.wait_for_selector("#credit.on")
    page.uncheck("#musicChk")
    page.click("#begin")
    page.wait_for_function("typeof window.step==='function'")
    page.evaluate("""() => {
      window.now=performance.now();
      __J.scene.onBeforeRender=r=>window.rendererForTest=r;
      step(now);
      rendererForTest.render=(s,c)=>{s.updateMatrixWorld();c.updateMatrixWorld()};
      window.advance=n=>{for(let i=0;i<n;i++)step(now+=50)};
    }""")
    check("No wake lock while paused", page.evaluate("locks===0"), "")

    def jump(i):
        page.evaluate("i=>__J.goto(i,true)", i)
        page.wait_for_function("i=>__J.st().cur===i && !fader.classList.contains('on')", arg=i)
        page.evaluate("advance(2)")

    jump(2)
    page.evaluate("btnPlay.click();btnNext.click();advance(20);btnPlay.click()")
    check("Comet crossing paused", page.evaluate("__J.st().TR && locks===0"), "")
    flight_pose_preserved = page.evaluate("""() => {
      const pausedPosition = __J.camera.position.clone();
      btnNext.click();
      advance(1);
      return __J.st().TR && __J.camera.position.distanceTo(pausedPosition) < 1e-6;
    }""")
    check("Paused jump holds the flight pose while fading", flight_pose_preserved, "")
    page.wait_for_function("__J.st().cur===3 && !fader.classList.contains('on')")
    check("Paused Next lands on Saturn", page.evaluate("!__J.st().TR && __J.st().stopClock===0"), "")
    jump(7)
    page.wait_for_function("__J.stops[7].hover[0].material.uniforms.dayMap.value.image.width>256")
    page.evaluate("btnPlay.click();advance(340);btnPlay.click()")
    check("Earth comparison has no foreground Sun", page.evaluate("__globalSun.material.opacity===0"), "")
    check("Photographic Earth drops the procedural ocean mask",
          page.evaluate("__J.stops[7].hover[0].material.uniforms.specMap.value.image.width===4"), "")
    jump(10)
    # Aim at the right wing before and after switching the Sun to false color.
    page.evaluate("""() => {
      window.hoverWing=()=>{
        const camera=__J.camera;
        camera.lookAt(__J.stops[10].wings[1].getWorldPosition(new THREE.Vector3()));
        camera.updateMatrixWorld();
        dispatchEvent(new PointerEvent('pointermove',{pointerType:'mouse',
          clientX:innerWidth/2,clientY:innerHeight/2}));
        return tip.classList.contains('on') && tip.textContent.includes('zodiacal')
      }
    }""")
    check("Natural view names the zodiacal light", page.evaluate("hoverWing()"), "")
    page.evaluate("ctx.firstChild.click();advance(1)")
    check("Hidden wing cannot be selected", page.evaluate("!hoverWing()"), "")
    jump(12)
    page.evaluate("Object.assign(__J.look,{phase:2,dy:1,ty:1,holdUntil:Infinity});advance(3)")
    check("Orbit Map stays centered", page.evaluate("!home.classList.contains('on')"), "")
    check("Map facts disabled", page.evaluate("btnFacts.disabled"), "")
    jump(13)
    page.evaluate("btnPlay.click()")
    check("Playback acquires a lock", page.evaluate("locks===1"), "")
    page.evaluate("advance(610)")
    check("Farewell releases the lock", page.evaluate("locks===0 && __J.st().stopClock>=30"), "")

    # Exercise the real decoder and audio clock independently of the camera.
    page.evaluate("btnPlay.click()")
    jump(6)
    page.click("#btnMusic")
    page.wait_for_function("__J.audio.score.current?.name==='rocky'")
    page.evaluate("""() => {
      window.score=__J.audio.score;
      window.depart=()=>{btnPlay.click();btnNext.click();advance(20);btnPlay.click()};
      depart();
    }""")
    page.evaluate("score.pending.buffer.then(() => true)")
    check("Pausing on the way to Earth holds the outgoing movement", page.evaluate(
        "__J.st().TR && score.current.name==='rocky' && score.pending.name==='earth'"), "")
    page.evaluate("btnPlay.click();advance(180);btnPlay.click()")
    page.wait_for_function("score.current?.name==='earth'")
    check("Debussy starts at Earth with the synth silent", page.evaluate(
        "__J.st().cur===7 && score.fallback.gain.value===0"), "")
    jump(8)
    page.wait_for_function("score.current?.name==='rocky'")
    check("Venus resumes the interrupted movement", page.evaluate(
        "score.positions.get('rocky')>0 && score.current.source.loop"), "")
    page.click("#btnMusic")
    jump(7)
    check("Muted visits cannot start the Earth cue", page.evaluate(
        "!score.current && !score.pending"), "")

    jump(0)
    page.click("#btnMusic")
    page.wait_for_function("score.current?.name==='edge'")
    stale = page.evaluate("""async () => {
      const {current,load}=score;
      let release;
      score.load=()=>new Promise(resolve=>release=resolve);
      const delayed=score.select(3);
      await score.select(1);
      release(current.source.buffer);
      await delayed;
      score.load=load;
      return score.current===current && !score.pending;
    }""")
    check("Returning before decode discards the stale cue", stale, "")

    fades = page.evaluate("""async () => {
      const a=score.current;
      await score.select(3);
      const b=score.current;
      await score.select(10);
      const c=score.current;
      __J.audio.whoosh(1.6);
      await new Promise(resolve=>setTimeout(resolve,2100));
      return [b.name,c.name,a.gain.gain.value,b.gain.gain.value,
              c.gain.gain.value,score.fallback.gain.value,score.bus.gain.value];
    }""")
    check("Successive crossfades retire both earlier sources",
          fades[:2] == ["giants","sun"] and max(fades[2:4]) < .01 and fades[4] > 1, fades)
    check("Flight restores only the recorded score", fades[5] == 0 and fades[6] > .95, fades)
    page.route("**/home.mp3", lambda route: route.fulfill(status=404, body=""))
    jump(11)
    page.wait_for_function("score.fallback.gain.value>.5")
    check("Missing music releases the old movement", page.evaluate("!score.current"), "")
    page.unroute("**/home.mp3")
    jump(12)
    page.wait_for_function("score.current?.name==='home' && score.fallback.gain.value<.01")
    check("Music recovers on the next stop", page.evaluate("score.current.source.loop"), "")
    page.close()
    browser.close()

if failures:
    sys.exit("Failed checks\n" + "\n".join(failures))
print("All checks passed")
