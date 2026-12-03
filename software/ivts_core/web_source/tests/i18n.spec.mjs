import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { openConsole, installMockRos, connectMock, readyStatus, commands } from './mock-ros.mjs';

const standaloneHtml = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const cjk = /[\u3400-\u9fff]/;

async function expectEnglish(frame) {
  await expect.poll(() => frame.evaluate(() => {
    const text = [document.title, document.body.innerText];
    for (const element of document.querySelectorAll('[title],[aria-label],[placeholder],[alt]')) {
      if (!element.checkVisibility()) continue;
      for (const name of ['title', 'aria-label', 'placeholder', 'alt']) text.push(element.getAttribute(name) || '');
    }
    return text.filter(value => /[\u3400-\u9fff]/.test(value));
  })).toEqual([]);
  await expect(frame.locator('html')).toHaveAttribute('lang', 'en');
}

for (const standalone of [false, true]) {
  const label = standalone ? 'standalone' : 'React iframe';

  test(`English ${label}: renamed actuator messages and nested runtime prompts`, async ({ page }) => {
    const { frame, errors } = await openConsole(page, standalone ? { standaloneHtml } : {});
    await frame.locator('.brand .mark').click();
    await expectEnglish(frame);
    await expect(page).toHaveTitle('IVTS Optical Titration Console');
    // The standalone file embeds real roslib; replace it before connecting.
    await frame.evaluate(() => clearInterval(window.__mockRos.statusTimer));
    await frame.evaluate(installMockRos);
    await connectMock(frame);
    const drawer = frame.locator('details.drawer:has(#manual-forward)');
    if (!(await drawer.evaluate(element => element.open))) await drawer.locator('summary').click();
    await expectEnglish(frame);
    await expect(frame.locator('.manual-copy')).toContainText('Teaching has its own speed slider.');
    await expect(frame.locator('#guide-left')).toHaveAttribute('title', 'Left when facing the device; bottom of the current live view');
    await expect(frame.locator('#guide-right')).toHaveAttribute('title', 'Right when facing the device; top of the current live view');

    for (const [source, english] of [
      ['控制链路已连接，等待执行器与摄像头状态。', 'Control link connected; awaiting actuator and camera status.'],
      ['请等待执行器状态恢复后再启用', 'Wait for actuator status to recover before enabling actuators'],
      ['执行器状态未建立或已过期，请等待新状态。', 'Actuator status is unavailable or stale. Wait for a fresh update.'],
      ['执行器状态未建立或已过期，启动操作已锁定', 'Actuator status is unavailable or stale; starting is disabled'],
      ['执行器状态过期', 'Actuator status stale'],
      ['执行器状态 STOPPED_LOCKED 不允许启动', 'The actuator state STOPPED_LOCKED does not allow starting'],
      ['滑台状态 运动中', 'Stage status Moving'],
      ['泵不可用 · 执行器状态未建立或已过期，请等待新状态。', 'Pump unavailable · Actuator status is unavailable or stale. Wait for a fresh update.'],
      ['视觉故障：摄像头未就绪：等待执行器状态', 'Vision fault: Camera not ready: Waiting for actuator status'],
    ]) {
      await frame.evaluate(value => __mockRos.emit('/coordinator/prompt', value), source);
      await expect(frame.locator('#coord-prompt-main')).toHaveText(english);
    }
    for (const workspace of ['maintenance', 'calibration', 'operations']) {
      await frame.locator('#tab-' + workspace).click();
      await expectEnglish(frame);
    }
    await frame.locator('.brand .mark').click();
    await expect(frame.locator('#coord-prompt-main')).toHaveText('视觉故障：摄像头未就绪：等待执行器状态');
    await expect(page).toHaveTitle('IVTS 光学滴定控制台');
    await frame.locator('.brand .mark').click();
    await expectEnglish(frame);
    expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
    expect(errors).toEqual([]);
  });

  test(`English ${label}: operator directions, teaching slider and both travel-limit dialogs`, async ({ page }, testInfo) => {
    test.setTimeout(30_000);
    const { frame, errors } = await openConsole(page, standalone ? { standaloneHtml } : {});
    await frame.locator('.brand .mark').click();
    await frame.evaluate(() => clearInterval(window.__mockRos.statusTimer));
    await frame.evaluate(installMockRos);
    await connectMock(frame, { ...readyStatus, allowed_actions:[...readyStatus.allowed_actions, 'CONFIRM_LEFT_REFERENCE', 'CONFIRM_RIGHT_REFERENCE'] });
    for (const side of ['left', 'right']) {
      await frame.locator('#guide-' + side).click();
      await frame.locator('#ref-' + side).click();
      await expect(frame.locator('.ivts-modal-overlay')).toContainText(`the ${side} physical stop at X=${side === 'left' ? 0 : 240}`);
      await expectEnglish(frame);
      await page.keyboard.press('Escape');
      await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
    }
    expect(await commands(frame, 'CONFIRM_REFERENCE')).toEqual([]);
    for (const [source, english] of [
      ['左右定义已更新，请刷新控制页；旧页面不能发送滑台操作。', 'The left/right convention has changed. Reload the control page; the old page cannot send stage commands.'],
      ['已请求停止示教移动，等待滑台停稳锁定。', 'Teaching stop requested; waiting for the stage to stop and lock.'],
      ['拒绝针头移动：滑台参考、位置或运动状态无效。', 'Teach motion refused: the stage reference, position or motion state is invalid.'],
      ['请先松开方向键并等待滑台停稳，再记录本孔。', 'Release the direction button and wait for the stage to stop before recording this slot.'],
      ['滑台启动未获确认，已发送停止命令。请检查驱动后重试。', 'Stage start was not acknowledged; a stop command was sent. Check the driver before retrying.'],
    ]) {
      await frame.evaluate(value => __mockRos.emit('/coordinator/prompt', value), source);
      await expect(frame.locator('#coord-prompt-main')).toHaveText(english);
    }
    for (const [side, direction] of [['左', 'left'], ['右', 'right']]) {
      const target = side === '左' ? 152 : 88;
      const calibration = { active:true, state:'CAL_NEEDLE_TEACH', session_id:'english-teach',
        phase:'TEACH_FIRST', slot_idx:side === '左' ? 1 : 2, slot_cursor:0, slots_total:4, slots_done:1,
        slot_sequence:[1,0,2,3], target_x0_mm:target, taught_x0_mm:{0:216}, reference_side:'LEFT' };
      const status = { ...readyStatus, state:'CAL_NEEDLE_TEACH',
        alignment:{...readyStatus.alignment, teach_max_offset_mm:15},
        stage:{reference_valid:true, reference_side:'LEFT', reference_epoch:3, locked:true, busy:false, estimated_x0_mm:target},
        allowed_actions:['CALIBRATION_TEACH_START','CALIBRATION_TEACH_CONFIRM','CALIBRATION_TEACH_STOP','EXIT_ALIGNMENT_CALIBRATION'],
        calibration };
      await frame.evaluate(value => __mockRos.status(value), status);
      await frame.locator('#tab-calibration').click();
      await expect(frame.locator('#cal-teach-speed')).toHaveAttribute('aria-label', 'Teach speed');
      await expect(frame.locator('#cal-teach .cal-note')).toContainText('bottles 1–4 run left to right');
      await expect(frame.locator('#cal-teach-position')).toContainText('Align, then record');
      await expectEnglish(frame);
      await frame.evaluate(value => __mockRos.status(value), { ...status, state:'CAL_NEEDLE_TEACH_MOVING',
        calibration:{...calibration, state:'CAL_NEEDLE_TEACH_MOVING'}, stage:{...status.stage,busy:true,locked:false} });
      await expect(frame.locator('#cal-teach-position')).toContainText(`Moving · range ${target-15}.0–${target+15}.0 mm`);
      await expectEnglish(frame);
      const message = `已到达本孔${side}侧允许移动边界，滑台已停止。本孔示教范围为 X=${target-15}.0–${target+15}.0 mm；可向另一侧调整。`;
      await frame.evaluate(value => __mockRos.status(value), { ...status,
        calibration:{...calibration, teach_limit_event:{id:'limit-'+direction,message}} });
      const modal = frame.locator('.ivts-modal-overlay');
      await expect(modal).toContainText(`The ${direction} travel limit for this slot has been reached; the stage has stopped.`);
      await expect(modal).toContainText(`Teaching range: X=${target-15}.0–${target+15}.0 mm. You can move in the opposite direction.`);
      await expectEnglish(frame);
      if (standalone && side === '右') await page.screenshot({ path:testInfo.outputPath('english-travel-limit.png'), fullPage:true });
      await frame.locator('.ivts-modal-btn.primary').click();
      await expect(modal).toHaveCount(0);
      // Change language with the dialog closed, as a real operator would; the
      // modal intentionally blocks clicks on the header language switch.
      await frame.locator('.brand .mark').click();
      await frame.evaluate(value => __mockRos.status(value), { ...status,
        calibration:{...calibration, teach_limit_event:{id:'limit-'+direction+'-zh',message}} });
      await expect(modal).toContainText(message);
      await frame.locator('.ivts-modal-btn.primary').click();
      await frame.locator('.brand .mark').click();
      await expectEnglish(frame);
    }
    expect(await frame.evaluate(() => __i18nConv('按住方向键移动，松开停止；速度由滑条设置。到达本孔边界自动停止并提醒。'))).toContain('Set the speed with the slider.');
    expect(await frame.evaluate(() => __i18nConv('拒绝针头点动：将超出名义孔位±15mm示教范围或物理端保护区。'))).toContain('±15 mm teach range');
    for (const [slot, target] of [[0,216],[1,152],[2,88],[3,24]]) {
      await frame.evaluate(({slot,target,status}) => __mockRos.status({ ...status,
        state:'CAL_NEEDLE_TEACH', alignment:{...status.alignment,teach_max_offset_mm:15},
        calibration:{active:true,state:'CAL_NEEDLE_TEACH',session_id:'range-check',phase:'TEACH_FIRST',
          slot_idx:slot,slot_cursor:0,slots_total:4,slots_done:0,slot_sequence:[2,3,1,0],
          target_x0_mm:target,taught_x0_mm:{},reference_side:'RIGHT'}
      }), {slot,target,status:readyStatus});
      await expect(frame.locator('#cal-teach-position')).toContainText(`range ${target-15}.0–${target+15}.0 mm`);
      await expectEnglish(frame);
    }
    expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
    expect(errors).toEqual([]);
  });

  test(`English ${label}: dynamic attributes and language survive switching and reload`, async ({ page }) => {
    let { frame, errors } = await openConsole(page, standalone ? { standaloneHtml } : {});
    await frame.locator('.brand .mark').click();
    await expect(frame.locator('.brand .mark')).toHaveAttribute('title', 'Switch language');
    await frame.evaluate(() => {
      const input = document.createElement('input');
      input.id = 'i18n-attribute-fixture';
      input.value = '用户输入保持原样';
      input.placeholder = '等待执行器状态';
      input.title = '滑台状态 运动中';
      input.setAttribute('aria-label', '切换语言');
      document.body.appendChild(input);
    });
    const input = frame.locator('#i18n-attribute-fixture');
    await expect(input).toHaveAttribute('placeholder', 'Waiting for actuator status');
    await expect(input).toHaveAttribute('title', 'Stage status Moving');
    await expect(input).toHaveAttribute('aria-label', 'Switch language');
    await frame.evaluate(() => document.getElementById('i18n-attribute-fixture').title = '滑台状态 空闲');
    await expect(input).toHaveAttribute('title', 'Stage status Idle');
    await frame.locator('.brand .mark').click();
    await expect(input).toHaveAttribute('title', '滑台状态 空闲');
    await expect(input).toHaveAttribute('placeholder', '等待执行器状态');
    await expect(input).toHaveValue('用户输入保持原样');
    await frame.locator('.brand .mark').click();
    await expectEnglish(frame);
    await page.reload();
    frame = standalone ? page.mainFrame() : await (await page.locator('iframe').elementHandle()).contentFrame();
    await expectEnglish(frame);
    await expect(page).toHaveTitle('IVTS Optical Titration Console');
    expect(errors).toEqual([]);
  });
}

test('English manual controls keep words intact at narrow and desktop widths', async ({ page }) => {
  const { frame, errors } = await openConsole(page, { standaloneHtml });
  await frame.locator('.brand .mark').click();
  const drawer = frame.locator('details.drawer:has(#manual-forward)');
  if (!(await drawer.evaluate(element => element.open))) await drawer.locator('summary').click();
  for (const width of [390, 768, 1010, 1440]) {
    await page.setViewportSize({ width, height:768 });
    await expect.poll(() => drawer.locator('.motor-actions .btn').evaluateAll(buttons => {
      const broken = [];
      for (const button of buttons) {
        const walker = document.createTreeWalker(button, NodeFilter.SHOW_TEXT);
        let node;
        while ((node = walker.nextNode())) {
          for (const match of node.textContent.matchAll(/[A-Za-z]+/g)) {
            const range = document.createRange();
            range.setStart(node, match.index); range.setEnd(node, match.index + match[0].length);
            if (range.getClientRects().length > 1) broken.push(match[0]);
          }
        }
        if (button.scrollWidth > button.clientWidth + 1) broken.push('overflow:' + button.textContent);
      }
      return broken;
    })).toEqual([]);
    await expectEnglish(frame);
  }
  expect(errors).toEqual([]);
});

test('English standalone run: teaching, movement, titration, pause, resume and stop', async ({ page }, testInfo) => {
  test.setTimeout(60_000);
  await page.addInitScript(() => {
    window.__englishCanvasGaps = new Set();
    for (const method of ['fillText', 'strokeText']) {
      const original = CanvasRenderingContext2D.prototype[method];
      CanvasRenderingContext2D.prototype[method] = function(text, ...args) {
        if (document.body?.classList.contains('lang-en') && /[\u3400-\u9fff]/.test(text)) window.__englishCanvasGaps.add(text);
        return original.call(this, text, ...args);
      };
    }
  });
  const { frame, errors } = await openConsole(page, { standaloneHtml });
  const state = value => frame.waitForFunction(expected => window.ivtsCoord?.state === expected, value);
  await frame.locator('.brand .mark').click();
  await frame.locator('#btn-debug-mode').click();
  await frame.locator('#btn-sys-on').click();
  await frame.locator('#guide-left').click();
  await frame.locator('#ref-left').click();
  await expectEnglish(frame);
  await frame.locator('.ivts-modal-btn.primary').click();
  await state('IDLE');
  await frame.locator('#tab-calibration').click();
  await frame.locator('#cal-start').click();
  for (let slot = 0; slot < 4; slot++) {
    if (slot === 0 || slot === 2) {
      await state('CAL_WAIT_LOAD');
      await expectEnglish(frame);
      await frame.locator('#cal-load-ack').click();
    }
    await state('CAL_NEEDLE_TEACH');
    await expectEnglish(frame);
    await expect(frame.locator('#cal-prompt')).toContainText('crosshair');
    if (slot === 0) await page.screenshot({ path: testInfo.outputPath('english-calibration.png'), fullPage: true });
    await frame.locator('#cal-teach-confirm').click();
    await expectEnglish(frame);
    await frame.locator('.ivts-modal-btn.primary').click();
  }
  await state('IDLE');
  await frame.locator('#tab-operations').click();
  await frame.locator('#cycle-start').click();
  await state('POSITION_SAMPLE');
  await expectEnglish(frame);
  await frame.locator('#cycle-pause').click();
  await frame.waitForFunction(() => window.ivtsCoord?.cycle_paused);
  await expectEnglish(frame);
  await expect(frame.locator('#cycle-context')).toContainText('Run paused');
  await frame.locator('#cycle-resume').click();
  await state('TITRATING');
  await expectEnglish(frame);
  expect(await frame.locator('#cycle-context').evaluate(element => element.scrollHeight > element.clientHeight + 2)).toBe(false);
  await page.screenshot({ path: testInfo.outputPath('english-titration.png'), fullPage: true });
  await frame.locator('#auth-stop').click();
  await expect(frame.locator('.ivts-modal-overlay')).toBeVisible();
  await expectEnglish(frame);
  await page.keyboard.press('Escape');
  await expectEnglish(frame);
  expect(await frame.evaluate(() => [...window.__englishCanvasGaps])).toEqual([]);
  expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
  expect(errors).toEqual([]);
});
