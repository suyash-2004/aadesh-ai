// Plays 24 kHz PCM chunks from the voice server. Chunks arrive at roughly real time over the network, so any
// late chunk would cut the voice: wait for PREBUFFER samples before playing, and again after running dry.
const PREBUFFER = 6000; // 0.25 s at 24 kHz

class PcmPlayer extends AudioWorkletProcessor {
  constructor() {
    super(); this.q = []; this.cur = null; this.pos = 0; this.queued = 0; this.playing = false;
    this.port.onmessage = (e) => {
      if (e.data === 'clear') { this.q = []; this.cur = null; this.queued = 0; this.playing = false; return; }
      if (e.data === 'flush') { if (this.queued > 0) this.playing = true; return; } // turn over: play the tail
      const chunk = new Int16Array(e.data);
      this.q.push(chunk); this.queued += chunk.length;
    };
  }
  process(_, outputs) {
    const out = outputs[0][0];
    if (!this.playing && this.queued >= PREBUFFER) this.playing = true;
    for (let i = 0; i < out.length; i++) {
      if (this.playing && (!this.cur || this.pos >= this.cur.length)) {
        this.cur = this.q.shift() || null; this.pos = 0;
        if (!this.cur) this.playing = false; // ran dry: rebuffer before resuming
      }
      if (this.playing && this.cur) { out[i] = this.cur[this.pos++] / 0x8000; this.queued--; } else out[i] = 0;
    }
    return true;
  }
}
registerProcessor('pcm-player', PcmPlayer);
