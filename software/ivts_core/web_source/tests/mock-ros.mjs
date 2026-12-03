// Every frame gets this mock before application scripts. No physical equipment is used.
export function installMockRos() {
  const state = window.__mockRos = {
    clients: [], topics: [], published: [], sockets: [], autoConnect: true,
  };
  window.WebSocket = class ForbiddenWebSocket {
    constructor(url) {
      state.sockets.push(String(url));
      throw new Error('Tests prohibit real WebSocket connections: ' + url);
    }
  };
  class Ros {
    constructor(options) {
      this.url = options?.url;
      this.handlers = {};
      this.closed = false;
      state.clients.push(this);
      setTimeout(() => { if (state.autoConnect && !this.closed) this.emit('connection'); }, 5);
    }
    on(event, callback) { (this.handlers[event] ||= []).push(callback); }
    emit(event, data) { for (const callback of this.handlers[event] || []) callback(data); }
    close() { if (!this.closed) { this.closed = true; this.emit('close'); } }
  }
  class Topic {
    constructor(options) { Object.assign(this, options); this.callbacks = []; state.topics.push(this); }
    subscribe(callback) { this.callbacks.push(callback); }
    unsubscribe() { this.callbacks = []; }
    publish(message) {
      let payload;
      try { payload = JSON.parse(message.data); } catch { payload = message.data; }
      state.published.push({ name: this.name, payload, url: this.ros?.url });
      if (payload?.action === 'DISCONNECT') {
        state.status({ schema: 1, state: 'DISCONNECTED', system_active: false, allowed_actions: [],
          stage: { busy: false }, pump: { feedback_running: false },
          disconnect_ack: { request_id: payload.request_id, session: payload.session, stopped: true } });
      }
    }
  }
  state.emit = (name, value, client = state.clients.at(-1)) => {
    const data = typeof value === 'string' ? value : JSON.stringify(value);
    for (const topic of state.topics) {
      if (topic.name === name && topic.ros === client && !client.closed) {
        for (const callback of topic.callbacks) callback({ data });
      }
    }
  };
  state.status = value => { state.latestStatus = value; state.emit('/coordinator/status', value); };
  state.statusTimer = setInterval(() => {
    if (state.latestStatus && state.clients.at(-1)) state.emit('/coordinator/status', state.latestStatus);
  }, 200);
  window.ROSLIB = { Ros, Topic, Message: class Message { constructor(value) { Object.assign(this, value); } } };
}

export const readyStatus = {
  schema: 1, state: 'REFERENCE_REQUIRED', system_active: true,
  allowed_actions: ['START_PUMP_FORWARD', 'START_PUMP_TITRATE_TEST', 'CONFIRM_REFERENCE', 'SET_TITRATION_DUTY', 'SET_MAINTENANCE_DUTY', 'SET_POST_TITRATE_S'],
  action_blockers: {}, stage: { reference_valid: false, busy: false, manual_running: false },
  pump: { ready: true, feedback_running: false, titration_duty_percent: 20, maintenance_duty_percent: 60 },
  pump_maintenance: { active: false }, alignment: { calibrated: false }, calibration: { active: false },
};

export async function openConsole(page, options = {}) {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(installMockRos);
  if (options.storageUnavailable) {
    await page.addInitScript(() => {
      Storage.prototype.getItem = Storage.prototype.setItem = () => { throw new DOMException('Storage unavailable', 'SecurityError'); };
    });
  }
  // Vite and the application's static files are the only real network requests allowed.
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (options.standaloneHtml && url.pathname === '/standalone-smoke.html') {
      return route.fulfill({ contentType: 'text/html', body: options.standaloneHtml });
    }
    if (/roslib.*\.js/.test(url.pathname)) {
      return route.fulfill({ contentType: 'application/javascript', body: `(${installMockRos.toString()})();` });
    }
    if (url.hostname === '127.0.0.1' && url.port === '4175') return route.continue();
    return route.fulfill({ status: 200, body: '', contentType: 'text/plain' });
  });
  await page.goto(options.standaloneHtml ? '/standalone-smoke.html' : '/');
  const iframe = options.standaloneHtml ? null : await page.locator('iframe').elementHandle();
  const frame = iframe ? await iframe.contentFrame() : page.mainFrame();
  await frame.locator('#tab-operations').waitFor();
  await frame.waitForFunction(() => typeof window.openConnectDialog === 'function');
  return { frame, errors };
}

export async function connectMock(frame, status = readyStatus) {
  await frame.evaluate(() => {
    document.getElementById('controller-host').value = 'mock-controller.invalid';
    void window.connect();
  });
  await frame.waitForFunction(() => __mockRos.topics.some(topic => topic.name === '/coordinator/status' && topic.callbacks.length));
  await frame.evaluate(value => __mockRos.status(value), status);
  await frame.waitForFunction(() => window.ivtsCoord?.system_active);
}

export async function commands(frame, action) {
  return frame.evaluate(action => __mockRos.published.filter(item => item.name === '/web/command' && (!action || item.payload?.action === action)).map(item => item.payload), action);
}
