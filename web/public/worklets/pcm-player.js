class PcmPlayer extends AudioWorkletProcessor {
  constructor() {
    super(); this.q = []; this.cur = null; this.pos = 0;
    this.port.onmessage = (e) => {
      if (e.data === 'clear') { this.q = []; this.cur = null; return; }
      this.q.push(new Int16Array(e.data));
    };
  }
  process(_, outputs) {
    const out = outputs[0][0];
    for (let i = 0; i < out.length; i++) {
      if (!this.cur || this.pos >= this.cur.length) { this.cur = this.q.shift() || null; this.pos = 0; }
      out[i] = this.cur ? this.cur[this.pos++] / 0x8000 : 0;
    }
    return true;
  }
}
registerProcessor('pcm-player', PcmPlayer);
