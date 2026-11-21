class PcmCapture extends AudioWorkletProcessor {
  constructor() { super(); this.buf = new Int16Array(640); this.i = 0; this.sum = 0; }
  process(inputs) {
    const ch = inputs[0][0];
    if (!ch) return true;
    for (let s = 0; s < ch.length; s++) {
      const v = Math.max(-1, Math.min(1, ch[s]));
      this.sum += v * v;
      this.buf[this.i++] = v < 0 ? v * 0x8000 : v * 0x7fff;
      if (this.i === this.buf.length) {
        this.port.postMessage({ pcm: this.buf.buffer.slice(0), rms: Math.sqrt(this.sum / this.i) });
        this.i = 0; this.sum = 0;
      }
    }
    return true;
  }
}
registerProcessor('pcm-capture', PcmCapture);
