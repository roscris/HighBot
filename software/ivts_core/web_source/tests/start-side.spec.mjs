import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { openConsole, installMockRos, connectMock, readyStatus, commands } from './mock-ros.mjs';

const standaloneHtml=readFileSync(new URL('../../index.html',import.meta.url),'utf8');
for(const standalone of [false,true]){
  test(`start end ${standalone?'standalone':'React'}: right default and selection with actuators off`,async({page})=>{
    const {frame,errors}=await openConsole(page,standalone?{standaloneHtml}:{});
    await expect(frame.locator('#side-right')).toBeChecked();
    await frame.evaluate(()=>clearInterval(__mockRos.statusTimer));
    await frame.evaluate(installMockRos);
    await connectMock(frame);
    const stopped={...readyStatus,state:'STOPPED_LOCKED',system_active:false,selected_start_side:'RIGHT',
      stage:{reference_valid:false,reference_epoch:3,estimated_x0_mm:null,busy:false,manual_running:false,locked:true}};
    await frame.evaluate(s=>__mockRos.status(s),stopped);
    for(const side of ['LEFT','RIGHT']){
      const id=side.toLowerCase();
      await expect(frame.locator('#side-'+id)).toBeEnabled();
      await frame.locator('#guide-'+id).click();
      expect((await commands(frame,'SET_START_SIDE')).at(-1)).toMatchObject({side,coordinate_frame:'operator_front_v1'});
      await frame.evaluate(s=>__mockRos.status(s),{...stopped,selected_start_side:side});
      await expect(frame.locator('#side-'+id)).toBeChecked();
      await expect(frame.locator('#ref-'+id)).toBeVisible();
      await expect(frame.locator('#ref-'+id)).toBeDisabled();
    }
    expect((await commands(frame)).every(c=>c.action==='SET_START_SIDE')).toBe(true);
    expect(await frame.evaluate(()=>__mockRos.published.filter(p=>p.name==='/web/system_request'))).toEqual([]);
    expect(await frame.evaluate(()=>window.ivtsCoord.stage.reference_valid)).toBe(false);
    expect(await frame.evaluate(()=>__mockRos.sockets)).toEqual([]);
    expect(errors).toEqual([]);
  });
}

test('moving, paused and calibration states lock start selection and explain why',async({page})=>{
  const {frame,errors}=await openConsole(page);
  await connectMock(frame);
  await frame.locator('.brand .mark').click();
  for(const patch of [
    {state:'REFERENCE_REQUIRED',stage:{busy:true,manual_running:true}},
    {state:'IDLE',cycle_paused:true},
    {state:'CAL_NEEDLE_TEACH',calibration:{active:true}},
  ]){
    await frame.evaluate(s=>__mockRos.status(s),{...readyStatus,selected_start_side:'RIGHT',...patch});
    await expect(frame.locator('#side-left')).toBeDisabled();
    await expect(frame.locator('#guide-left')).toHaveAttribute('aria-disabled','true');
    await frame.locator('#guide-left').dispatchEvent('click');
    await expect(frame.locator('.ivts-modal-overlay')).toContainText('The start end cannot be changed during a workflow or while the stage is moving.');
    await frame.locator('.ivts-modal-btn.primary').click();
    await expect(frame.locator('.ivts-modal-overlay')).toHaveCount(0);
  }
  expect(await commands(frame,'SET_START_SIDE')).toEqual([]);
  expect(errors).toEqual([]);
});

test('built-in simulator defaults right and accepts either start end before enabling',async({page})=>{
  const {frame,errors}=await openConsole(page);
  await frame.locator('#btn-debug-mode').click();
  await expect.poll(()=>frame.evaluate(()=>window.ivtsCoord?.selected_start_side)).toBe('RIGHT');
  await frame.locator('#guide-left').click();
  await expect.poll(()=>frame.evaluate(()=>window.ivtsCoord?.selected_start_side)).toBe('LEFT');
  await frame.locator('#guide-right').click();
  await expect.poll(()=>frame.evaluate(()=>window.ivtsCoord?.selected_start_side)).toBe('RIGHT');
  expect(await frame.evaluate(()=>window.ivtsCoord.system_active)).toBe(false);
  expect(await frame.evaluate(()=>window.ivtsCoord.stage.reference_valid)).toBe(false);
  expect(errors).toEqual([]);
});
