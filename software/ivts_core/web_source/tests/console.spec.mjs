import { test, expect } from '@playwright/test';
import { mkdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { openConsole, connectMock, commands, readyStatus } from './mock-ros.mjs';

test('initial render and every workspace remain usable without a controller', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  for (const workspace of ['calibration', 'maintenance', 'operations']) {
    await frame.locator('#tab-' + workspace).click();
    await expect(frame.locator('#workspace-' + workspace)).toBeVisible();
    await expect(frame.locator('.workspace:not([hidden])')).toHaveCount(1);
    await expect(frame.locator('#tab-' + workspace)).toHaveAttribute('aria-selected', 'true');
  }
  await page.waitForTimeout(600);
  expect(errors).toEqual([]);
  expect(await frame.evaluate(() => __mockRos.clients.length)).toBe(0);
  expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
});

test('unavailable browser storage does not prevent the console from starting', async ({ page }) => {
  const { frame, errors } = await openConsole(page, { storageUnavailable: true });
  await frame.locator('#tab-maintenance').click();
  await expect(frame.locator('#workspace-maintenance')).toBeVisible();
  expect(errors).toEqual([]);
});

test('connection dialog cancellation and empty input do not connect', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await frame.locator('#connect-button').click();
  await expect(frame.locator('.ivts-modal-input')).toBeVisible();
  await frame.locator('.ivts-modal-btn.ghost').click();
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect(await frame.evaluate(() => __mockRos.clients.length)).toBe(0);
  await frame.locator('#connect-button').click();
  await frame.locator('.ivts-modal-input').fill('   ');
  await frame.locator('.ivts-modal-btn.primary').click();
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect(await frame.evaluate(() => __mockRos.clients.length)).toBe(0);
  expect(errors).toEqual([]);
});

test('duty input rejects invalid values and leaves cancellation unchanged', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#tab-maintenance').click();
  for (const [id, action] of [['pump-duty-value', 'SET_TITRATION_DUTY'], ['pump-mduty-value', 'SET_MAINTENANCE_DUTY']]) {
    await frame.locator('#' + id).click();
    await frame.locator('.ivts-modal-btn.ghost').click();
    await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
    expect(await commands(frame, action)).toEqual([]);
    await frame.locator('#' + id).click();
    await frame.locator('.ivts-modal-input').fill('not-a-number');
    await frame.locator('.ivts-modal-btn.primary').click();
    await expect(frame.locator('.ivts-modal-input')).toHaveCount(0);
    await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(1);
    expect(await commands(frame, action)).toEqual([]);
    await frame.locator('.ivts-modal-btn.primary').click();
    await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
    await frame.locator('#' + id).click();
    await frame.locator('.ivts-modal-input').fill('35');
    await frame.locator('.ivts-modal-btn.primary').click();
    await expect.poll(async () => (await commands(frame, action)).length).toBe(1);
    expect((await commands(frame, action))[0].duty_percent).toBe(35);
    await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  }
  expect(errors).toEqual([]);
});

test('keyboard pump arming can be cancelled and stops on window blur', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#tab-maintenance').click();
  const button = frame.locator('#pump-forward-hold');
  await button.focus();
  await button.press('Enter');
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(1);
  await frame.locator('.ivts-modal-btn.ghost').click();
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect(await commands(frame, 'START_PUMP_FORWARD')).toEqual([]);
  await button.press('Enter');
  await frame.locator('.ivts-modal-btn.primary').click();
  await expect(button).toHaveAttribute('data-armed', 'true');
  await button.focus();
  await page.keyboard.down('Enter');
  await expect.poll(async () => (await commands(frame, 'START_PUMP_FORWARD')).length).toBe(1);
  await frame.evaluate(() => window.dispatchEvent(new Event('blur')));
  await expect.poll(async () => (await commands(frame, 'STOP_PUMP_MAINTENANCE')).length).toBeGreaterThan(0);
  await page.keyboard.up('Enter');
  await expect(button).toHaveAttribute('data-pump-live', '0');
  expect(errors).toEqual([]);
});

test('leaving the maintenance workspace stops an active pump immediately', async ({ page }) => {
  const { frame } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#tab-maintenance').click();
  const button = frame.locator('#pump-forward-hold');
  await button.click();
  await frame.locator('.ivts-modal-btn.primary').click();
  await expect(button).toHaveAttribute('data-armed', 'true');
  await button.dispatchEvent('pointerdown', { pointerId: 1, button: 0 });
  await expect.poll(async () => (await commands(frame, 'START_PUMP_FORWARD')).length).toBe(1);
  await frame.evaluate(() => window.setWorkspace('operations'));
  await expect.poll(async () => (await commands(frame, 'STOP_PUMP_MAINTENANCE')).length).toBeGreaterThan(0);
});

test('manual stage cancellation never publishes START', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.evaluate(() => window.startManualMotor(1));
  await frame.locator('.ivts-modal-btn.ghost').click();
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect((await commands(frame, 'MANUAL_STAGE')).filter(command => command.command.action === 'START')).toEqual([]);
  expect(errors).toEqual([]);
});

test('disconnect clears stale status and reconnect accepts only new status', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.evaluate(() => window.disconnectSafely());
  await expect(frame.locator('#disconnect-button')).toBeDisabled();
  expect(await frame.evaluate(() => window.ivtsCoord.state)).toBe('DISCONNECTED');
  await connectMock(frame, { ...readyStatus, state: 'STOPPED_LOCKED' });
  expect(await frame.evaluate(() => window.ivtsCoord.state)).toBe('STOPPED_LOCKED');
  expect(await frame.evaluate(() => __mockRos.clients.filter(client => !client.closed).length)).toBe(1);
  expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
  expect(errors).toEqual([]);
});

test('cancel by Enter preserves the result and Tab remains inside a dialog', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await frame.locator('#connect-button').click();
  const cancel = frame.locator('.ivts-modal-btn.ghost');
  await cancel.focus();
  await cancel.press('Enter');
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect(await frame.evaluate(() => __mockRos.clients.length)).toBe(0);
  await frame.locator('#connect-button').click();
  for (let index = 0; index < 5; index++) {
    await page.keyboard.press('Tab');
    expect(await frame.evaluate(() => !!document.activeElement.closest('.ivts-modal'))).toBe(true);
  }
  await page.keyboard.press('Escape');
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  await expect(frame.locator('#connect-button')).toBeFocused();
  expect(errors).toEqual([]);
});

test('repeated dialog requests replace the previous dialog without stacking', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await frame.evaluate(() => { window.openConnectDialog(); window.openConnectDialog(); });
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(1);
  await frame.locator('.ivts-modal-btn.ghost').click();
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect(await frame.evaluate(() => __mockRos.clients.length)).toBe(0);
  expect(errors).toEqual([]);
});

test('debug mode cannot replace an established controller connection', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#btn-debug-mode').click();
  await expect(frame.locator('body')).not.toHaveClass(/debug-on/);
  expect(await frame.evaluate(() => __mockRos.clients.length)).toBe(1);
  expect(await frame.evaluate(() => __mockRos.clients[0].closed)).toBe(false);
  await expect(frame.locator('#disconnect-button')).toBeEnabled();
  expect(errors).toEqual([]);
});

test('status heartbeat loss disables new actions and stops a held pump', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#tab-maintenance').click();
  const button = frame.locator('#pump-forward-hold');
  await button.click();
  await frame.locator('.ivts-modal-btn.primary').click();
  await expect(button).toHaveAttribute('data-armed', 'true');
  await button.dispatchEvent('pointerdown', { pointerId: 1, button: 0 });
  await expect.poll(async () => (await commands(frame, 'START_PUMP_FORWARD')).length).toBe(1);
  await frame.evaluate(() => clearInterval(__mockRos.statusTimer));
  await expect.poll(async () => (await commands(frame, 'STOP_PUMP_MAINTENANCE')).length, { timeout: 6000 }).toBeGreaterThan(0);
  await expect(button).toBeDisabled();
  await expect(frame.locator('#pump-duty-value')).toBeDisabled();
  expect(errors).toEqual([]);
});

test('disconnect cancels a pending pump confirmation before reconnect', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#tab-maintenance').click();
  await frame.locator('#pump-forward-hold').click();
  await expect(frame.locator('.ivts-modal-overlay')).toBeVisible();
  await frame.evaluate(() => window.disconnectSafely());
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  await connectMock(frame);
  await expect(frame.locator('#pump-forward-hold')).not.toHaveAttribute('data-armed', 'true');
  expect(await commands(frame, 'START_PUMP_FORWARD')).toEqual([]);
  expect(errors).toEqual([]);
});

test('health text follows current state through language switches', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await frame.locator('.brand .mark').click();
  await expect(frame.locator('body')).toHaveClass(/lang-en/);
  await connectMock(frame);
  await expect(frame.locator('#control-witness')).toContainText('CONTROL LIVE');
  await frame.evaluate(() => {
    __mockRos.emit('/camera/heartbeat', { ready: true, pipeline_id: 'uvc-mjpg-720p30-analysis-720p-v2' });
    __mockRos.emit('/vision/heartbeat', 'ready=1');
  });
  await expect(frame.locator('#camera-witness')).toContainText('CAMERA LIVE');
  await expect(frame.locator('#vision-witness')).toContainText('VISION LIVE');
  await frame.locator('.brand .mark').click();
  await expect(frame.locator('body')).not.toHaveClass(/lang-en/);
  await expect(frame.locator('#control-witness')).not.toContainText('关闭');
  await frame.evaluate(() => window.disconnectSafely());
  await expect(frame.locator('#control-witness')).toContainText('未连接');
  await frame.locator('.brand .mark').click();
  await expect(frame.locator('#control-witness')).toContainText('CONTROL OFF');
  await connectMock(frame);
  await expect(frame.locator('#control-witness')).toContainText('CONTROL LIVE');
  expect(errors).toEqual([]);
});

test('built standalone console boots all workspaces and its offline simulator', async ({ page }) => {
  const standaloneHtml = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
  const { frame, errors } = await openConsole(page, { standaloneHtml });
  for (const workspace of ['operations', 'calibration', 'maintenance']) {
    await frame.locator('#tab-' + workspace).click();
    await expect(frame.locator('#workspace-' + workspace)).toBeVisible();
  }
  await frame.locator('#btn-debug-mode').click();
  await expect(frame.locator('body')).toHaveClass(/debug-on/);
  await expect(frame.locator('#disconnect-button')).toBeEnabled();
  await expect.poll(() => frame.evaluate(() => window.ivtsCoord?.state)).not.toBe('DISCONNECTED');
  await frame.locator('#btn-debug-mode').click();
  await expect(frame.locator('body')).not.toHaveClass(/debug-on/);
  await expect(frame.locator('#disconnect-button')).toBeDisabled();
  expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
  expect(errors).toEqual([]);
});

for (const width of [390, 768, 1440]) {
  test(`all workspaces, live calibration, and long dialogs fit ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    const { frame, errors } = await openConsole(page);
    async function expectPageFits() {
      await expect.poll(() => frame.evaluate(() => Math.max(document.body.scrollWidth, document.documentElement.scrollWidth) - innerWidth)).toBeLessThanOrEqual(1);
    }
    for (const workspace of ['operations', 'calibration', 'maintenance']) {
      await frame.locator('#tab-' + workspace).click();
      await expectPageFits();
      if ((width === 1440 && workspace === 'operations') || (width === 390 && workspace === 'maintenance')) {
        const directory = new URL('../.cache/ui-preview/', import.meta.url);
        mkdirSync(directory, { recursive: true });
        await page.screenshot({ path: fileURLToPath(new URL(`${workspace}-${width}.png`, directory)), fullPage: true });
      }
    }
    await connectMock(frame, {
      ...readyStatus,
      state: 'CAL_NEEDLE_TEACH',
      allowed_actions: ['CALIBRATION_TEACH_START', 'CALIBRATION_TEACH_CONFIRM'],
      stage: { reference_valid: true, reference_side: 'LEFT', estimated_x0_mm: 24, locked: true },
      calibration: { active: true, state: 'CAL_NEEDLE_TEACH', session_id: 'test-cal', phase: 'TEACH_FIRST',
        slot_cursor: 0, slot_idx: 3, slots_total: 4, slots_done: 0, target_x0_mm: 24,
        slot_sequence: [3, 2, 1, 0], taught_x0_mm: {}, reference_side: 'LEFT' },
    });
    await frame.locator('#tab-calibration').click();
    await expect(frame.locator('#cal-modal')).toBeVisible();
    await expect(frame.locator('#cal-jog-left')).toBeEnabled();
    await expectPageFits();
    await frame.locator('#tab-operations').click();
    await expect(frame.locator('#viewport')).toBeVisible();
    await expectPageFits();
    await frame.evaluate(() => { void window.openConfirm({ title: '长文本确认', body: '检查设备并确认后继续。'.repeat(100), note: '附加说明'.repeat(50) }); });
    await expect(frame.locator('.ivts-modal-overlay')).toBeVisible();
    const size = await frame.locator('.ivts-modal').boundingBox();
    expect(size.width).toBeLessThanOrEqual(width);
    expect(size.height).toBeLessThanOrEqual(900);
    await frame.locator('.ivts-modal-btn.ghost').click();
    await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
    expect(errors).toEqual([]);
  });
}
