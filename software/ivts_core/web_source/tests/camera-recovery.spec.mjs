import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { openConsole, connectMock, installMockRos } from './mock-ros.mjs';

async function emitCamera(frame, ready, count = 1) {
  await frame.evaluate(({ ready, count }) => {
    for (let i = 0; i < count; i++) {
      __mockRos.emit('/camera/heartbeat', {
        ready,
        pipeline_id: 'uvc-mjpg-720p30-analysis-720p-v2',
      });
    }
  }, { ready, count });
}

async function openLivePreview(page, standalone) {
  const options = standalone
    ? { standaloneHtml: readFileSync(new URL('../../index.html', import.meta.url), 'utf8') }
    : {};
  const { frame, errors } = await openConsole(page, options);
  // The standalone page embeds roslib, so restore the mock before connecting.
  if (standalone) await frame.evaluate(installMockRos);
  await page.route('http://mock-controller.invalid:8080/stream?**', route => route.fulfill({
    contentType: 'image/svg+xml',
    headers: { 'Cache-Control': 'no-store' },
    body: '<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2"><rect width="2" height="2" fill="white"/></svg>',
  }));
  await connectMock(frame);
  await emitCamera(frame, true, 2);
  await frame.waitForFunction(() => {
    const img = document.getElementById('video-stream');
    return img.complete && img.naturalWidth > 0;
  });
  await frame.evaluate(() => {
    window.__previewSrcChanges = [];
    new MutationObserver(records => {
      __previewSrcChanges.push(...records.map(record => record.oldValue));
    }).observe(document.getElementById('video-stream'), {
      attributes: true, attributeFilter: ['src'], attributeOldValue: true,
    });
  });
  return { frame, errors };
}

for (const standalone of [false, true]) {
  const mode = standalone ? 'standalone' : 'React iframe';

  test(`${mode}: brief camera heartbeat dips keep the existing preview connection`, async ({ page }) => {
    const { frame, errors } = await openLivePreview(page, standalone);
    const image = frame.locator('#video-stream');
    const initialUrl = await image.getAttribute('src');
    for (const missed of [1, 2]) {
      await emitCamera(frame, false, missed);
      await expect(image).toHaveAttribute('src', initialUrl);
      await emitCamera(frame, true, 2);
      expect(await frame.evaluate(() => __previewSrcChanges)).toEqual([]);
      await expect(image).toHaveAttribute('src', initialUrl);
    }
    expect(errors).toEqual([]);
    expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
  });

  test(`${mode}: sustained camera loss clears the preview and reconnects after recovery`, async ({ page }) => {
    const { frame, errors } = await openLivePreview(page, standalone);
    const image = frame.locator('#video-stream');
    const initialUrl = await image.getAttribute('src');
    await emitCamera(frame, false, 3);
    await expect(image).not.toHaveAttribute('src');
    await emitCamera(frame, true);
    await expect(image).not.toHaveAttribute('src');
    await emitCamera(frame, true);
    await expect(image).toHaveAttribute('src', initialUrl);
    await frame.waitForFunction(() => {
      const img = document.getElementById('video-stream');
      return img.complete && img.naturalWidth > 0;
    });
    expect((await frame.evaluate(() => __previewSrcChanges)).length).toBeGreaterThanOrEqual(2);
    expect(errors).toEqual([]);
    expect(await frame.evaluate(() => __mockRos.sockets)).toEqual([]);
  });
}
