// Offline Telugu voice (eSpeak NG, GPL-3.0-or-later, installed by npm).
// All speech text stays on this device; the worker only loads local app assets.
import ESpeakNG from 'espeak-ng';
import wasmUrl from 'espeak-ng/dist/espeak-ng.wasm?url';

self.onmessage = async ({data}) => {
  const text = typeof data?.text === 'string' ? data.text.trim() : '';
  if (!text || text.length > 2500) {
    self.postMessage({ok:false, error:'Invalid speech text'});
    return;
  }
  try {
    const instance = await ESpeakNG({
      locateFile: (name) => name.endsWith('.wasm') ? wasmUrl : name,
      arguments: ['-v', 'te', '-s', '128', '-g', '5', '-w', 'speech.wav', '--', text],
      print: () => {},
      printErr: () => {},
    });
    const bytes = Uint8Array.from(instance.FS.readFile('speech.wav'));
    if (bytes.length <= 44 || String.fromCharCode(...bytes.slice(0, 4)) !== 'RIFF') {
      throw new Error('No audio generated');
    }
    self.postMessage({ok:true, wav:bytes.buffer}, [bytes.buffer]);
  } catch (error) {
    self.postMessage({ok:false, error:String(error?.message || error)});
  }
};
