import { test, expect } from '@playwright/test';
import { openConsole, connectMock, commands, readyStatus } from './mock-ros.mjs';

const idle = { ...readyStatus, state:'IDLE',
  stage:{reference_valid:true,reference_epoch:3,locked:true,busy:false,estimated_x0_mm:152},
  allowed_actions:['RESET_STAGE','CONFIRM_LEFT_REFERENCE','CONFIRM_RIGHT_REFERENCE'],
};
const teaching = { ...idle, state:'CAL_NEEDLE_TEACH',
  allowed_actions:['CALIBRATION_TEACH_START','CALIBRATION_TEACH_KEEPALIVE','CALIBRATION_TEACH_STOP','CALIBRATION_TEACH_CONFIRM','EXIT_ALIGNMENT_CALIBRATION'],
  calibration:{active:true,state:'CAL_NEEDLE_TEACH',session_id:'session-1',phase:'TEACH_FIRST',slot_idx:1,slot_cursor:0,
    slots_total:4,slots_done:0,slot_sequence:[1,0,2,3],target_x0_mm:152,taught_x0_mm:{},reference_side:'LEFT'},
};

test('idle stop cannot leave a chooser that appears after reference confirmation', async ({page}) => {
  const {frame,errors}=await openConsole(page);
  await connectMock(frame,readyStatus);
  await frame.locator('#auth-stop').click();
  await expect.poll(async()=> (await commands(frame,'STOP_TITRATION')).length).toBe(1);
  await frame.evaluate(s=>__mockRos.status(s),idle);
  await page.waitForTimeout(5700);
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect(await commands(frame,'RESET_STAGE')).toHaveLength(0);
  expect(errors).toEqual([]);
});

test('a running titration stop offers only the same-reference working-end chooser', async ({page}) => {
  const {frame,errors}=await openConsole(page);
  await connectMock(frame,{...idle,state:'TITRATING',cycle_running:true});
  await frame.locator('#auth-stop').click();
  await frame.evaluate(s=>__mockRos.status(s),idle);
  await expect(frame.locator('.ivts-modal-overlay')).toContainText('移动至工作端');
  await frame.getByRole('button',{name:'保持当前位置',exact:true}).click();
  expect(await commands(frame,'RESET_STAGE')).toHaveLength(0);
  expect(errors).toEqual([]);
});

test('speed slider sends held movement in operator coordinates and release stops it', async ({page}) => {
  const {frame,errors}=await openConsole(page);await connectMock(frame,teaching);
  await frame.locator('#tab-calibration').click();
  const slider=frame.locator('#cal-teach-speed');
  await expect(slider).toBeVisible();
  await slider.fill('2');await slider.dispatchEvent('input');
  await frame.locator('#cal-jog-left').dispatchEvent('pointerdown',{button:0,pointerId:1});
  await page.waitForTimeout(300);
  const sent=await commands(frame,'CALIBRATION_TEACH_START');
  expect(sent).toHaveLength(1);
  expect(sent[0]).toMatchObject({direction:-1,speed_mm_s:2,coordinate_frame:'operator_front_v1',calibration_session_id:'session-1'});
  await expect(frame.locator('#cal-teach-confirm')).toBeDisabled();
  await frame.locator('#cal-jog-left').dispatchEvent('pointerup',{button:0,pointerId:1});
  expect((await commands(frame,'CALIBRATION_TEACH_STOP')).at(-1).hold_id).toBe(sent[0].hold_id);
  const count=(await commands(frame,'CALIBRATION_TEACH_KEEPALIVE')).length;
  await page.waitForTimeout(450);
  expect(await commands(frame,'CALIBRATION_TEACH_KEEPALIVE')).toHaveLength(count);
  expect(errors).toEqual([]);
});

test('limit event stops held input and displays once', async ({page}) => {
  const {frame,errors}=await openConsole(page);await connectMock(frame,teaching);
  await frame.locator('#tab-calibration').click();
  await frame.locator('#cal-jog-right').dispatchEvent('pointerdown',{button:0,pointerId:1});
  const message='已到达本孔右侧允许移动边界，滑台已停止。';
  await frame.evaluate(s=>__mockRos.status(s),{...teaching,calibration:{...teaching.calibration,teach_limit_event:{id:'limit1',message}}});
  await expect(frame.locator('.ivts-modal-overlay')).toContainText(message);
  await frame.locator('.ivts-modal-btn.primary').click();
  await page.waitForTimeout(600);
  await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  expect((await commands(frame,'CALIBRATION_TEACH_STOP')).length).toBeGreaterThan(0);
  expect(errors).toEqual([]);
});

test('loss of focus stops teaching without a new reference command', async ({page}) => {
  const {frame,errors}=await openConsole(page);await connectMock(frame,teaching);
  await frame.locator('#tab-calibration').click();
  await frame.locator('#cal-jog-right').dispatchEvent('pointerdown',{button:0,pointerId:1});
  await frame.evaluate(()=>window.dispatchEvent(new Event('blur')));
  expect(await commands(frame,'CALIBRATION_TEACH_STOP')).toHaveLength(1);
  expect(await commands(frame,'CONFIRM_REFERENCE')).toHaveLength(0);
  expect(errors).toEqual([]);
});
