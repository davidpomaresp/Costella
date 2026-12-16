// Runs on the browser's audio thread: copies every block of microphone
// samples (Float32, 128 at a time) to the main page.
class RecorderProcessor extends AudioWorkletProcessor {
  process(inputs) {
    const channel = inputs[0][0];
    if (channel) this.port.postMessage(channel.slice(0));
    return true; // keep running
  }
}
registerProcessor("recorder", RecorderProcessor);
