// Fifteen seconds of CPU samples from the authorized developer WebView.
// Writes JSON to stdout; callers choose the verified external evidence file.
const endpoint = new URL(process.argv[2]);
if (endpoint.protocol !== 'http:' || !['127.0.0.1', 'localhost'].includes(endpoint.hostname)) {
  throw Error('Local authorized ADB forward required');
}
const pages = await fetch(new URL('/json/list', endpoint)).then(r => r.json());
const page = pages.find(p => p.type === 'page' && p.url.startsWith('http://127.0.0.1:'));
if (!page) throw Error('Developer page unavailable');
const url = new URL(page.webSocketDebuggerUrl);
url.hostname = endpoint.hostname;
url.port = endpoint.port;
const socket = new WebSocket(url);
await new Promise((resolve, reject) => {
  socket.addEventListener('open', resolve, {once: true});
  socket.addEventListener('error', reject, {once: true});
});
let next = 0;
const pending = new Map();
socket.addEventListener('message', event => {
  const message = JSON.parse(event.data), item = pending.get(message.id);
  if (!item) return;
  pending.delete(message.id);
  clearTimeout(item.timer);
  if (message.error) item.reject(Error(JSON.stringify(message.error)));
  else item.resolve(message.result);
});
function command(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++next;
    const timer = setTimeout(() => { pending.delete(id); reject(Error(method + ' timed out')); }, 8000);
    pending.set(id, {resolve, reject, timer});
    socket.send(JSON.stringify({id, method, params}));
  });
}
try {
  const response = await command('Runtime.evaluate', {
    expression: "({hidden:document.hidden,native:window.HongguoNativePlaybackAdapter.nativeDiagnostics()})",
    returnByValue: true,
  });
  if (response.exceptionDetails) throw Error('Playback metadata evaluation failed');
  const metadata = response.result.value;
  if (metadata.hidden || metadata.native.state !== 'playing') throw Error('Foreground playback required');
  await command('Profiler.enable');
  await command('Profiler.start');
  try {
    await new Promise(resolve => setTimeout(resolve, 15000));
    const result = await command('Profiler.stop');
    process.stdout.write(JSON.stringify({metadata, profile: result.profile}) + '\n');
  } finally {
    await command('Profiler.disable');
  }
} finally {
  socket.close();
}
