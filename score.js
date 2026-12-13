// The music runs on the same clock and master gain as the tour's effects.
// Fetch only the current movement, plus the destination during a flight.
const MOVEMENTS = [
  'edge', 'edge', 'edge', 'giants', 'giants', 'giants',
  'rocky', 'earth', 'rocky', 'rocky', 'sun', 'home', 'home', 'home'
];

class JourneyScore {
  constructor(ctx, master, fallback) {
    this.ctx = ctx;
    this.fallback = fallback;
    // Limit a decoded stereo movement to 24 MB even on 96 kHz devices.
    this.decoder = window.OfflineAudioContext ? new OfflineAudioContext(2, 1, 32000) : ctx;
    this.bus = ctx.createGain();
    this.bus.connect(master);
    this.positions = new Map();
    this.current = null;
    this.pending = null;
  }

  async load(name, controller) {
    if (location.protocol === 'file:' || navigator.connection?.saveData) return null;
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch('assets/audio/' + name + '.mp3', {signal: controller.signal});
      if (!response.ok) throw new Error('HTTP ' + response.status);
      const bytes = await response.arrayBuffer();
      return await this.decoder.decodeAudioData(bytes);
    } catch (error) {
      if (!controller.signal.aborted) console.warn('Score unavailable:', name, error);
      return null;
    } finally {
      clearTimeout(timeout);
    }
  }

  // Warming a cue never changes the audible movement. A jump or mute
  // can invalidate a request even after its bytes have reached the decoder.
  prepare(stop) {
    const name = MOVEMENTS[stop];
    if (this.pending && this.pending.name !== name) {
      this.pending.controller.abort();
      this.pending = null;
    }
    if (!name || this.current?.name === name || this.pending) return;
    const controller = new AbortController();
    this.pending = {name, controller, buffer: this.load(name, controller)};
  }

  async select(stop) {
    this.prepare(stop);
    const request = this.pending;
    if (!request) {
      if (stop === null) this.retire();
      return;
    }
    const buffer = await request.buffer;
    if (this.pending !== request) return;
    this.pending = null;
    const first = !this.current;
    this.retire();
    const now = this.ctx.currentTime;
    this.fallback.gain.setTargetAtTime(buffer ? 0 : 1, now, .28);
    if (!buffer) return;

    // Each voice owns its fade through to onended, including on rapid skips.
    const source = this.ctx.createBufferSource();
    const gain = this.ctx.createGain();
    source.buffer = buffer;
    source.loop = true;
    source.connect(gain);
    gain.connect(this.bus);
    source.onended = () => { source.disconnect(); gain.disconnect(); };
    const offset = this.positions.get(request.name) || 0;
    gain.gain.setValueAtTime(0, now);
    gain.gain.setTargetAtTime(5, now, first ? .06 : .24);
    source.start(now, offset);
    this.current = {name: request.name, source, gain, start: now - offset};
  }

  retire() {
    if (!this.current) return;
    const {name, source, gain, start} = this.current;
    this.current = null;
    const now = this.ctx.currentTime;
    this.positions.set(name, (now - start) % source.buffer.duration);
    gain.gain.setTargetAtTime(0, now, .25);
    source.stop(now + 1.8);
  }

  // Flights dip the recording only. Never open the synth fallback here.
  duck(duration) {
    const now = this.ctx.currentTime;
    const gain = this.bus.gain;
    gain.cancelScheduledValues(now);
    gain.setTargetAtTime(duration ? .7 : 1, now, .2);
    if (duration) gain.setTargetAtTime(1, now + duration * .75, .3);
  }
}
