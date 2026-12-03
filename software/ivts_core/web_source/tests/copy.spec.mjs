import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { openConsole, installMockRos, connectMock, readyStatus } from './mock-ros.mjs';

const standaloneHtml = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');

test('reviewed copy distinguishes unknown state and PWM settings from measured data', async ({ page }, testInfo) => {
  const { frame, errors } = await openConsole(page, { standaloneHtml });
  await expect(frame.locator('#alignment-card-title')).toHaveText('标定状态未知');
  await expect(frame.locator('#ready-calibration')).toHaveText('等待状态更新');
  await expect(frame.locator('#cycle-context')).not.toContainText('4号(24)');
  await expect(frame.locator('.command .safety')).toContainText('停止滑台');
  await expect(frame.locator('.command .safety')).toContainText('硬件急停');
  await frame.locator('#tab-maintenance').click();
  await expect(frame.locator('.maint-optical .metric')).toHaveCount(2);
  await expect(frame.locator('.maint-optical .metrics')).toContainText('按住运行，松开即停');
  await expect(frame.locator('.maint-optical .metrics')).not.toContainText('0.0 s');
  await expect(frame.locator('#pump-duty-card')).toContainText('滴定泵速（PWM）');
  await expect(frame.locator('#pump-duty-note')).toContainText('并非实测流量');
  await expect(frame.locator('#pump-maintenance-detail')).toContainText('不按视觉终点停泵');
  await page.screenshot({ path: testInfo.outputPath('service-zh.png'), fullPage: true });
  await frame.locator('.brand .mark').click();
  await expect(frame.locator('#pump-duty-note')).toContainText('not measured flow');
  await expect(frame.locator('.maint-optical .metrics')).toContainText('Maximum 30 s');
  await expect(frame.locator('#workspace-maintenance')).not.toContainText('Full automatic cycle');
  await page.screenshot({ path: testInfo.outputPath('service-en.png'), fullPage: true });
  expect(errors).toEqual([]);
});

test('reviewed copy keeps paused state and older controller guidance consistent', async ({ page }) => {
  const { frame, errors } = await openConsole(page, { standaloneHtml });
  await frame.evaluate(() => clearInterval(__mockRos.statusTimer));
  await frame.evaluate(installMockRos);
  await connectMock(frame, { ...readyStatus, state: 'IDLE', cycle_paused: true, current_side: 'LEFT', active_slot: 1,
    stage: { reference_valid: true, reference_side: 'LEFT', estimated_x0_mm: 151.75, locked: true } });
  for (const [slot, number, position] of [[0, 1, 216], [1, 2, 152], [2, 3, 88], [3, 4, 24]]) {
    const label = frame.locator(`#cal-slot-map [data-slot="${slot}"]`);
    await expect(label).toContainText(`${number}号瓶`);
    await expect(label).toContainText(`${position}mm`);
  }
  await expect(frame.locator('#cycle-context')).toContainText('流程已暂停');
  await expect(frame.locator('#cycle-context')).not.toContainText('可开始循环');
  await expect(frame.locator('#cycle-context')).not.toContainText('152mm');
  await expect(frame.locator('#align-metric')).toContainText('151.75 mm');
  await expect(frame.locator('#ready-start')).toHaveText('流程已暂停');
  await frame.evaluate(() => __mockRos.emit('/coordinator/prompt', '第1/4孔 2号瓶 人工示教：对照针头与瓶口点动，使瓶口中心对准针头正下方后确认“记住针下位置”。'));
  await expect(frame.locator('#coord-prompt-main')).toContainText('瓶底圆心对准十字丝');
  await expect(frame.locator('#coord-prompt-main')).toContainText('瓶口位于针头正下方');
  await frame.locator('.brand .mark').click();
  await expect(frame.locator('#coord-prompt-main')).toContainText('crosshair');
  await expect(frame.locator('#coord-prompt-main')).not.toContainText(/[\u3400-\u9fff]/);
  await expect(frame.locator('#cycle-context')).toContainText('Run paused');
  await frame.evaluate(() => __mockRos.emit('/coordinator/prompt', '示教标定进行中不适用停止滴定；请退出标定，或使用标定工作区的软件全停。'));
  await expect(frame.locator('#coord-prompt-main')).toContainText('Disable Actuators');
  await expect(frame.locator('#coord-prompt-main')).not.toContainText('software stop in the calibration workspace');
  expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
  expect(errors).toEqual([]);
});
