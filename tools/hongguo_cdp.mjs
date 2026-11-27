// Read a JSON {endpoint, expression} request from stdin and evaluate it in the
// isolated developer WebView. Runtime evaluation only; no image/recording API.
import fs from 'node:fs';

const request = JSON.parse(fs.readFileSync(0, 'utf8'));
const endpoint = new URL(request.endpoint);
if (!['127.0.0.1', 'localhost'].includes(endpoint.hostname) || endpoint.protocol !== 'http:') {
  throw new Error('Only a local, authorized ADB forward is supported');
}
const pages = await fetch(new URL('/json/list', endpoint), {signal: AbortSignal.timeout(6000)}).then(r => r.json());
const page = pages.find(p => p.type === 'page' && p.url?.startsWith('http://127.0.0.1:'));
if (!page?.webSocketDebuggerUrl) throw new Error('Developer page is not ready');
const websocketURL = new URL(page.webSocketDebuggerUrl);
websocketURL.hostname = endpoint.hostname;
websocketURL.port = endpoint.port;
const socket = new WebSocket(websocketURL);
const result = await new Promise((resolve, reject) => {
  const timeout = setTimeout(() => reject(new Error('Developer evaluation timed out')), 12000);
  socket.addEventListener('error', () => { clearTimeout(timeout); reject(new Error('Developer socket failed')); });
  socket.addEventListener('open', () => socket.send(JSON.stringify({id: 1, method: 'Runtime.evaluate', params: {
    expression: request.expression, returnByValue: true, awaitPromise: true,
  }})));
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data);
    if (message.id !== 1) return;
    clearTimeout(timeout);
    if (message.error || message.result?.exceptionDetails) reject(new Error(JSON.stringify(message.error || message.result.exceptionDetails)));
    else resolve(message.result?.result?.value);
  });
});
socket.close();
console.log(JSON.stringify(result));
