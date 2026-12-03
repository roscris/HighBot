import { test, expect } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { openConsole } from './mock-ros.mjs';

// Continuous simulator frames would otherwise produce thousands of redundant
// trace JPEGs. Keep DOM/action traces plus explicit screenshots at each milestone.
test.use({ trace: { mode: 'retain-on-failure', screenshots: false } });

// This suite drives the application's own simulator through the real UI. It never
// injects readyStatus, calls applyCoordinatorStatus, or changes the SIM state.
const state = frame => frame.evaluate(() => window.ivtsCoord);
const sent = (frame, action) => frame.evaluate(action => window.__debugPublished.filter(item => item.name === '/web/command' && item.payload?.action === action).map(item => item.payload), action);

async function screenshot(page, name) {
  const directory = process.env.IVTS_PREVIEW_DIR || '.cache/simulator';
  mkdirSync(directory, { recursive: true });
  await page.screenshot({ path: join(directory, name + '.png'), fullPage: true });
}

async function acceptDialog(frame) {
  await expect(frame.locator('.ivts-modal-overlay')).toBeVisible();
  await frame.locator('.ivts-modal-btn.primary').click();
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
}

async function frameSnapshot(frame) {
  return frame.evaluate(() => {
    const canvas = document.getElementById('debug-sim-canvas');
    const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
    let hash = 2166136261;
    for (let offset = 0; offset < pixels.length; offset += 16) hash = Math.imul(hash ^ pixels[offset], 16777619);
    return { hash: hash >>> 0, x: window.ivtsCoord.stage.estimated_x0_mm,
      paintedX: Number(canvas.dataset.stageX), slotCenters: JSON.parse(canvas.dataset.slotCenters || 'null'),
      moving: window.ivtsCoord.stage.busy, width: canvas.width, height: canvas.height };
  });
}

async function expectStopped(frame, page) {
  // The stop command publishes synchronously; waiting for the old animation's
  // timeout here would hide the exact "keeps moving after stop" regression.
  expect((await state(frame)).stage.busy).toBe(false);
  // Let the status publisher and one canvas frame settle after the stop command.
  await page.waitForTimeout(250);
  const before = await frameSnapshot(frame);
  await page.waitForTimeout(1100);
  const after = await frameSnapshot(frame);
  expect(after.x).toBeCloseTo(before.x, 5);
  expect(Number.isFinite(before.paintedX)).toBe(true);
  expect(after.paintedX).toBeCloseTo(before.paintedX, 5);
  expect(after.slotCenters).toEqual(before.slotCenters);
  expect((await state(frame)).pump.feedback_running).toBe(false);
}

async function startDebugCalibration(page, side) {
  const { frame, errors } = await openConsole(page);
  await frame.locator('#btn-debug-mode').click();
  await expect(frame.locator('body')).toHaveClass(/debug-on/);
  await frame.evaluate(() => {
    window.__debugPublished = [];
    const original = ROSLIB.Topic.prototype.publish;
    ROSLIB.Topic.prototype.publish = function(message) {
      let payload;
      try { payload = JSON.parse(message.data); } catch { payload = message.data; }
      window.__debugPublished.push({ name: this.name, payload });
      return original.call(this, message);
    };
  });
  await expect(frame.locator('#btn-sys-on')).toBeEnabled();
  await frame.locator('#btn-sys-on').click();
  await expect.poll(async () => (await state(frame)).system_active).toBe(true);
  await expect(frame.locator('#camera-witness')).toContainText('29.7');
  await frame.locator(side === 'LEFT' ? '#guide-left' : '#guide-right').click();
  await frame.locator(side === 'LEFT' ? '#ref-left' : '#ref-right').click();
  await acceptDialog(frame);
  await expect.poll(async () => (await state(frame)).state).toBe('IDLE');
  expect((await state(frame)).stage.reference_side).toBe(side);
  expect((await state(frame)).stage.estimated_x0_mm).toBe(side === 'LEFT' ? 0 : 240);
  await frame.locator('#tab-calibration').click();
  await expect(frame.locator('#cal-start')).toBeEnabled();
  await frame.locator('#cal-start').click();
  await expect.poll(async () => (await state(frame)).state, { timeout: 6000 }).toBe('CAL_WAIT_LOAD');
  await expect(frame.locator('#cal-load-ack')).toBeVisible();
  return { frame, errors };
}

for (const side of ['LEFT', 'RIGHT']) {
  test(`built-in debug ${side}: load both ends, teach four slots, run/pause/resume/stop`, async ({ page }, testInfo) => {
    test.setTimeout(90_000);
    const { frame, errors } = await startDebugCalibration(page, side);
    const firstLoad = (await state(frame)).calibration;
    const sequence = side === 'LEFT' ? [1, 0, 2, 3] : [2, 3, 1, 0];
    expect(firstLoad.slot_sequence).toEqual(sequence);
    const taught = {};
    let sessionId;
    let firstToken;

    for (let cursor = 0; cursor < 4; cursor++) {
      if (cursor === 0 || cursor === 2) {
        await test.step(`confirm ${cursor === 0 ? 'first' : 'opposite'} end bottle loading`, async () => {
          await expect.poll(async () => (await state(frame)).state).toBe('CAL_WAIT_LOAD');
          const before = (await state(frame)).calibration;
          await screenshot(page, `${side.toLowerCase()}-${cursor === 0 ? 'first' : 'second'}-load`);
          await testInfo.attach(`load-contract-${cursor}.json`, { body: JSON.stringify(before, null, 2), contentType: 'application/json' });
          const fromX = (await state(frame)).stage.estimated_x0_mm;
          await frame.locator('#cal-load-ack').click();
          await page.waitForTimeout(180);
          const mid = await frameSnapshot(frame);
          const targetX = before.target_x0_mm;
          expect(Number.isFinite(mid.paintedX), 'The displayed canvas must publish its actual rendered coordinate.').toBe(true);
          expect(mid.paintedX).toBeGreaterThan(Math.min(fromX, targetX));
          expect(mid.paintedX).toBeLessThan(Math.max(fromX, targetX));
          await page.waitForTimeout(150);
          const next = await frameSnapshot(frame);
          expect(Math.abs(next.paintedX - fromX)).toBeGreaterThan(Math.abs(mid.paintedX - fromX));
          expect(next.hash).not.toBe(mid.hash);
          await expect.poll(async () => (await state(frame)).state,
            { message: 'Clicking the real load confirmation must leave CAL_WAIT_LOAD; check session_id and load_ack in the attached status.', timeout: 5000 }).toBe('CAL_NEEDLE_TEACH');
          expect(before.session_id).toEqual(expect.any(String));
          expect(before.session_id.length).toBeGreaterThan(0);
          expect(before.load_ack).toEqual(expect.any(String));
          expect(before.load_ack.length).toBeGreaterThan(0);
          if (cursor === 0) { sessionId = before.session_id; firstToken = before.load_ack; }
          else { expect(before.session_id).toBe(sessionId); expect(before.load_ack).not.toBe(firstToken); }
          const command = (await sent(frame, 'CALIBRATION_ACK_LOADED')).at(-1);
          expect(command.calibration_session_id).toBe(before.session_id);
          expect(command.ack_token).toBe(before.load_ack);
          expect(command.schema).toBe(1);
          expect(command.session).toEqual(expect.any(String));
        });
      }
      await test.step(`jog and teach slot ${sequence[cursor]}`, async () => {
        await expect.poll(async () => (await state(frame)).state).toBe('CAL_NEEDLE_TEACH');
        const current = (await state(frame)).calibration;
        expect(current.slot_cursor).toBe(cursor);
        expect(current.slot_idx).toBe(sequence[cursor]);
        await expect(frame.locator('#cal-jog-right')).toBeEnabled();
        const before = await frameSnapshot(frame);
        expect(before.width).toBe(1280);
        expect(before.height).toBe(720);
        const center = before.slotCenters.find(item => item.slot === sequence[cursor]);
        expect(center.loaded).toBe(true);
        expect(center.x).toBeCloseTo(610, 1);
        expect(center.y).toBeCloseTo(488, 1);
        await frame.locator('#cal-jog-right').dispatchEvent('pointerdown',{button:0,pointerId:1});
        await expect(frame.locator('#cal-teach-stop')).toBeEnabled();
        if (cursor === 0) {
          // A stop during the 450 ms pulse must freeze the remaining animation.
          // Dispatch the actual button click without spending the whole short
          // pulse waiting for the decorative hover transition to stabilize.
          await frame.locator('#cal-teach-stop').dispatchEvent('click');
          await expectStopped(frame, page);
          expect((await state(frame)).stage.estimated_x0_mm).toBeLessThan(before.x + 1.0);
        } else {
          await page.waitForTimeout(450);
          await frame.locator('#cal-jog-right').dispatchEvent('pointerup',{button:0,pointerId:1});
          await expect.poll(async () => (await state(frame)).state).toBe('CAL_NEEDLE_TEACH');
          const after = await frameSnapshot(frame);
          expect(after.x).toBeGreaterThan(before.x);
          expect(after.x - before.x).toBeLessThan(1.0);
          expect(after.hash).not.toBe(before.hash);
        }
        taught[String(sequence[cursor])] = (await state(frame)).stage.estimated_x0_mm;
        await screenshot(page, `${side.toLowerCase()}-teach-${cursor + 1}`);
        await frame.locator('#cal-teach-confirm').click();
        await acceptDialog(frame);
      });
    }
    await expect.poll(async () => (await state(frame)).state).toBe('IDLE');
    const saved = await state(frame);
    expect(saved.alignment.source).toBe('file');
    expect(saved.alignment.calibrated).toBe(true);
    expect(saved.loaded_slots).toEqual([true, true, true, true]);
    for (const [slot, position] of Object.entries(taught)) expect(saved.alignment.slot_taught_x0_mm[slot]).toBeCloseTo(position, 2);
    expect((await sent(frame, 'CALIBRATION_TEACH_CONFIRM')).length).toBe(4);

    await test.step('run to the first taught position, pause while moving and resume', async () => {
      await frame.locator('#tab-operations').click();
      await expect(frame.locator('#cycle-start')).toBeEnabled();
      await frame.locator('#cycle-start').click();
      await expect.poll(async () => (await state(frame)).state).toBe('POSITION_SAMPLE');
      await frame.locator('#cycle-pause').click();
      await expect.poll(async () => (await state(frame)).cycle_paused).toBe(true);
      await expectStopped(frame, page);
      await screenshot(page, `${side.toLowerCase()}-paused`);
      await frame.locator('#cycle-resume').click();
      await expect.poll(async () => (await state(frame)).state).toBe('TITRATING');
      const titrating = await state(frame);
      const firstSlot = side === 'LEFT' ? 3 : 0;
      expect(titrating.active_slot).toBe(firstSlot);
      expect(titrating.stage.estimated_x0_mm).toBeCloseTo(taught[String(firstSlot)], 2);
      expect(titrating.pump.feedback_running).toBe(true);
      const first = await frameSnapshot(frame);
      await page.waitForTimeout(300);
      expect((await frameSnapshot(frame)).hash).not.toBe(first.hash);
      await screenshot(page, `${side.toLowerCase()}-titrating`);
    });

    await test.step('stop titration and confirm the simulator remains stopped', async () => {
      await frame.locator('#auth-stop').click();
      // The reset offer is optional, but dismissing it must not move the stage.
      await expect.poll(async () => (await state(frame)).state).toBe('IDLE');
      await expect(frame.locator('.ivts-modal-overlay')).toBeVisible();
      await page.keyboard.press('Escape');
      await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
      await expectStopped(frame, page);
      const final = await state(frame);
      expect(final.stage.reference_valid).toBe(true);
      expect(final.alignment.source).toBe('file');
      expect(final.cycle_running).toBe(false);
      await screenshot(page, `${side.toLowerCase()}-stopped`);
    });
    await test.step('global stop interrupts a reset and its pending completion callback', async () => {
      // Start a new actual run before requesting its stop/working-end chooser.
      // An idle stop deliberately no longer opens an unrelated movement dialog.
      await frame.locator('#cycle-start').click();
      await expect.poll(async () => (await state(frame)).state).toBe('TITRATING');
      await frame.locator('#auth-stop').click();
      await expect(frame.locator('.ivts-modal-overlay')).toBeVisible();
      await frame.locator('.ivts-modal-actions').getByRole('button', { name: side === 'LEFT' ? '移至右工作端' : '移至左工作端', exact: true }).click();
      await expect.poll(async () => (await state(frame)).state).toBe('STAGE_RESET');
      await page.waitForTimeout(150);
      expect((await state(frame)).stage.busy).toBe(true);
      // The current UI exposes stop-titration; inject only its existing global
      // stop signal here to test the independent ABORT path. SIM is never changed.
      await frame.evaluate(() => window.publishCommand('ABORT'));
      await expectStopped(frame, page);
      expect((await state(frame)).stage.reference_valid).toBe(false);
      expect((await state(frame)).state).not.toBe('IDLE');
      await screenshot(page, `${side.toLowerCase()}-global-stop`);
    });
    expect(await frame.evaluate(() => __mockRos.clients.length)).toBe(0);
    expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
    expect(errors).toEqual([]);
  });
}
