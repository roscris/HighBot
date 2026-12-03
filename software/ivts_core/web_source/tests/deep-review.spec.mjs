import { test, expect } from '@playwright/test';
import { openConsole, connectMock, readyStatus, commands } from './mock-ros.mjs';

test('unacknowledged manual stage start is stopped and can be retried', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#tab-operations').click();
  const drawer = frame.locator('details.drawer:has(#manual-forward)');
  if (!(await drawer.evaluate(element => element.open))) await drawer.locator('summary').click();
  async function start() {
    await frame.locator('#manual-forward').click();
    await frame.locator('.ivts-modal-btn.primary').click();
    await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  }
  await start();
  await expect.poll(async () => (await commands(frame, 'MANUAL_STAGE')).filter(c => c.command?.action === 'START').length).toBe(1);
  await expect.poll(async () => (await commands(frame, 'MANUAL_STAGE')).filter(c => c.command?.action === 'STOP').length).toBeGreaterThan(0);
  await start();
  await expect.poll(async () => (await commands(frame, 'MANUAL_STAGE')).filter(c => c.command?.action === 'START').length).toBe(2);
  await frame.evaluate(() => window.stopManualMotor());
  expect(errors).toEqual([]);
});

test('keyboard pump hold stops when Tab moves focus away', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('#tab-maintenance').click();
  const button = frame.locator('#pump-forward-hold');
  await button.click();
  await frame.locator('.ivts-modal-btn.primary').click();
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  await expect(button).toHaveAttribute('data-armed', 'true');
  await button.focus();
  await page.keyboard.down('Space');
  await expect.poll(async () => (await commands(frame, 'START_PUMP_FORWARD')).length).toBe(1);
  await page.keyboard.press('Tab');
  await page.keyboard.up('Space');
  await expect.poll(async () => (await commands(frame, 'STOP_PUMP_MAINTENANCE')).length).toBeGreaterThan(0);
  expect(errors).toEqual([]);
});

test('stale controller feedback is not shown as live pump or stage data', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame, { ...readyStatus, state: 'IDLE', stage: {
    reference_valid: true, reference_side: 'LEFT', estimated_x0_mm: 151.75,
    manual_running: false, locked: true, busy: false },
  });
  await expect(frame.locator('#align-metric')).toContainText('151.75');
  await frame.evaluate(() => clearInterval(__mockRos.statusTimer));
  await expect(frame.locator('#control-witness')).toContainText('未更新', { timeout: 6000 });
  await expect(frame.locator('#align-metric')).not.toHaveClass('good');
  await expect(frame.locator('#pump-status')).not.toHaveClass('good');
  await expect(frame.locator('#ready-reference')).not.toContainText('有效');
  await frame.locator('#tab-calibration').click();
  await expect(frame.locator('#manual-motion-state')).not.toContainText('已停止');
  await frame.locator('.brand .mark').click();
  await expect(frame.locator('#ready-reference')).toHaveText('Reference status unknown');
  await expect(frame.locator('#pump-status')).toHaveText('Pump status stale');
  expect(errors).toEqual([]);
});

test('English fault paths translate causes and distinguish stop requests from feedback', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  await frame.locator('.brand .mark').click();
  for (const [reason, expected] of [
    ['滴定联锁失效: 滑台状态已超时 5.0s', 'Titration interlock failed: Stage status timed out 5.0 s ago'],
    ['开泵前安全复检失败: 滑台未保持停止锁定', 'Pre-pump safety check failed'],
    ['水泵驱动故障: start_output_failed', 'Pump driver fault: start_output_failed'],
    ['直线滑台运动超过 45.0s 未完成', 'Stage motion did not complete within 45.0 s'],
    ['针头示教点动未完成: ABORTED driver_error', 'Needle teach jog did not complete: ABORTED driver_error'],
    ['已发送停泵命令，但未在限定时间内收到水泵关闭反馈', 'no stopped feedback arrived before the timeout'],
  ]) {
    const prompt = `故障：${reason}。已发送泵与滑台停止命令，流程已锁定。确认设备停止后检查故障；恢复前重新确认左/右物理端参考。`;
    await frame.evaluate(value => __mockRos.emit('/coordinator/prompt', value), prompt);
    await expect(frame.locator('#coord-prompt-main')).toContainText(expected);
    await expect(frame.locator('#coord-prompt-main')).toContainText('stop commands sent');
    await expect(frame.locator('#coord-prompt-main')).not.toContainText(/[\u3400-\u9fff]/);
  }
  expect(errors).toEqual([]);
});

test('malformed nested status never poisons the renderer or enables actions', async ({ page }) => {
  const { frame, errors } = await openConsole(page);
  await connectMock(frame);
  const before = await frame.evaluate(() => window.ivtsCoord);
  for (const field of ['stage', 'pump', 'alignment', 'calibration', 'action_blockers']) {
    await frame.evaluate(({ before, field }) => __mockRos.status({ ...before, [field]: 'invalid' }), { before, field });
    await page.waitForTimeout(80);
    expect(await frame.evaluate(() => window.ivtsCoord)).toEqual(before);
  }
  expect(errors).toEqual([]);
});

for (const width of [390, 1024, 1366]) {
  test(`Chinese and English active workspaces keep controls readable at ${width}px`, async ({ page }, testInfo) => {
    test.setTimeout(45_000);
    await page.setViewportSize({ width, height: 768 });
    const { frame, errors } = await openConsole(page);
    await connectMock(frame, { ...readyStatus, state: 'CAL_NEEDLE_TEACH',
      allowed_actions: ['CALIBRATION_TEACH_JOG', 'CALIBRATION_TEACH_CONFIRM'],
      stage: { reference_valid: true, reference_side: 'LEFT', estimated_x0_mm: 151.75, locked: true, busy: false },
      calibration: { active: true, state: 'CAL_NEEDLE_TEACH', session_id: 'layout', phase: 'TEACH_FIRST',
        slot_cursor: 0, slot_idx: 1, slots_total: 4, slots_done: 0, target_x0_mm: 152,
        slot_sequence: [1, 0, 2, 3], taught_x0_mm: {}, reference_side: 'LEFT' },
    });
    for (const language of ['zh', 'en']) {
      if (language === 'en') await frame.locator('.brand .mark').click();
      for (const workspace of ['operations', 'calibration', 'maintenance']) {
        await frame.locator('#tab-' + workspace).click();
        await expect.poll(() => frame.evaluate(() => Math.max(document.body.scrollWidth, document.documentElement.scrollWidth) - innerWidth)).toBeLessThanOrEqual(1);
        await expect.poll(() => frame.evaluate(() => [...document.querySelectorAll('button')]
          .filter(button => button.checkVisibility() && button.scrollWidth > button.clientWidth + 2)
          .map(button => ({ id: button.id, text: button.innerText, width: button.clientWidth, needed: button.scrollWidth })))).toEqual([]);
        if (language === 'en') {
          await expect.poll(() => frame.evaluate(() => document.body.innerText.match(/[\u3400-\u9fff]+/g) || [])).toEqual([]);
        }
        if (workspace === 'calibration') {
          for (const id of ['cal-jog-left', 'cal-jog-right', 'cal-teach-confirm']) {
            await frame.locator('#' + id).click({ trial: true });
          }
          await page.screenshot({ path: testInfo.outputPath(`calibration-${language}-${width}.png`), fullPage: true });
        }
      }
    }
    expect(errors).toEqual([]);
  });
}
