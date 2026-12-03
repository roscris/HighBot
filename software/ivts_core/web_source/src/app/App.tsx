import React from 'react';
// The IVTS optical titration console is a self-contained HTML document
// (inline styles, roslib CDN, and imperative DOM/ROS logic). Import it raw
// so index.html stays the single source of truth, then layer a premium
// design-refinement stylesheet over it before rendering into an iframe.
import consoleHtml from '../imports/index.html?raw';

// Cohesive high-end "lab instrument / aerospace HUD" refinement. It cascades
// over the base rules (injected last, before </head>) without touching the
// original markup or logic.
const REFINEMENT = `
<style id="premium-refinement">
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root{
  --b0:#05080a;--b1:#0a0f12;--b2:#0f161a;--b3:#151f24;
  --line:#1e2b31;--line2:#33454d;
  --text:#eef3f2;--sub:#9fb0ac;--muted:#647672;
  --optic:#4fe0e8;--optic-deep:#1b9aa2;
  --amber:#f0b04a;--green:#5fd694;--red:#f26b64;
  --r:10px;--r-sm:7px;
  --shadow:0 24px 60px -18px rgba(0,0,0,.7),0 2px 0 rgba(255,255,255,.02) inset;
  --glass:linear-gradient(155deg,rgba(24,33,38,.82),rgba(9,14,17,.9));
  --font-body:"Inter","Microsoft YaHei UI",system-ui,sans-serif;
  --font-display:"Space Grotesk","Microsoft YaHei",sans-serif;
  --font-mono:"JetBrains Mono","Cascadia Mono",monospace;
  --ease:cubic-bezier(.22,.61,.36,1);
}
html{background:var(--b0)}
body{
  font-family:var(--font-body);
  -webkit-font-smoothing:antialiased;
  letter-spacing:.005em;
  background:
    radial-gradient(1200px 620px at 72% -22%,rgba(79,224,232,.10),transparent 55%),
    radial-gradient(900px 500px at 8% 110%,rgba(240,176,74,.05),transparent 55%),
    linear-gradient(140deg,#05080a,#0a1013 52%,#070b0e);
}
body::before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
  background-image:radial-gradient(rgba(255,255,255,.018) 1px,transparent 1px);
  background-size:3px 3px;mix-blend-mode:overlay;
}
.console{position:relative;z-index:1}
.brand strong,.panel-head h2,.cal-title strong,.mode-flag strong,
.cal-inactive-copy strong,.error-recovery strong{font-family:var(--font-display);letter-spacing:.04em}
.cap,.brand small,.panel-head span,.witness,.tag,.step-index,
.metric label,.cal-badge{font-family:var(--font-mono)}
.brand strong{font-size:15px;background:linear-gradient(90deg,#fff,#bfeef1);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.mast{border-bottom:1px solid var(--line)}
.mark{border-radius:3px;box-shadow:0 0 24px rgba(79,224,232,.35),0 0 0 1px rgba(79,224,232,.4)}
.panel{
  border:1px solid var(--line);border-radius:var(--r);
  background:var(--glass);
  backdrop-filter:blur(18px) saturate(1.1);
  box-shadow:var(--shadow);
  position:relative;overflow:hidden;
}
.panel::after{content:"";position:absolute;inset:0 0 auto;height:1px;background:linear-gradient(90deg,transparent,rgba(255,255,255,.08),transparent);pointer-events:none}
.panel-head{height:42px;border-bottom:1px solid var(--line);background:linear-gradient(180deg,rgba(255,255,255,.02),transparent)}
.panel-head h2{font-size:11px;letter-spacing:.16em}
.panel-head span{letter-spacing:.14em;opacity:.85}
.btn{
  border:1px solid var(--line2);border-radius:var(--r-sm);
  background:linear-gradient(180deg,#1a242a,#111a1e);
  color:var(--text);font-weight:500;letter-spacing:.01em;
  transition:transform .18s var(--ease),box-shadow .18s var(--ease),border-color .18s var(--ease),background .18s var(--ease);
  box-shadow:0 1px 0 rgba(255,255,255,.04) inset,0 6px 14px -8px rgba(0,0,0,.6);
}
.btn{white-space:nowrap}
/* But long descriptive buttons must wrap instead of overflowing their card */
.main-action,.hold-button,.cal-workspace-link,.titration-action .btn,
.ready-action .btn,.error-recovery .btn,#cal-start,#pump-maintenance-stop,
#manual-ack,.ack-action{white-space:normal;overflow-wrap:anywhere;line-height:1.35}
.btn:hover:not(:disabled){transform:translateY(-1.5px);border-color:#5c757e;box-shadow:0 10px 22px -10px rgba(0,0,0,.7),0 0 0 1px rgba(255,255,255,.03) inset}
.btn:active:not(:disabled){transform:translateY(0)}
.btn:disabled{opacity:.32}
.btn-optic{background:linear-gradient(180deg,#63eaf1,#28c3cc);border-color:transparent;color:#04191b;font-weight:700;box-shadow:0 8px 26px -8px rgba(79,224,232,.6),0 0 0 1px rgba(79,224,232,.35) inset}
/* The stock sheet has .btn:hover{background:#202b30} at specificity 0,3,0, which beats
   the accent variants' 0,1,0 background -- so every coloured button (cyan confirm,
   amber, selected chips) turned near-black on hover. Restore each variant's own fill
   and brighten it instead. Order matters: the neutral rule first, variants after. */
.btn:hover:not(:disabled){background:linear-gradient(180deg,#243139,#1a252a)!important}
.btn-optic:hover:not(:disabled){
  background:linear-gradient(180deg,#78f4fa,#3ad2db)!important;border-color:transparent!important;
  color:#04191b!important;box-shadow:0 14px 34px -8px rgba(79,224,232,.75)!important;
}
.btn-amber:hover:not(:disabled){
  background:linear-gradient(180deg,#ffcb74,#efab45)!important;border-color:transparent!important;
  color:#1c1204!important;box-shadow:0 14px 32px -8px rgba(240,176,74,.62)!important;
}
.btn-amber{background:linear-gradient(180deg,#f6bc5c,#e19a34);border-color:transparent;color:#1c1204;font-weight:700;box-shadow:0 8px 26px -8px rgba(240,176,74,.55)}
.btn-danger{border-color:rgba(242,107,100,.6);background:linear-gradient(180deg,rgba(242,107,100,.16),rgba(242,107,100,.06));color:#ff9a95}
.btn-danger:hover:not(:disabled){background:linear-gradient(180deg,#f26b64,#d84a43);color:#fff;box-shadow:0 12px 30px -10px rgba(242,107,100,.6)}
.field{border-radius:var(--r-sm);background:#070d0f;border:1px solid var(--line2);transition:border-color .18s,box-shadow .18s}
.field:focus{border-color:var(--optic);box-shadow:0 0 0 3px rgba(79,224,232,.15)}
.witness{height:34px;border-radius:99px;border:1px solid var(--line);background:rgba(255,255,255,.02);letter-spacing:.08em;transition:.2s}
.dot{box-shadow:0 0 0 3px rgba(255,255,255,.03)}
.dot.live{box-shadow:0 0 12px rgba(95,214,148,.8),0 0 0 3px rgba(95,214,148,.12)}
.dot.warn{box-shadow:0 0 12px rgba(240,176,74,.7)}
.dot.fault{box-shadow:0 0 12px rgba(242,107,100,.7)}
.workspace-tabs{border:1px solid var(--line);border-radius:99px;background:rgba(7,11,13,.7);backdrop-filter:blur(16px);padding:6px;box-shadow:0 10px 30px -14px rgba(0,0,0,.7)}
.workspace-tab{border-radius:99px;border:1px solid transparent;background:transparent;color:var(--sub);transition:.2s var(--ease)}
.workspace-tab:hover{color:var(--text);background:rgba(255,255,255,.04)}
.workspace-tab.active{background:linear-gradient(180deg,#63eaf1,#2ec5ce);color:#04191b;box-shadow:0 6px 20px -8px rgba(79,224,232,.6)}
.ready-step,.metric,.mode-card,.titration-action,.power,.instruction,.side-choice label,.kv span,.contract-grid span{border-radius:var(--r-sm);transition:.22s var(--ease)}
.ready-step{background:linear-gradient(160deg,rgba(255,255,255,.025),transparent);border:1px solid var(--line)}
.ready-step:hover{border-color:var(--line2);transform:translateY(-1px)}
.step{border-radius:var(--r-sm);transition:.2s var(--ease)}
.step-index{border-radius:6px}
.viewport{border-radius:var(--r);border:1px solid #24333a;box-shadow:0 22px 60px -22px rgba(0,0,0,.85),0 0 0 1px rgba(79,224,232,.06) inset}
.metric{background:linear-gradient(160deg,rgba(255,255,255,.03),rgba(255,255,255,0));border:1px solid var(--line)}
.metric:hover{border-color:var(--line2)}
.mode-card{background:linear-gradient(160deg,rgba(255,255,255,.02),transparent);border:1px solid var(--line)}
.mode-card:hover{border-color:var(--line2);transform:translateY(-1px)}
.mode-deck input:checked+label{box-shadow:0 0 0 1px currentColor inset,0 10px 26px -14px rgba(240,176,74,.5)}
.drawer{border-radius:var(--r-sm);background:linear-gradient(160deg,rgba(18,25,28,.7),rgba(10,15,17,.85));border:1px solid var(--line);backdrop-filter:blur(12px)}
.drawer summary{transition:.18s}
.drawer summary:hover{background:rgba(255,255,255,.03)}
/* Scrim for the true dialog overlays (#confirm-modal etc.) -- overridden to
   transparent on #cal-modal below, which is rendered IN-FLOW, not as an overlay. */
.cal-modal{background:rgba(3,6,8,.78);backdrop-filter:blur(20px) saturate(1.1)}
/* ===================== Secondary calibration page (#cal-modal) =====================
   IMPORTANT: #cal-modal is rendered IN-FLOW (a normal block inside the calibration
   content panel), NOT as a fixed/absolute overlay. Every overlay attempt covered the
   top navigation and trapped the user, because #calibration-workspace-home has a
   backdrop-filter that unpredictably becomes the containing block. In-flow removes the
   problem entirely: the page is a sibling BELOW the tab bar, so the top nav and tabs
   are always visible and clickable -- the user can always leave (switch tabs, or the
   "返回运行页" / "退出标定" buttons in the header). It still keeps the embedded-calibration
   class for its polished component styling; only the structural bits are overridden. */
/* Respect the hidden attribute: the page must NOT exist until calibration is active
   (i.e. after the user clicks 开始标定 and clears the confirm gate). Gating with
   :not([hidden]) is essential -- a bare display:flex!important overrode the hidden
   attribute and made the page show permanently, stacked over the landing view. */
#cal-modal[hidden]{display:none!important;}
#cal-modal:not([hidden]){
  position:static!important;inset:auto!important;z-index:auto!important;
  display:flex!important;flex-direction:column;padding:0!important;
  place-items:stretch!important;
  background:transparent!important;backdrop-filter:none!important;
}
/* When the flow is open, the content panel becomes a flex column so the in-flow page
   fills it (the :has rules further down give it the content-area height + full width). */
.calibration-dashboard:has(#cal-modal:not([hidden])) #calibration-workspace-home{
  display:flex!important;flex-direction:column;
}
#cal-modal .cal-shell{
  width:100%!important;max-width:none!important;
  height:auto!important;max-height:none!important;flex:1 1 auto;min-height:0;
  display:flex!important;flex-direction:column;overflow:hidden;
  border:1px solid var(--line)!important;border-radius:var(--r)!important;
  background:linear-gradient(145deg,rgba(18,25,28,.97),rgba(10,15,17,.99))!important;
  box-shadow:var(--shadow)!important;
}
#cal-modal .cal-head{
  flex:0 0 auto;position:sticky;top:0;z-index:5;
  padding:15px 18px!important;
  border-bottom:1px solid var(--line)!important;
  background:linear-gradient(180deg,rgba(66,214,223,.045),transparent)!important;
}
/* Fill the card: a tidy 3-column instrument layout (phase rail | live video + status |
   data), sharing one baseline. Side columns are full-height instrument panels so the
   six-step rail and the operator card no longer float in empty dark space. */
#cal-modal .cal-layout{
  display:grid!important;
  flex:1 1 auto!important;min-height:0;overflow:hidden;
  padding:14px!important;gap:12px!important;
  grid-template-columns:minmax(248px,270px) minmax(0,1fr) minmax(360px,400px)!important;
  grid-template-rows:minmax(0,1fr)!important;align-items:stretch!important;
}
#cal-modal .cal-rail{
  grid-column:1!important;grid-row:1!important;order:0!important;
  display:flex!important;flex-direction:column;grid-template-columns:none!important;
  align-content:stretch!important;justify-content:stretch;gap:8px!important;
  min-height:0;overflow:auto;padding:14px 12px 12px;
  border:1px solid rgba(255,255,255,.08);border-radius:var(--r);
  border-top:1px solid rgba(79,224,232,.28);
  background:
    linear-gradient(180deg,rgba(79,224,232,.055),transparent 26%),
    linear-gradient(160deg,rgba(255,255,255,.03),rgba(8,12,14,.55)),
    repeating-linear-gradient(-12deg,transparent,transparent 11px,rgba(255,255,255,.012) 12px);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 18px 40px -28px rgba(0,0,0,.8);
}
#cal-modal .cal-main{
  grid-column:2!important;grid-row:1!important;display:flex!important;flex-direction:column;min-height:0;gap:10px;order:0!important;
}
#cal-modal .cal-layout > aside{
  grid-column:3!important;grid-row:1!important;order:0!important;
  display:flex;flex-direction:column;min-height:0;gap:12px;overflow:auto;
  padding:14px 12px 12px;
  border:1px solid rgba(255,255,255,.08);border-radius:var(--r);
  border-top:1px solid rgba(79,224,232,.28);
  background:
    linear-gradient(180deg,rgba(79,224,232,.055),transparent 22%),
    linear-gradient(160deg,rgba(255,255,255,.03),rgba(8,12,14,.55));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 18px 40px -28px rgba(0,0,0,.8);
}
#cal-modal .cal-rail-head,
#cal-modal .cal-side-head{
  flex:0 0 auto;display:flex;align-items:baseline;justify-content:space-between;gap:10px;
  padding:0 4px 12px;margin:0 0 2px;border-bottom:1px solid rgba(255,255,255,.08);
}
#cal-modal .cal-rail-head span,
#cal-modal .cal-side-head span{
  font:8.5px/1 var(--font-mono);letter-spacing:.16em;text-transform:uppercase;color:var(--sub);
}
#cal-modal .cal-rail-head strong,
#cal-modal .cal-side-head strong{
  font-family:var(--font-display);font-size:13px;font-weight:600;letter-spacing:.04em;color:var(--text);
}
#cal-modal .cal-rail-foot{
  flex:0 0 auto;margin-top:4px;padding:11px 4px 2px;
  border-top:1px solid rgba(255,255,255,.08);
  font-size:10px;line-height:1.5;color:var(--muted);
}
#cal-modal .cal-phase{
  flex:1 1 0;min-height:58px;position:relative;z-index:1;
  align-items:center;gap:12px;padding:10px 12px 10px 10px!important;
  border-radius:12px;border:1px solid rgba(255,255,255,.07);
  background:linear-gradient(160deg,rgba(255,255,255,.04),rgba(255,255,255,.006));
  grid-template-columns:36px 1fr;
}
#cal-modal .cal-phase b{
  width:36px;height:36px;display:grid;place-items:center;border-radius:10px;
  border:1px solid var(--line2);color:var(--muted);
  font:11px/1 var(--font-mono);letter-spacing:.04em;
  background:linear-gradient(160deg,#141d21,#0c1315);
  box-shadow:0 0 0 4px rgba(5,8,10,.4);
}
#cal-modal .cal-phase strong{display:block;font-size:13px;color:var(--text);font-weight:600;letter-spacing:.01em}
#cal-modal .cal-phase small{display:block;margin-top:3px;font-size:10px;line-height:1.35;color:var(--muted)}
#cal-modal .cal-phase.active{
  color:var(--text);
  background:linear-gradient(90deg,rgba(66,214,223,.16),rgba(66,214,223,.03))!important;
  border-color:rgba(66,214,223,.5)!important;
  box-shadow:inset 3px 0 0 var(--optic),0 12px 28px -16px rgba(66,214,223,.5);
}
#cal-modal .cal-phase.active b{
  color:#071012;background:var(--optic);border-color:var(--optic);
  box-shadow:0 0 16px rgba(79,224,232,.4);
}
#cal-modal .cal-phase.active small{color:rgba(191,238,241,.88)}
#cal-modal .cal-phase.done{color:var(--green);border-color:rgba(95,214,148,.28)}
#cal-modal .cal-phase.done b{
  color:var(--green);border-color:rgba(95,214,148,.45);background:rgba(95,214,148,.12);
}
#cal-modal .cal-phase.done strong{color:var(--green)}
#cal-modal .cal-actions{
  display:flex!important;flex-direction:column;flex:1 1 auto;min-height:0;gap:12px;margin-top:0!important;
}
#cal-modal .cal-teach[hidden],
#cal-modal #cal-load-ack[hidden],
#cal-modal [hidden]{display:none!important}
#cal-modal .cal-teach:not([hidden]){
  display:flex!important;flex-direction:column;flex:1 1 auto;min-height:0;justify-content:space-between;
}
#cal-modal .cal-teach:not([hidden]) #cal-teach-confirm{margin-top:auto;min-height:52px;width:100%}
#cal-modal .cal-teach[hidden] ~ .cal-slot-map{
  flex:1 1 auto;align-content:stretch;margin-top:0!important;min-height:168px;gap:8px!important;
}
#cal-modal .cal-teach[hidden] ~ .cal-slot-map span{
  min-height:0!important;height:100%;font-size:11px;line-height:1.45;border-radius:12px!important;
}
#cal-modal .cal-actions > .cal-slot-guide{
  margin:0;padding:12px 13px;border-radius:10px;
  border:1px solid rgba(79,224,232,.2);
  background:linear-gradient(160deg,rgba(66,214,223,.09),rgba(66,214,223,.015));
  color:var(--sub);font-size:12px;line-height:1.55;
}
#cal-modal #cal-load-ack:not([hidden]){
  min-height:54px;width:100%;font-size:15px;font-weight:700;
}
#cal-modal .cal-layout > aside > .cal-note{
  flex:0 0 auto;margin:0;padding-top:12px;
  border-top:1px solid rgba(255,255,255,.08);
  font-size:10px;line-height:1.55;color:var(--muted);
}
/* Video: keep the SAME 16:9 frame + border as every other page's live feed so it is
   visually consistent. Do NOT force-stretch it (that produced the tall black box). */
#cal-modal .cal-video-home{
  display:block!important;flex:0 0 auto!important;min-height:0!important;overflow:visible!important;
  border:0!important;background:transparent!important;place-items:stretch!important;
}
#cal-modal .cal-video-home > .viewport{
  width:100%!important;margin:0!important;align-self:auto!important;
  max-width:none!important;max-height:none!important;aspect-ratio:16/9!important;
  border:1px solid #26343a!important;border-radius:var(--r)!important;background:#020405;
  box-shadow:0 22px 60px -22px rgba(0,0,0,.85),0 0 0 1px rgba(79,224,232,.06) inset!important;
}
#cal-modal .cal-video-home > .viewport > img,
#cal-modal .cal-video-home > .viewport > video,
#cal-modal .cal-video-home > .viewport > canvas{width:100%;height:100%;object-fit:contain}
/* Stats row at the foot of the main column, filling the width. */
#cal-modal .cal-stats{flex:0 0 auto;grid-template-columns:repeat(3,1fr)!important;gap:8px!important;margin-top:8px!important}
@media(max-width:1179px){
  #cal-modal .cal-layout{grid-template-columns:minmax(210px,230px) minmax(0,1fr) minmax(300px,330px)!important}
}
.cal-shell{border-radius:var(--r);border:1px solid var(--line);box-shadow:var(--shadow)}
.cal-head{border-bottom:1px solid var(--line);background:linear-gradient(180deg,rgba(255,255,255,.025),transparent)}
.embedded-calibration .cal-shell{border:0;border-radius:0}
.seg button{transition:.18s}
.range{accent-color:var(--optic)}

/* ============ Layout system: rhythm · proportion · hierarchy ============ */
:root{--gap:14px;--pad:14px;--pad-sm:10px}
.console{width:min(1680px,100%);padding:16px 20px 24px;display:flex;flex-direction:column;gap:var(--gap)}
.mast{margin-bottom:0;padding-bottom:14px;gap:20px}
.workspace-tabs{margin-bottom:0}

/* Consistent panel interior padding */
.panel-head{padding:0 var(--pad)}
.preflight-body,.service-body,.command{padding:var(--pad);gap:10px}
.readiness-grid{padding:var(--pad);gap:12px}
.metrics{margin:0 var(--pad) var(--pad);gap:10px}
.metric strong{
  display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;
  line-height:1.25;overflow-wrap:anywhere;
}
.viewport{margin:var(--pad)}
/* Process spine: let the steps grow to fill the column height (they were
   cramped at the top with a large empty gap below) and replace the short
   per-step connectors with one continuous rail that adapts to any spacing */
.spine{flex:1;display:flex!important;flex-direction:column;justify-content:space-between;gap:9px;margin:12px var(--pad-sm);position:relative}
.spine:before{display:none}
/* Premium step cards: glassy surface, refined rounded index badge, calm type.
   Only the neutral (idle) look is themed here; the active/done/fault state
   classes from the base sheet still layer their accent colors on top. */
.step{
  position:relative;z-index:1;min-height:58px;padding:11px 12px;gap:13px;align-items:center;
  grid-template-columns:34px 1fr;border-radius:10px;border:1px solid var(--line);
  background:linear-gradient(160deg,rgba(255,255,255,.03),rgba(255,255,255,0));
  color:var(--sub);transition:border-color .2s var(--ease),background .2s var(--ease),transform .2s var(--ease);
}
.step:after{display:none}
.step:hover{border-color:var(--line2);transform:translateX(1px)}
.step-index{
  width:34px;height:34px;border-radius:9px;border:1px solid var(--line2);
  background:linear-gradient(160deg,#141d21,#0c1315);color:var(--muted);
  font:12px "JetBrains Mono",monospace;letter-spacing:.02em;box-shadow:0 0 0 4px rgba(5,8,10,.6)}
.step strong{font-size:12px;color:var(--text);letter-spacing:.01em}
.step small{
  color:var(--muted);margin-top:4px;line-height:1.35;overflow-wrap:anywhere;
  display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;
}
.step.active{background:linear-gradient(160deg,rgba(240,176,74,.1),transparent);box-shadow:0 8px 24px -16px rgba(240,176,74,.5)}
.step.active .step-index{border-color:var(--amber);color:var(--amber);background:linear-gradient(160deg,rgba(240,176,74,.14),#0c1315);box-shadow:0 0 14px -2px rgba(240,176,74,.5),0 0 0 4px rgba(5,8,10,.6)}
.step.done .step-index{border-color:var(--green);color:var(--green);box-shadow:0 0 0 4px rgba(5,8,10,.6)}
.step.fault{background:linear-gradient(160deg,rgba(242,107,100,.08),transparent)}
.step.fault .step-index{border-color:var(--red);color:var(--red);box-shadow:0 0 0 4px rgba(5,8,10,.6)}
.mode-flag{margin:var(--pad-sm) var(--pad-sm) 4px}
.cycle-context{
  margin:12px var(--pad-sm) var(--pad-sm);max-height:7.2em;overflow:auto;
  overflow-wrap:anywhere;
}
.reference-contract{padding:0 var(--pad) var(--pad)}

/* Three-column bay: give the dense command deck room to breathe */
.bay{gap:var(--gap);grid-template-columns:clamp(200px,15vw,232px) minmax(480px,1fr) clamp(320px,25vw,384px)}

/* Middle optical column fills height nicely */
.optical{display:flex;flex-direction:column}
.viewport{flex:0 0 auto}

/* Information hierarchy: elevate primary actions, calm the secondary text */
.main-action{min-height:48px;font-size:14px;font-weight:700;letter-spacing:.03em}
.titration-actions{gap:10px;grid-template-columns:1fr!important}
.titration-action{padding:10px}
.titration-action>small{color:var(--muted);opacity:.85}
.safety,.cal-note,.manual-copy,.warning{opacity:.7;font-size:8.5px;line-height:1.5}
/* Instruction / prompt boxes: drop the oversized min-height so short copy is
   snugly centered instead of floating in a tall empty box */
.instruction{min-height:0!important;display:flex;align-items:center;flex-wrap:wrap;gap:8px;padding:12px 13px;line-height:1.5}
/* Status + pause/resume: one instrument card, action as an inner capsule.
   The shared shell spans the full command-deck width so the right side never
   reads as a leftover square beside a separate text box. */
.command .prompt-row{
  display:flex;align-items:center;gap:12px;
  padding:8px 8px 8px 14px;min-height:56px;
  border-radius:16px;border:1px solid rgba(255,255,255,.08);
  background:
    radial-gradient(120% 140% at 100% 0%,rgba(79,224,232,.08),transparent 42%),
    linear-gradient(160deg,rgba(255,255,255,.04),rgba(255,255,255,.008));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 14px 32px -24px rgba(0,0,0,.8);
}
.command .prompt-row:has(#cycle-pause:not([hidden])){
  border-color:rgba(79,224,232,.22);
  background:
    radial-gradient(120% 140% at 100% 0%,rgba(79,224,232,.12),transparent 46%),
    linear-gradient(160deg,rgba(79,224,232,.05),rgba(255,255,255,.008));
}
.command .prompt-row:has(#cycle-resume:not([hidden])){
  border-color:rgba(240,176,74,.28);
  background:
    radial-gradient(120% 140% at 100% 0%,rgba(240,176,74,.12),transparent 46%),
    linear-gradient(160deg,rgba(240,176,74,.07),rgba(255,255,255,.008));
}
.command .prompt-row .instruction{
  flex:1 1 auto;min-width:0;display:grid!important;grid-template-columns:7px 1fr;align-items:start;gap:10px;
  padding:6px 2px 6px 0!important;
  border:0!important;border-radius:0!important;background:transparent!important;
  box-shadow:none!important;color:var(--text);font-size:12px;line-height:1.55;
}
.command .prompt-row .instruction::before{
  content:"";width:7px;height:7px;margin-top:.45em;border-radius:50%;
  background:var(--optic);box-shadow:0 0 8px rgba(79,224,232,.7);
}
.command .prompt-row:has(#cycle-resume:not([hidden])) .instruction::before{
  background:var(--amber);box-shadow:0 0 8px rgba(240,176,74,.75);
}
#cycle-pause,#cycle-resume{
  flex:0 0 auto;align-self:center;
  height:42px;min-height:42px!important;min-width:148px;max-width:none;
  padding:0 22px;border-radius:99px!important;
  font-size:13px;font-weight:700;letter-spacing:.04em;white-space:nowrap;line-height:1;
}
#cycle-pause[hidden],#cycle-resume[hidden]{display:none!important}
#cycle-pause{
  border:1px solid rgba(240,176,74,.55)!important;color:#fde7b8!important;
  background:linear-gradient(180deg,rgba(240,176,74,.22),rgba(240,176,74,.08))!important;
  box-shadow:0 8px 20px -12px rgba(240,176,74,.55);
}
#cycle-pause:hover:not(:disabled){
  border-color:var(--amber)!important;color:#fff!important;
  background:linear-gradient(180deg,rgba(240,176,74,.34),rgba(240,176,74,.12))!important;
  box-shadow:0 10px 24px -10px rgba(240,176,74,.7);
}
#cycle-resume{
  background:linear-gradient(180deg,#63eaf1,#2bc4cd)!important;
  border-color:transparent!important;color:#04191b!important;
  box-shadow:0 8px 22px -10px rgba(79,224,232,.7);
}
#cycle-resume:hover:not(:disabled){
  background:linear-gradient(180deg,#6ff0f6,#33cdd6)!important;
}
body.cycle-live .titration-card,
body.cycle-live .calibration-status-card,
body.cycle-live .mode-deck,
body.cycle-live .power,
.cal-workspace-link{display:none!important}
body.cycle-live .side-choice{opacity:.55;pointer-events:none}
body.cycle-live #startup-readiness .ref-actions{display:none!important}
body.cycle-live .command{gap:10px}
body.cycle-live .prompt-row{order:1}
body.cycle-live .actions{order:2}
body.cycle-live .side-choice{order:3}
body.cycle-live .safety{order:4}
/* Hide the "重新打开标定视图" reopen banner per request */
#cal-reopen-banner{display:none!important}
.power{padding:12px 13px}
.power-copy small{margin-top:4px;line-height:1.45}
.side-choice label{height:36px}
.actions{gap:8px}
.command .actions{min-width:0;width:100%;max-width:100%}
/* display:block on #manual-ack must not override [hidden] — that leaked the
   idle fallback "确认人工步骤完成" as a second teal button on the run page. */
.command .actions:not(:has(#manual-ack:not([hidden]))){display:none}
.command #manual-ack:not([hidden]){
  display:block;width:100%;max-width:100%;box-sizing:border-box;
  min-height:48px;padding:10px 12px;text-align:center;
}
.command #manual-ack[hidden]{display:none!important}

/* Give sections clearer separation inside the command deck */
.calibration-status-card,.titration-card,.power{padding:11px}

/* Collapse the empty band the removed "装卸方式" legend / fieldset left behind. */
.command .mode-deck{margin:0!important;padding:0!important;border:0!important}

/* The .command panel has its own 14px padding, which insets the header strip
   and leaves a blank band above it. Pull the head flush to the panel's top &
   edges (rounded top corners) so it matches every other panel's header. */
.command>.panel-head{
  margin:-14px -14px 0!important;
  border-radius:var(--r) var(--r) 0 0;
}

/* Executor-status (.power) card — refined to match the mode-card / tile family:
   glass gradient, soft inset ring, no accent bar. Premium and consistent. */
.command .power{
  position:relative;overflow:hidden;padding:13px 14px!important;
  border:1px solid var(--line)!important;border-radius:var(--r-sm);
  background:linear-gradient(158deg,rgba(255,255,255,.035),rgba(255,255,255,.006))!important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.04);
  transition:border-color .2s var(--ease),background .2s var(--ease);
}
.command .power:hover{border-color:var(--line2)!important;background:rgba(255,255,255,.05)!important}
.command .power .power-row{align-items:center;gap:12px}
.command .power .orb{
  width:38px;height:38px;flex:0 0 auto;font-size:16px;
  border:1px solid var(--line2);border-radius:50%;color:var(--sub);
  background:radial-gradient(circle at 50% 32%,rgba(66,214,223,.14),rgba(255,255,255,.015) 70%);
  box-shadow:0 0 18px -8px rgba(66,214,223,.5),inset 0 0 0 1px rgba(255,255,255,.03);
}
.command .power .power-copy strong{color:var(--text);letter-spacing:.01em}
.command .power .power-copy small{color:var(--muted)}

/* Unify card heights in the command deck: the manual loading card, the
   executor-status (.power) card and the vision-calibration status card below
   them all share ONE min-height, so the whole column is visually aligned. */
.command .mode-deck label.mode-card{min-height:72px!important;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center}
.command .power{min-height:72px!important;box-sizing:border-box;display:flex;align-items:center}
.command .power .power-row{width:100%}
.command .calibration-status-card{min-height:72px!important;box-sizing:border-box;flex-direction:row!important;align-items:center!important;justify-content:space-between!important;gap:12px}
.command .calibration-status-card>div{min-width:0}
/* "执行标定" action button — restrained dark-surface pill. The old bright teal
   gradient border clashed with the amber status dot; this version uses a quiet
   hairline that only warms toward the status colour, so the button reads as one
   cohesive element. Amber accent while invalid, teal once valid. */
.command .calibration-status-card>button{
  position:relative;flex:0 0 auto;align-self:center;min-height:38px;padding:0 16px!important;
  display:inline-flex;align-items:center;gap:8px;justify-content:center;white-space:nowrap;
  border-radius:10px!important;
  border:1px solid rgba(255,255,255,.12)!important;
  background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.015))!important;
  color:var(--text)!important;font-family:var(--font-mono)!important;font-weight:600;
  font-size:11px!important;letter-spacing:.12em;text-transform:uppercase;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.05)!important;
  transition:color .2s var(--ease),border-color .2s var(--ease),box-shadow .24s var(--ease),transform .16s var(--ease),background .24s var(--ease)!important;
}
.command .calibration-status-card>button::before{
  content:"";width:6px;height:6px;border-radius:50%;flex:0 0 auto;
  background:var(--optic);box-shadow:0 0 6px rgba(66,214,223,.55);
  transition:background .24s var(--ease),box-shadow .24s var(--ease);
}
/* Status-driven accent: amber while invalid, teal once complete. Only the dot
   and a soft border tint carry the status — no loud fills. */
.command .calibration-status-card.invalid>button{border-color:rgba(232,166,63,.34)!important}
.command .calibration-status-card.invalid>button::before{
  background:var(--amber);box-shadow:0 0 6px rgba(232,166,63,.55);
}
.command .calibration-status-card:not(.invalid)>button{border-color:rgba(79,224,232,.32)!important}
.command .calibration-status-card>button:hover{
  transform:translateY(-1px);color:#fff!important;
  border-color:rgba(255,255,255,.24)!important;
  background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,.03))!important;
  box-shadow:0 10px 22px -14px rgba(0,0,0,.7),inset 0 1px 0 rgba(255,255,255,.07)!important;
}
.command .calibration-status-card.invalid>button:hover{border-color:rgba(232,166,63,.55)!important}
.command .calibration-status-card:not(.invalid)>button:hover{border-color:var(--optic)!important}
.command .calibration-status-card>button:active{transform:translateY(0)}

/* Remove the brand text next to the language-toggle icon (keep the icon). */
.brand>div{display:none!important}

/* ============ Responsive: prevent misalignment / overflow ============ */
@media(max-width:1320px){
  .bay{grid-template-columns:clamp(190px,17vw,220px) minmax(420px,1fr) clamp(300px,27vw,360px)}
}
@media(max-width:1120px){
  .bay{grid-template-columns:minmax(0,1fr) minmax(320px,380px);gap:12px}
  .process-panel{grid-column:1/-1;order:3}
  .optical{order:1;grid-column:1}
  .command{order:2}
  .spine{grid-template-columns:repeat(6,minmax(120px,1fr));overflow-x:auto}
  .readiness-grid{grid-template-columns:repeat(3,1fr)}
}
@media(max-width:860px){
  .console{padding:12px 12px 20px}
  .bay{grid-template-columns:1fr}
  .optical{order:1}.command{order:2}.process-panel{order:3}
  .readiness-grid{grid-template-columns:repeat(2,1fr)}
  .metrics{grid-template-columns:repeat(2,1fr)}
  .mast{grid-template-columns:1fr;gap:12px}
  .connect{flex-wrap:wrap}
  .titration-actions{grid-template-columns:1fr}
}
@media(max-width:560px){
  .readiness-grid,.metrics,.mode-deck,.ref-actions,.contract-grid{grid-template-columns:1fr}
  .field{width:100%}
  .global-authority{display:grid;grid-template-columns:1fr 1fr}
  .global-authority .btn-danger{grid-column:1/-1}
}

/* ============ Targeted fixes (from review feedback) ============ */

/* 1) Nav tabs: compact pill on the left instead of bunched in an empty bar */
.workspace-tabs{width:max-content;max-width:100%;margin:0}
.all-stop-scope{display:none}

/* 2) Columns must not stretch to the tallest one — kills the huge blank
      space below the 16:9 video */
.bay{align-items:start}
.optical{display:flex;flex-direction:column}

/* 3) Monitor viewport always fills the column width; remove the
      height-based shrink so layout is consistent at every zoom level */
.viewport{width:auto!important;max-width:none!important;max-height:none!important;margin:14px;align-self:stretch}
@media(max-height:760px) and (min-width:900px){
  .viewport{width:auto!important;max-width:none!important;max-height:none!important;margin:14px}
  .optical{display:flex;flex-direction:column;align-items:stretch}
}

/* 4) Hide the intrusive white alt-text on the (not-yet-loaded) video */
#video-stream{color:transparent;font-size:0;line-height:0}

/* 5) Bottom engineering drawers: make them clear, tactile, equal cards */
.engineering{margin-top:0;gap:var(--gap);grid-template-columns:1fr 1fr}
.drawer{border-radius:var(--r);overflow:hidden}
.drawer summary{height:46px;font-size:11px;font-weight:600;letter-spacing:.02em;padding-left:16px;cursor:pointer}
.drawer summary:after{display:block}
/* Breathing room above the yellow diagnostic copy */
.manual-copy,.warning{margin-top:12px;line-height:1.6}
.motor-actions{margin-bottom:2px}
/* Independent stepper Stop: pause-button interaction (tint at rest, same-hue
   hover — never the generic .btn cyan invert). Colour stays danger-red.
   Only the enabled state is lit; :disabled matches the neighbouring grey buttons. */
#manual-stop:not(:disabled){
  border:1px solid rgba(242,107,100,.55)!important;color:#ffc4c0!important;
  background:linear-gradient(180deg,rgba(242,107,100,.22),rgba(242,107,100,.08))!important;
  box-shadow:0 8px 20px -12px rgba(242,107,100,.55);
}
#manual-stop:hover:not(:disabled){
  border-color:var(--red)!important;color:#fff!important;
  background:linear-gradient(180deg,rgba(242,107,100,.40),rgba(242,107,100,.16))!important;
  box-shadow:0 10px 24px -10px rgba(242,107,100,.7);
}
#manual-stop:disabled{
  border-color:var(--line2)!important;color:var(--text)!important;
  background:linear-gradient(180deg,#1a242a,#111a1e)!important;
  box-shadow:0 1px 0 rgba(255,255,255,.04) inset,0 6px 14px -8px rgba(0,0,0,.6)!important;
}
.stage-kv,.kv{margin-bottom:2px}

/* 6) Declutter: calmer secondary copy, tidy pill headers */
.panel-head span{font-size:9px}
.cap{opacity:.8}

/* "启动准备" header: larger, better-styled title with an accent bar so it reads
   as the primary entry point instead of a tiny cramped label */
#startup-readiness .panel-head{height:auto;min-height:50px;padding:13px 16px}
#startup-readiness .panel-head h2{font-family:var(--font-display);font-size:15px;letter-spacing:.05em;display:flex;align-items:center;gap:11px}
#startup-readiness .panel-head h2:before{content:"";width:4px;height:17px;border-radius:2px;background:linear-gradient(180deg,var(--optic),var(--optic-deep));box-shadow:0 0 12px rgba(79,224,232,.55)}
#startup-readiness .panel-head span{font-size:10px;letter-spacing:.14em;color:var(--sub)}

/* ---- Readiness rail: compact, refined step cards ---- */
/* Stretch every card in the row to the tallest one so the two action cards
   (确认物理端 / 标定) no longer stand taller than their neighbours. */
#startup-readiness .readiness-grid{gap:8px;padding:12px;align-items:stretch}
#startup-readiness .reference-contract{display:none}
#startup-readiness .ready-step{
  position:relative;min-height:0;border-radius:12px;padding:13px 14px 14px;gap:6px;overflow:hidden;
  display:flex;flex-direction:column;isolation:isolate;
  border:1px solid rgba(255,255,255,.07)!important;
  background:linear-gradient(160deg,rgba(255,255,255,.026),rgba(255,255,255,.004))!important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.05)!important;
  transition:border-color .22s var(--ease),transform .22s var(--ease),box-shadow .22s var(--ease),opacity .22s var(--ease);
}
/* A hairline of light along the top edge reads as machined bevel, not paint. */
#startup-readiness .ready-step:after{
  content:"";position:absolute;z-index:-1;left:14px;right:14px;top:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.16),transparent);
}
#startup-readiness .ready-step:hover{transform:translateY(-2px);border-color:rgba(255,255,255,.13)!important;box-shadow:0 14px 28px -20px rgba(0,0,0,.85),inset 0 1px 0 rgba(255,255,255,.06)!important}
/* index: quiet mono tag ("STEP 01") */
#startup-readiness .ready-step>b{
  color:var(--muted);font:9px "JetBrains Mono",monospace;letter-spacing:.18em;font-weight:600;
  opacity:.8;padding:0;border:0;background:none;width:auto;height:auto;
}
#startup-readiness .ready-step>b:before{content:"STEP ";opacity:.5}
#startup-readiness .ready-step>strong{font-size:12px;color:var(--text);letter-spacing:.01em}
#startup-readiness .ready-step>small{color:var(--muted);font-size:8.5px;line-height:1.5}

/* ---- Restrained, tonal state hierarchy (no traffic-light wall) ---- */
/* DONE: recedes; number goes soft teal-sage, a subtle check appears */
#startup-readiness .ready-step.done{opacity:.72}
#startup-readiness .ready-step.done:hover{opacity:1}
#startup-readiness .ready-step.done>b{color:rgba(140,205,180,.9)}
#startup-readiness .ready-step.done>strong{color:var(--sub)}
/* The tick is one pseudo-element (disc + inlined check glyph) so the other one
   stays free for the bevel highlight that every card shares. */
#startup-readiness .ready-step.done:before{
  content:"";position:absolute;top:13px;right:13px;width:16px;height:16px;border-radius:50%;
  background:rgba(140,205,180,.14) url("data:image/svg+xml;charset=utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M4.4 8.2l2.4 2.4 4.8-5' fill='none' stroke='%23a0dcc4' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/16px 16px no-repeat;
  border:1px solid rgba(140,205,180,.4);
}
/* PENDING = the current focus. No painted rail on the edge: the card itself
   warms up, gains a teal ring and a corner light source, and its step tag gets
   a live dot. Reads as "this one is lit" rather than "this one is striped". */
#startup-readiness .ready-step.pending{
  border-color:rgba(79,224,232,.32)!important;
  background:
    radial-gradient(120% 90% at 100% 0%,rgba(79,224,232,.13),transparent 58%),
    linear-gradient(160deg,rgba(79,224,232,.05),rgba(255,255,255,.006))!important;
  box-shadow:0 16px 34px -22px rgba(79,224,232,.6),inset 0 1px 0 rgba(255,255,255,.07),inset 0 0 0 1px rgba(79,224,232,.06)!important;
}
#startup-readiness .ready-step.pending>b{color:var(--optic);opacity:1}
#startup-readiness .ready-step.pending>b:after{
  content:"";display:inline-block;vertical-align:middle;
  width:5px;height:5px;border-radius:50%;margin-left:7px;
  background:var(--optic);box-shadow:0 0 9px rgba(79,224,232,.9);
  animation:ready-pulse 2.2s var(--ease) infinite;
}
@keyframes ready-pulse{0%,100%{opacity:.35}50%{opacity:1}}
/* BLOCKED / not-ready: stays quiet; only a faint muted-coral number hints it */
#startup-readiness .ready-step.fault>b{color:rgba(222,150,144,.82)}
#startup-readiness .ready-step.fault{border-color:rgba(222,150,144,.16)!important}
/* Task 1: on the two action cards, pull the buttons out of the bottom (which
   left a tall band of dead space once the card stretched to the row height) and
   dock them as a vertical stack on the RIGHT. The text column stays left; the
   card now sizes to its content (readiness-grid align-items:start), so there is
   no bottom whitespace. */
/* Task: the buttons are docked on the right and vertically centered via absolute
   positioning, so the left text column keeps its natural (short) height and the
   card no longer stretches — killing the dead band that appeared between the
   step number and its label. */
#startup-readiness .ready-step.ready-action{
  position:relative;flex-direction:column;justify-content:center;
  gap:4px;padding-right:126px;min-height:92px;overflow:visible;
}
#startup-readiness .ready-step.ready-action>.ref-actions,
#startup-readiness .ready-step.ready-action>.btn{
  position:absolute;top:50%;right:14px;transform:translateY(-50%);
  width:100px;margin:0!important;
  display:flex;flex-direction:column;gap:6px;
}
#startup-readiness .ready-action .btn{
  border-radius:8px;font-size:10px;min-height:34px;width:100%;
  white-space:normal;line-height:1.25;
  display:flex;align-items:center;justify-content:center;text-align:center;
  border:1px solid rgba(255,255,255,.1);
  background:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,.015));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.06);
  transition:opacity .2s var(--ease),border-color .2s var(--ease),background .2s var(--ease),filter .2s var(--ease);
}
/* Once the step is done, drop the action buttons and reclaim the reserved right
   gutter — otherwise they sit on top of the completion check mark (top-right). */
#startup-readiness .ready-step.ready-action.done{padding-right:14px}
#startup-readiness .ready-step.ready-action.done>.ref-actions,
#startup-readiness .ready-step.ready-action.done>.btn{display:none!important}
/* Task: the physical-end confirm button follows the chosen start side. Driven
   purely by the start-side radios via :has() so the stock render loop can never
   re-show the hidden one -- picking left leaves only 左端确认, picking right only
   右端确认. No JS class needed, so nothing can overwrite it a frame later. */
body:has(#side-right:checked) #startup-readiness #ref-left,
body:has(#side-left:checked) #startup-readiness #ref-right{
  display:none!important;
}
/* Inside the card that is currently waiting on the operator, the actions pick
   up the same teal the card does -- the eye lands on exactly one place. */
#startup-readiness .ready-step.pending .ready-action .btn:not(:disabled){
  border-color:rgba(79,224,232,.34);color:#bff3f7;
  background:linear-gradient(180deg,rgba(79,224,232,.14),rgba(79,224,232,.04));
}
#startup-readiness .ready-step.pending .ready-action .btn:not(:disabled):hover{
  border-color:var(--optic);color:#eafeff;
  background:linear-gradient(180deg,rgba(79,224,232,.24),rgba(79,224,232,.08));
  box-shadow:0 10px 24px -14px rgba(79,224,232,.9);
}

/* Collapse control in the panel head (top-right) */
#startup-readiness .panel-head{justify-content:flex-start;gap:11px}
.panel-collapse{
  margin-left:auto;flex:0 0 auto;width:28px;height:28px;display:grid;place-items:center;border-radius:8px;
  border:1px solid var(--line2);background:rgba(255,255,255,.03);color:var(--sub);cursor:pointer;
  transition:color .2s var(--ease),background .2s var(--ease),transform .16s var(--ease);
}
.panel-collapse:hover{color:var(--text);background:rgba(255,255,255,.08);transform:translateY(-1px)}
.panel-collapse svg{width:15px;height:15px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;transition:transform .25s var(--ease)}
#startup-readiness.collapsed .panel-collapse svg{transform:rotate(-90deg)}
#startup-readiness.collapsed .readiness-grid{display:none}

/* Endpoint HUD: optical-bench fiducial rail. The shell does not capture
   clicks; only the two end chips do, so they can drive start-side selection. */
#endpoint-guide{
  left:50%!important;right:auto!important;bottom:14px!important;
  width:min(calc(100% - 28px),780px)!important;max-width:none!important;
  transform:translateX(-50%)!important;
  height:auto!important;min-height:0!important;max-height:none!important;
  padding:0!important;box-sizing:border-box;
  display:grid!important;align-items:center!important;gap:12px!important;
  grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)!important;
  border:0!important;background:transparent!important;box-shadow:none!important;
  backdrop-filter:none!important;overflow:visible!important;
  pointer-events:none;z-index:6;
}
#endpoint-guide::before{
  content:"";position:absolute;left:22px;right:22px;top:50%;z-index:0;
  height:1px;transform:translateY(-50%);pointer-events:none;
  background:linear-gradient(90deg,
    rgba(79,224,232,0),
    rgba(79,224,232,.58) 16%,
    rgba(236,244,242,.22) 50%,
    rgba(240,176,74,.58) 84%,
    rgba(240,176,74,0));
  box-shadow:0 0 14px rgba(79,224,232,.16);
}
#endpoint-guide::after{display:none!important;content:none!important;background:none!important}
#endpoint-guide .endpoint-side{
  position:relative;z-index:1;pointer-events:auto;cursor:pointer;
  justify-self:start;min-width:0;height:auto!important;overflow:visible;
  letter-spacing:.02em;padding:8px 12px!important;gap:10px;
  border-radius:14px;border:1px solid rgba(255,255,255,.08);
  background:rgba(5,9,11,.56)!important;
  backdrop-filter:blur(18px) saturate(1.35);
  box-shadow:0 12px 28px -18px rgba(0,0,0,.85),inset 0 1px 0 rgba(255,255,255,.08);
  color:var(--muted);user-select:none;-webkit-user-select:none;
  transition:border-color .22s var(--ease),background .22s var(--ease),box-shadow .22s var(--ease),transform .22s var(--ease),opacity .22s var(--ease);
}
#endpoint-guide .endpoint-side.right{justify-self:end}
#endpoint-guide .endpoint-side:hover{
  transform:translateY(-1px);
  border-color:rgba(255,255,255,.18);
  background:rgba(8,14,16,.74)!important;
}
#endpoint-guide .endpoint-side:focus-visible{
  outline:1px solid rgba(79,224,232,.7);outline-offset:3px;
}
#endpoint-guide .edge-mark{
  width:2px!important;height:16px!important;flex:0 0 2px;
  border:0!important;border-radius:1px;background:currentColor;opacity:.9;
  box-shadow:0 0 10px currentColor;
}
#endpoint-guide .endpoint-side strong{
  display:block;white-space:nowrap;
  font:600 11px var(--font-mono)!important;letter-spacing:.18em;
  color:inherit;text-transform:uppercase;
}
#endpoint-guide .endpoint-side small{
  display:block;white-space:nowrap!important;overflow:hidden;text-overflow:ellipsis;
  font:9px var(--font-mono)!important;letter-spacing:.04em;opacity:.52;
  margin-top:2px;line-height:1.2;
}
#endpoint-guide .endpoint-side.left.selected::before,
#endpoint-guide .endpoint-side.right.selected::after{
  content:"";position:absolute;top:8px;bottom:8px;width:2px;border-radius:2px;
  background:currentColor;box-shadow:0 0 10px currentColor;
}
#endpoint-guide .endpoint-side.left.selected::before{left:0}
#endpoint-guide .endpoint-side.right.selected::after{right:0}
#endpoint-guide .endpoint-side.selected{
  opacity:1!important;filter:none!important;color:var(--optic)!important;
  border-color:rgba(79,224,232,.42)!important;
  background:linear-gradient(90deg,rgba(79,224,232,.18),rgba(6,10,12,.52) 64%)!important;
  box-shadow:0 0 0 1px rgba(79,224,232,.16),0 14px 32px -16px rgba(79,224,232,.5),inset 0 1px 0 rgba(255,255,255,.1)!important;
}
#endpoint-guide .endpoint-side.right.selected{
  color:var(--amber)!important;border-color:rgba(240,176,74,.42)!important;
  background:linear-gradient(270deg,rgba(240,176,74,.18),rgba(6,10,12,.52) 64%)!important;
  box-shadow:0 0 0 1px rgba(240,176,74,.16),0 14px 32px -16px rgba(240,176,74,.45),inset 0 1px 0 rgba(255,255,255,.1)!important;
}
#endpoint-guide .endpoint-side.confirmed,
#endpoint-guide .endpoint-side.right.confirmed{
  color:#9ee0c4!important;border-color:rgba(95,214,148,.4)!important;
  background:rgba(6,12,10,.64)!important;
  box-shadow:0 0 0 1px rgba(95,214,148,.14),inset 0 1px 0 rgba(255,255,255,.08)!important;
}
#endpoint-guide:has(.endpoint-side.selected) .endpoint-side:not(.selected),
#endpoint-guide:has(.endpoint-side.confirmed) .endpoint-side:not(.confirmed){
  opacity:.78;filter:none;
}
#endpoint-guide .endpoint-center{
  position:relative;z-index:1;pointer-events:none;justify-self:center;
  min-width:0;max-width:none;padding:5px 12px 5px 10px;overflow:hidden;text-overflow:ellipsis;
  color:rgba(210,222,220,.82)!important;font:9px var(--font-mono)!important;
  letter-spacing:.16em;text-transform:uppercase;white-space:nowrap;
  border-radius:99px;border:1px solid rgba(255,255,255,.1);
  background:rgba(5,9,11,.72);backdrop-filter:blur(14px);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.06);
}
#endpoint-guide .endpoint-center::before{
  content:"";display:inline-block!important;width:5px!important;height:5px!important;
  margin:0 8px 0 0!important;border-radius:50%;vertical-align:middle;
  background:var(--optic);box-shadow:0 0 8px rgba(79,224,232,.9);
}
#endpoint-guide .endpoint-center::after{display:none!important;width:0!important;margin:0!important}
#endpoint-guide.locked .endpoint-center{
  border-color:rgba(95,214,148,.32);color:#c6f0dc!important;
}
#endpoint-guide.locked .endpoint-center::before{
  background:var(--green);box-shadow:0 0 8px rgba(95,214,148,.9);
}
body.cycle-live #endpoint-guide .endpoint-side{
  cursor:not-allowed;pointer-events:none;
}

/* Round the coordinator / command-deck cards for one consistent language */
.calibration-status-card,.cal-workspace-link,.titration-card,.manual-progress,
.mode-flag,.power,.instruction,.cal-launch,.cal-reopen-banner,.service-state,
.service-warning{border-radius:var(--r-sm)}

/* Enforce a sensible minimum working width so the layout never collapses
   into an unreadable state; below it, users scroll rather than reflow-thrash */
.console{min-width:min(1080px,100%)}
*::-webkit-scrollbar{width:10px;height:10px}
*::-webkit-scrollbar-track{background:transparent}
*::-webkit-scrollbar-thumb{background:rgba(120,150,158,.28);border-radius:99px;border:2px solid transparent;background-clip:content-box}
*::-webkit-scrollbar-thumb:hover{background:rgba(120,150,158,.5);background-clip:content-box}
/* ============ Round 3: cohesion & structural fixes ============ */

/* Nav pill centered, cohesive */
.workspace-tabs{margin:0 auto!important;justify-content:center}

/* Connection / authority row — one cohesive design language, calmer hover */
.connect{gap:8px;align-items:center}
.connect .field{height:38px}
.connect .btn,.global-authority .btn{min-height:38px;border-radius:8px}
.connect .btn:hover:not(:disabled),.global-authority .btn:hover:not(:disabled){transform:translateY(-1px)}
#connect-button{background:linear-gradient(180deg,#63eaf1,#2bc4cd);color:#04191b;font-weight:700;border:0;box-shadow:0 6px 18px -8px rgba(79,224,232,.55)}
#connect-button:hover:not(:disabled){box-shadow:0 10px 24px -8px rgba(79,224,232,.7)}
.global-authority{gap:8px}
/* Every button in the top authority row shares the rounded language,
   including the 启用/关闭执行器 buttons and the red 停止滴定 danger button */
.global-authority .btn,.global-authority .btn-danger,
#btn-sys-on,#btn-sys-off{border-radius:10px!important}
/* Modern glass executor buttons with a clear lift + glow on hover, matching the
   language of the connect button beside them (no more flat retro fills) */
#btn-sys-on,#btn-sys-off{min-height:40px;padding:8px 16px;font-weight:600;letter-spacing:.02em;transition:transform .18s var(--ease),box-shadow .2s var(--ease),background .2s var(--ease),border-color .2s var(--ease),color .2s var(--ease);backdrop-filter:blur(8px)}
#btn-sys-on{border:1px solid rgba(95,214,148,.5);color:#c8f4db;background:linear-gradient(180deg,rgba(95,214,148,.16),rgba(95,214,148,.05))}
#btn-sys-on:hover:not(:disabled){transform:translateY(-2px);border-color:var(--green);color:#fff;background:linear-gradient(180deg,rgba(95,214,148,.3),rgba(95,214,148,.1));box-shadow:0 12px 28px -10px rgba(95,214,148,.6),inset 0 1px 0 rgba(255,255,255,.14)}
#btn-sys-on:active:not(:disabled){transform:translateY(0);box-shadow:0 4px 12px -8px rgba(95,214,148,.5)}
#btn-sys-off{border:1px solid var(--line2);color:var(--sub);background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.012))}
#btn-sys-off:hover:not(:disabled){transform:translateY(-2px);border-color:#6f8b94;color:var(--text);background:linear-gradient(180deg,rgba(255,255,255,.09),rgba(255,255,255,.025));box-shadow:0 12px 26px -12px rgba(0,0,0,.7),inset 0 1px 0 rgba(255,255,255,.1)}
#btn-sys-off:active:not(:disabled){transform:translateY(0)}
/* JS strips the .btn class on these buttons during render, so .btn:disabled no
   longer dims them — make the disabled (not-yet-connected) state clear at the id
   level, and only lift on hover once they're actually enabled */
#btn-sys-on:disabled,#btn-sys-off:disabled{opacity:.38;cursor:not-allowed;transform:none!important;box-shadow:none!important;filter:saturate(.6)}
/* 停止滴定: same lift-on-hover + clear disabled state (disabled until
   connected, since there is nothing to stop without a link) */
.global-authority .btn-danger{transition:transform .18s var(--ease),box-shadow .2s var(--ease),background .2s var(--ease),border-color .2s var(--ease)}
.global-authority .btn-danger:hover:not(:disabled){transform:translateY(-2px);box-shadow:0 12px 28px -10px rgba(242,107,100,.55)}
.global-authority .btn-danger:active:not(:disabled){transform:translateY(0)}
.global-authority .btn-danger:disabled{opacity:.38;cursor:not-allowed;transform:none!important;box-shadow:none!important;filter:saturate(.6)}
.connection-status,#connection-status{border-radius:99px}
/* i18n: the "参考已锁定" badge is a CSS ::after content string, unreachable by the
   DOM text translator, so switch it via a body.lang-en class instead. */
body.lang-en .speed-grid.locked:after{content:"Reference locked"!important}

/* 起始端选择: large pill segmented control matching the nav-bar language —
   rounded track, and the checked side gets the teal gradient "thumb" that
   slides between the two options */
.side-choice{
  position:relative;z-index:2;isolation:isolate;
  display:grid;grid-template-columns:1fr 1fr;gap:6px;padding:6px;
  border:1px solid var(--line)!important;border-radius:99px!important;
  background:rgba(7,11,13,.7)!important;backdrop-filter:blur(16px);
  box-shadow:0 10px 30px -14px rgba(0,0,0,.7)}
.side-choice input{
  width:1px!important;height:1px!important;margin:0!important;padding:0!important;
  overflow:hidden;clip:rect(0,0,0,0);pointer-events:none}
.side-choice label{
  position:relative;z-index:1;pointer-events:auto;
  height:44px!important;display:grid;place-items:center;
  border:1px solid transparent!important;border-radius:99px!important;
  background:transparent!important;color:var(--sub)!important;cursor:pointer;
  font-weight:600;letter-spacing:.02em;
  transition:color .2s var(--ease),background .25s var(--ease),box-shadow .25s var(--ease),transform .18s var(--ease)}
.side-choice label:hover{color:var(--text)!important;background:rgba(255,255,255,.05)!important}
.side-choice input:checked+label{
  background:linear-gradient(180deg,#63eaf1,#2ec5ce)!important;color:#04191b!important;
  border-color:transparent!important;box-shadow:0 6px 20px -8px rgba(79,224,232,.65)}
.side-choice input:checked+label:hover{background:linear-gradient(180deg,#6ff0f6,#33cdd6)!important}

/* Video: remove broken-image placeholder icon until a real frame loads */
#video-stream:not([src]),#video-stream[src=""]{opacity:0}
#vision-overlay{background:transparent}

/* Waiting/live status: move to top-left as a HUD tag (one design language) */
.vision-summary{
  left:12px!important;right:auto!important;top:44px!important;
  bottom:auto!important;position:absolute!important;
  max-width:60%;text-align:left;
  padding:4px 8px;background:rgba(4,9,11,.8);border-left:2px solid var(--optic);
  color:var(--sub);border-radius:0;
}
.hud{flex-direction:column;align-items:flex-start;top:12px;left:12px;max-width:60%}

/* Calibration: keep the started view embedded in the right stage, never a
   floating pop-out */
/* NB: no display here on purpose. This selector outranks the layout block
   further down (which needs display:flex so the shell can stretch to the full
   page height); pinning display:block here silently collapsed the flow into a
   short box with dead space beneath it. */
#workspace-calibration .embedded-calibration,
.embedded-calibration{position:static!important;inset:auto!important;padding:0!important;background:none!important;backdrop-filter:none!important}
.embedded-calibration[hidden]{display:none!important}
.calibration-stage{min-height:0}
.calibration-stage .cal-shell{border:0;border-radius:0;box-shadow:none;background:none}

/* Maintenance: fill the whole page — a live service-monitor panel on the left
   and the pump-service card on the right, both spanning the viewport height */
.maintenance-grid{grid-template-columns:minmax(0,1fr) minmax(380px,460px)!important;gap:14px;width:100%;justify-content:stretch;align-items:stretch}
.maint-optical,.service-panel{min-height:calc(100vh - 150px)}
.maint-optical{display:flex;flex-direction:column}
.maint-viewport{position:relative;flex:1;aspect-ratio:auto;margin:14px;border-radius:var(--r);border:1px solid #24333a;background:#020405;overflow:hidden;box-shadow:0 22px 60px -22px rgba(0,0,0,.85),0 0 0 1px rgba(79,224,232,.06) inset}
.maint-view-empty{position:absolute;inset:0;display:grid;place-content:center;text-align:center;color:var(--muted);font:12px "JetBrains Mono",monospace;line-height:1.8;gap:2px}
.maint-view-empty small{font-size:9px;opacity:.7}
/* Flex column so the content distributes down the full-height card instead of
   bunching at the top with a big empty gap below */
.service-body{
  display:flex!important;flex-direction:column;gap:16px;padding:20px;
}
/* Composed pump-state status card */
.pump-state-card{border:1px solid var(--line2);border-radius:10px;padding:14px 16px;background:linear-gradient(160deg,rgba(255,255,255,.04),transparent);display:flex;flex-direction:column;gap:9px}
.pump-state-label{display:flex;align-items:center;justify-content:space-between}
.pump-state-label .cap{opacity:.85}
.pump-state-label span:last-child{color:var(--sub);font-size:11px}
#maintenance-pump-state{margin:0;padding:0!important;border:0!important;background:none!important;font-size:16px;display:flex;align-items:center;gap:10px}
#maintenance-pump-state::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--muted);flex:0 0 auto;box-shadow:0 0 0 4px rgba(255,255,255,.03)}
#maintenance-pump-state.ready::before{background:var(--green);box-shadow:0 0 12px rgba(95,214,148,.75),0 0 0 4px rgba(95,214,148,.1)}
/* Task 6: while pumping, the state dot should read as "live" — a steady green
   with a gentle pulse — instead of the static ready dot. */
/* The stock .service-state.running paints an inset green bar (box-shadow inset)
   on the element itself, which collided with our status dot and read as a broken
   crescent. Kill that inset bar; the animated dot is the sole running indicator. */
#maintenance-pump-state.running{box-shadow:none!important}
#maintenance-pump-state.running::before{background:var(--green);box-shadow:0 0 12px rgba(95,214,148,.8),0 0 0 4px rgba(95,214,148,.12);animation:pump-live 1.4s var(--ease) infinite}
@keyframes pump-live{0%,100%{box-shadow:0 0 8px rgba(95,214,148,.6),0 0 0 3px rgba(95,214,148,.08)}50%{box-shadow:0 0 16px rgba(95,214,148,.95),0 0 0 6px rgba(95,214,148,.16)}}
#maintenance-pump-state.fault::before{background:var(--red);box-shadow:0 0 12px rgba(242,107,100,.75),0 0 0 4px rgba(242,107,100,.1)}
.service-warning{margin:0;padding:14px 16px;border-radius:8px;font-size:12px;line-height:1.6}
/* Task 6: with the redundant stop button removed, let the hold buttons grow to
   fill the freed space instead of leaving a gap beneath them. */
.hold-grid{flex:1;grid-template-columns:1fr;gap:14px;align-items:stretch;min-height:300px}
/* Hold-to-run buttons: composed dark-surface cards with a top-left icon, a
   time-readout pill top-right, and a bottom-left label. Held, an accent fill
   sweeps across (width driven by --hold-fill from JS over the button's own
   duration) with a live elapsed readout via --hold-time. Icon/pill/fill all
   sit in background + pseudo layers, so they survive the button's textContent
   changes made by the existing arming logic. */
.hold-button{
  height:100%;min-height:168px;border-radius:12px;position:relative;overflow:hidden;
  background-repeat:no-repeat;border:1px solid;padding:16px;
  display:flex;align-items:flex-end;justify-content:flex-start;text-align:left;
  font-size:15px;font-weight:600;letter-spacing:.02em;line-height:1.3;
  transition:transform .18s var(--ease),box-shadow .22s var(--ease),border-color .22s var(--ease);
}
/* Hover: no colour wash. The stock .btn-optic/.btn hover rules repaint the whole
   button with a bright gradient (!important), which is what turned the hold button
   solid cyan. We keep the dark instrument surface and only lift it a touch with a
   brighter border and a soft same-hue shadow. The background stack below is marked
   !important so those generic hover rules can never overwrite it. */
.hold-button:hover:not(:disabled){transform:translateY(-2px)}
#pump-forward-hold:hover:not(:disabled){
  border-color:rgba(79,224,232,.8)!important;
  box-shadow:0 16px 34px -18px rgba(79,224,232,.5),inset 0 1px 0 rgba(255,255,255,.07)!important;
}
#pump-titrate-hold:hover:not(:disabled){
  border-color:rgba(95,214,148,.8)!important;
  box-shadow:0 16px 34px -18px rgba(95,214,148,.5),inset 0 1px 0 rgba(255,255,255,.07)!important;
}
/* Fill: a smooth vertical gradient that rises from the bottom (height driven by
   --hold-fill via background-size) with a thin glowing meniscus line at its top
   edge -- reads like liquid filling the button, not a flat colour block. */
#pump-forward-hold{
  color:#dffafb!important;border-color:rgba(79,224,232,.42);
  background-color:#081519!important;
  background-image:
    linear-gradient(0deg,transparent calc(var(--hold-fill,0%) - 2px),rgba(120,244,250,.75) var(--hold-fill,0%),transparent calc(var(--hold-fill,0%) + 1px)),
    linear-gradient(0deg,rgba(79,224,232,.34),rgba(79,224,232,.05)),
    radial-gradient(120% 100% at 100% 0,rgba(79,224,232,.08),transparent 60%),
    linear-gradient(180deg,#0e2226,#081519)!important;
  background-repeat:no-repeat!important;
  background-position:center,bottom,top right,center!important;
  background-size:100% 100%,100% var(--hold-fill,0%),auto,auto!important;
  box-shadow:0 10px 26px -18px rgba(79,224,232,.28),inset 0 1px 0 rgba(255,255,255,.05);
}
/* Titration-rate dispense: same card language with a green metrology accent,
   spanning the full row beneath prime/flush. Runs the pump at the TITRATION
   duty (not the maintenance duty) for weigh-based flow calibration. */
#pump-titrate-hold{
  grid-column:1/-1;min-height:118px;
  color:#e2f9ec!important;border-color:rgba(95,214,148,.42);
  background-color:#07150e!important;
  background-image:
    linear-gradient(0deg,transparent calc(var(--hold-fill,0%) - 2px),rgba(150,242,196,.75) var(--hold-fill,0%),transparent calc(var(--hold-fill,0%) + 1px)),
    linear-gradient(0deg,rgba(95,214,148,.32),rgba(95,214,148,.05)),
    radial-gradient(120% 100% at 100% 0,rgba(95,214,148,.08),transparent 60%),
    linear-gradient(180deg,#0c2117,#07150e)!important;
  background-repeat:no-repeat!important;
  background-position:center,bottom,top right,center!important;
  background-size:100% 100%,100% var(--hold-fill,0%),auto,auto!important;
  box-shadow:0 10px 26px -18px rgba(95,214,148,.28),inset 0 1px 0 rgba(255,255,255,.05);
}
/* Top-left process icon */
.hold-button::before{content:"";position:absolute;top:14px;left:15px;width:24px;height:24px;background-repeat:no-repeat;background-size:contain;opacity:.92;pointer-events:none}
#pump-forward-hold::before{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24' fill='none' stroke='%234fe0e8' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11z'/%3E%3C/svg%3E")}
#pump-titrate-hold::before{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24' fill='none' stroke='%2355c987' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='6.5'/%3E%3Cpath d='M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3'/%3E%3Ccircle cx='12' cy='12' r='1.4' fill='%2355c987' stroke='none'/%3E%3C/svg%3E")}
/* Live time-readout pill, top-right */
.hold-button::after{content:var(--hold-time,"0.0s");position:absolute;top:12px;right:13px;padding:3px 9px;border-radius:99px;background:rgba(0,0,0,.3);border:1px solid rgba(255,255,255,.14);font:12px "JetBrains Mono",monospace;font-weight:600;letter-spacing:.02em;color:inherit;pointer-events:none}
/* Keep the explicit maintenance stop available independently of the hold control. */
#pump-maintenance-stop{min-height:44px;width:100%}
#pump-maintenance-detail{margin:0;margin-top:auto;padding-top:4px}
/* Titration flow speed card: persisted pump duty shared by titration and the
   titrate-rate dispense button. Same green metrology accent as that button. */
.pump-duty-card{border:1px solid rgba(95,214,148,.22);border-radius:12px;background:linear-gradient(180deg,#0a1a11,#07130c);padding:13px 14px;display:grid;gap:10px;box-shadow:inset 0 1px 0 rgba(255,255,255,.04)}
.pump-duty-head{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.pump-duty-head strong{font-size:13px;letter-spacing:.02em}
.pump-duty-controls{display:grid;grid-template-columns:46px minmax(0,1fr) 46px;gap:10px}
.pump-duty-controls .btn{min-height:46px;border-radius:10px;font-size:20px;font-weight:700;line-height:1}
.pump-duty-value{min-height:46px;border-radius:10px;border:1px solid rgba(95,214,148,.38);background:#06110b;color:#bff3d6;font:600 20px "JetBrains Mono",monospace;letter-spacing:.05em;cursor:pointer;transition:border-color .2s var(--ease),box-shadow .2s var(--ease)}
.pump-duty-value:hover:not(:disabled){border-color:rgba(95,214,148,.75);box-shadow:0 10px 24px -16px rgba(95,214,148,.55)}
.pump-duty-value:disabled{opacity:.55;cursor:default}
.pump-duty-value.pending{color:#f6dfae;border-color:rgba(240,176,74,.55)}
.pump-duty-note{margin:0;color:var(--muted);font-size:10px;line-height:1.55}
.settle-card{border:1px solid rgba(232,166,63,.28);border-radius:10px;background:linear-gradient(180deg,#16120b,#0e0c08);padding:10px;display:grid;gap:8px}
.settle-card-head{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.settle-card-head strong{font-size:12px}
.settle-card-controls{display:grid;grid-template-columns:42px minmax(0,1fr) 42px;gap:8px}
.settle-card-controls .btn{min-height:40px;font-size:18px;font-weight:700}
.settle-value{min-height:40px;border:1px solid rgba(232,166,63,.4);background:#120e08;color:#f3d7a2;font:600 18px "JetBrains Mono",monospace;cursor:pointer}
.settle-value.pending{color:#f6dfae;border-color:rgba(240,176,74,.7)}
.settle-note{margin:0;color:var(--muted);font-size:9px;line-height:1.45}
.settle-countdown{margin:8px 9px 0;padding:10px 12px;border:1px solid rgba(232,166,63,.45);background:linear-gradient(180deg,rgba(232,166,63,.12),rgba(8,10,8,.96));display:grid;justify-items:center;gap:4px}
.settle-countdown[hidden]{display:none!important}
.settle-countdown-label{color:var(--amber);font:9px "Cascadia Mono",monospace;letter-spacing:.14em}
#settle-countdown-value{font:34px Bahnschrift,"Cascadia Mono",monospace;color:#ffe3a6;letter-spacing:.08em}
#settle-countdown-hint{color:var(--muted);font-size:9px}

/* Task: the "执行标定" CTA used a solid, glaring teal fill (btn-optic) that
   clashed with the rest of the console. Recompose it as a refined dark-surface
   control with a teal accent — same language as the other primary actions. */
#cal-start.main-action{
  background:linear-gradient(180deg,rgba(79,224,232,.16),rgba(79,224,232,.05))!important;
  border:1px solid rgba(79,224,232,.42)!important;
  color:#c6f5f8!important;font-weight:600!important;letter-spacing:.04em!important;
  border-radius:10px;box-shadow:inset 0 1px 0 rgba(255,255,255,.06);
  transition:border-color .2s var(--ease),background .2s var(--ease),box-shadow .2s var(--ease),transform .16s var(--ease);
}
#cal-start.main-action:hover:not(:disabled){
  border-color:var(--optic)!important;color:#eafeff!important;transform:translateY(-1px);
  background:linear-gradient(180deg,rgba(79,224,232,.26),rgba(79,224,232,.09))!important;
  box-shadow:0 12px 26px -16px rgba(79,224,232,.6),inset 0 1px 0 rgba(255,255,255,.08);
}
#cal-start.main-action:disabled{
  background:linear-gradient(180deg,rgba(255,255,255,.04),rgba(255,255,255,.012))!important;
  border-color:rgba(255,255,255,.1)!important;color:var(--muted)!important;box-shadow:none;
}

/* Right-side CTA on the metrology link: same bilingual (cap + display) rhythm
   as the left label so the two halves share one typographic language */
.cal-link-cta{display:flex;flex-direction:column;align-items:flex-end;text-align:right;gap:3px}
.cal-link-cta .cap{opacity:.8}
.cal-link-cta strong{font-family:var(--font-display);font-size:12px;letter-spacing:.03em;color:var(--optic)}

/* Video HUD: single tidy row of tags, status tag cleanly below — no overlap */
.hud{flex-direction:row;flex-wrap:wrap;top:12px;left:12px;max-width:70%}
.vision-summary{top:42px!important}

/* The two engineering drawers now live inside the bay grid (moved via JS).
   Lay them out to fill the space: one under the process column, one under the
   video; the command deck spans both rows on the right. */
.bay>details.drawer{margin:0}
@media(min-width:1121px){
  .bay{
    grid-template-columns:clamp(200px,15vw,232px) minmax(460px,1fr) clamp(320px,25vw,384px);
    grid-template-areas:"process optical command" "eng1 eng2 command";
    align-items:stretch;
  }
  .bay>.process-panel{grid-area:process}
  .bay>.optical{grid-area:optical}
  .bay>.command{grid-area:command}
  .bay>details:nth-of-type(1){grid-area:eng1}
  .bay>details:nth-of-type(2){grid-area:eng2}
  /* English copy is longer and wraps in the narrow process/command columns,
     which stretches this grid row. Keep the 16:9 video from leaving a dead
     band under the metric cards: the viewport absorbs leftover height. */
  .bay>.optical{min-height:0}
  .bay>.optical>.viewport{
    flex:1 1 auto;min-height:0;aspect-ratio:auto!important;
  }
  .bay>.optical>.viewport>#video-stream,
  .bay>.optical>.viewport>#vision-overlay,
  .bay>.optical>.viewport>#debug-sim-canvas{
    position:absolute;inset:0;width:100%;height:100%;object-fit:contain;
  }
  .bay>.optical>.metrics{flex:0 0 auto}
}

/* ============ Connection row + capsule authority control ============ */
.connect{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
.link-cluster{display:flex;align-items:center;gap:8px}
#connect-button{min-height:40px;padding:0 22px;border-radius:99px!important}
#disconnect-button{min-height:40px;padding:0 18px;border-radius:99px!important}
/* Keep connect-row controls from overlapping when English labels are wider:
   never shrink or wrap a button onto another. */
.connect .btn,.link-cluster .btn{flex:0 0 auto;white-space:nowrap}
.link-cluster{flex-wrap:wrap;gap:10px}
/* Connection-status pill now lives in the left health group; clamp long
   failure text (disconnectOutcome) to keep the header layout stable */
/* Left-anchor the witness group (moves it left, out of the centered column) and
   keep it on one row, so a growing ROS-status message expands rightward into the
   free space instead of shifting the other witnesses */
.health{justify-self:start!important;flex-wrap:nowrap;min-width:0}
/* Keep every health pill the same (compact) width for a tidy, aligned row */
.health .witness{width:132px!important;box-sizing:border-box;overflow:hidden;flex:0 0 auto}
/* Fixed width so the pill length never changes with the message; overly long
   text scrolls (marquee) inside instead of stretching the pill */
#connection-status{border-radius:99px;width:132px!important;max-width:132px;min-width:132px;box-sizing:border-box;overflow:hidden}
/* Left/right isolation: ROS label stays fixed on the left; the reason lives inside
   a clipping viewport that occupies the remaining right region. The marquee moves the
   inner track, and the viewport's overflow:hidden keeps it from bleeding over ROS. */
#connection-status .ros-label{flex:0 0 auto;white-space:nowrap;opacity:.7;letter-spacing:.06em}
#connection-status .ros-view{overflow:hidden;min-width:0;flex:1 1 auto;position:relative}
#connection-status .ros-track{display:inline-block;white-space:nowrap;will-change:transform}
#connection-status.cs-scroll .ros-track{animation:cs-marquee 9s ease-in-out infinite alternate}
#connection-status.cs-scroll:hover .ros-track{animation-play-state:paused}
@keyframes cs-marquee{0%,20%{transform:translateX(0)}80%,100%{transform:translateX(var(--cs-shift,0))}}

/* Large capsule segmented authority control: same rounded-glass DNA as the nav
   pill, but tuned for its job — a green/neutral executor toggle (active thumb
   slides) with a visually separated red all-stop segment. */
.auth-seg{
  display:inline-flex;align-items:center;gap:8px;padding:6px;
  border:1px solid var(--line)!important;border-radius:99px!important;
  background:rgba(7,11,13,.72)!important;backdrop-filter:blur(16px) saturate(1.1);
  box-shadow:0 12px 34px -16px rgba(0,0,0,.75),inset 0 1px 0 rgba(255,255,255,.04);
}
.auth-toggle{display:inline-flex;gap:4px}
.auth-seg #btn-sys-on,.auth-seg #btn-sys-off{
  min-height:40px!important;padding:0 20px!important;border-radius:99px!important;
  border:1px solid transparent!important;background:transparent!important;
  color:var(--sub)!important;font-weight:600;letter-spacing:.02em;cursor:pointer;
  box-shadow:none!important;filter:none!important;backdrop-filter:none!important;
  transition:color .2s var(--ease),background .25s var(--ease),box-shadow .25s var(--ease),transform .16s var(--ease)!important;
}
/* Hover must only apply to the INACTIVE segment. Without the :not() guards this rule
   (specificity 1,3,0) beat .active-on / .active-off (1,2,0) and replaced the green /
   light "selected" fill with a flat grey wash, so the live segment looked like it went
   black on hover. The active segments get their own brighten-in-place hover below. */
.auth-seg #btn-sys-on:not(.active-on):hover:not(:disabled),
.auth-seg #btn-sys-off:not(.active-off):hover:not(:disabled){color:var(--text)!important;background:rgba(255,255,255,.05)!important;transform:none!important}
.auth-seg #btn-sys-on.active-on:hover:not(:disabled){
  background:linear-gradient(180deg,#6fe3a3,#35b578)!important;
  box-shadow:0 10px 26px -8px rgba(95,214,148,.75),inset 0 1px 0 rgba(255,255,255,.32)!important;
}
.auth-seg #btn-sys-off.active-off:hover:not(:disabled){
  background:linear-gradient(180deg,rgba(255,255,255,.2),rgba(255,255,255,.07))!important;
}
.auth-seg #btn-sys-on.active-on{
  background:linear-gradient(180deg,#5fd694,#2fa76d)!important;color:#04160d!important;
  box-shadow:0 8px 22px -8px rgba(95,214,148,.65),inset 0 1px 0 rgba(255,255,255,.28)!important;
}
.auth-seg #btn-sys-off.active-off{
  background:linear-gradient(180deg,rgba(255,255,255,.14),rgba(255,255,255,.045))!important;
  color:var(--text)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.14)!important;
}
.auth-seg #btn-sys-on:disabled,.auth-seg #btn-sys-off:disabled{opacity:.4;cursor:not-allowed}
.auth-div{width:1px;height:24px;flex:0 0 auto;background:linear-gradient(180deg,transparent,var(--line2),transparent);margin:0 2px}
.auth-seg #auth-stop{
  min-height:40px!important;padding:0 20px!important;border-radius:99px!important;
  border:1px solid rgba(242,107,100,.5)!important;
  background:linear-gradient(180deg,rgba(242,107,100,.18),rgba(242,107,100,.06))!important;
  color:#ff9a95!important;font-weight:600;letter-spacing:.02em;cursor:pointer;
  transition:transform .16s var(--ease),box-shadow .2s var(--ease),background .2s var(--ease),color .2s var(--ease);
}
.auth-seg #auth-stop:hover:not(:disabled){transform:translateY(-1px);background:linear-gradient(180deg,#f26b64,#d84a43)!important;color:#fff!important;box-shadow:0 12px 28px -10px rgba(242,107,100,.6)!important}
.auth-seg #auth-stop:active:not(:disabled){transform:translateY(0)}
.auth-seg #auth-stop:disabled{opacity:.4;cursor:not-allowed;filter:saturate(.6)}
@media(max-width:720px){.connect{justify-content:stretch}.auth-seg{width:100%;justify-content:center}}

/* Input styling for the connect popup (matches the console field language) */
.ivts-modal-input{
  width:100%;min-height:46px;padding:0 15px;border-radius:10px;margin-top:2px;
  background:#070d0f;border:1px solid var(--line2);color:var(--text);
  font-family:var(--font-mono);font-size:14px;letter-spacing:.03em;
  transition:border-color .18s,box-shadow .18s;
}
.ivts-modal-input::placeholder{color:var(--muted)}
.ivts-modal-input:focus{outline:none;border-color:var(--optic);box-shadow:0 0 0 3px rgba(79,224,232,.16)}
.ivts-modal-input::selection{background:rgba(79,224,232,.28);color:#fff}

.mode-deck label[for="mode-manual"]{
  grid-column:1/-1;display:grid!important;
  grid-template-columns:auto 1fr;column-gap:13px;row-gap:3px;
  align-items:center;align-content:center;
  min-height:72px!important;padding:0 16px!important;
}
.mode-deck label[for="mode-manual"] b{
  grid-column:1;grid-row:1/3;align-self:center;
  margin:0!important;padding:5px 11px;border-radius:99px;letter-spacing:.14em;
  border:1px solid rgba(232,166,63,.45);
  background:linear-gradient(180deg,rgba(232,166,63,.16),rgba(232,166,63,.05));color:var(--amber);
}
.mode-deck label[for="mode-manual"] strong{grid-column:2;grid-row:1;margin:0!important;line-height:1.2}
.mode-deck label[for="mode-manual"] small{
  grid-column:2;grid-row:2;margin:0!important;padding:0;border:0;text-align:left;color:var(--muted);
}

/* ============ Unified dialog / popup system ============ */
/* All native alert()/confirm() popups are re-routed through this one cohesive,
   centered, premium modal so every page shares the same design language. */
.ivts-modal-overlay{
  position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;
  padding:24px;background:rgba(3,6,8,.62);backdrop-filter:blur(10px) saturate(1.1);
  opacity:0;transition:opacity .22s var(--ease);font-family:var(--font-body);
}
.ivts-modal-overlay.show{opacity:1}
.ivts-modal{
  width:min(420px,100%);border-radius:16px;position:relative;overflow:hidden;
  max-height:calc(100vh - 48px);max-height:calc(100dvh - 48px);
  display:flex;flex-direction:column;
  border:1px solid rgba(79,224,232,.28);
  background:linear-gradient(155deg,rgba(21,30,35,.94),rgba(8,13,16,.96));
  box-shadow:0 50px 140px -30px rgba(0,0,0,.85),0 0 90px -40px rgba(79,224,232,.35),inset 0 1px 0 rgba(255,255,255,.05);
  transform:translateY(10px) scale(.97);opacity:0;
  transition:transform .28s var(--ease),opacity .28s var(--ease);
}
.ivts-modal-overlay.show .ivts-modal{transform:translateY(0) scale(1);opacity:1}
.ivts-modal::before{content:"";position:absolute;inset:0 0 auto;height:1px;background:linear-gradient(90deg,transparent,rgba(79,224,232,.5),transparent)}
.ivts-modal.danger{border-color:rgba(242,107,100,.34)}
.ivts-modal.danger::before{background:linear-gradient(90deg,transparent,rgba(242,107,100,.55),transparent)}
.ivts-modal-body{padding:26px 26px 22px;display:flex;flex-direction:column;gap:14px;min-height:0;overflow:auto}
.ivts-modal-head{display:flex;align-items:center;gap:13px}
.ivts-modal-icon{
  flex:0 0 auto;width:42px;height:42px;border-radius:12px;display:grid;place-items:center;
  border:1px solid rgba(79,224,232,.4);background:linear-gradient(160deg,rgba(79,224,232,.16),transparent);
  box-shadow:0 0 22px -6px rgba(79,224,232,.5);
}
.ivts-modal.danger .ivts-modal-icon{border-color:rgba(242,107,100,.45);background:linear-gradient(160deg,rgba(242,107,100,.16),transparent);box-shadow:0 0 22px -6px rgba(242,107,100,.5)}
.ivts-modal-icon svg{width:22px;height:22px;stroke:var(--optic);fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.ivts-modal.danger .ivts-modal-icon svg{stroke:var(--red)}
.ivts-modal-title{font-family:var(--font-display);font-size:15px;letter-spacing:.04em;color:var(--text);margin:0}
.ivts-modal-kicker{font-family:var(--font-mono);font-size:9px;letter-spacing:.18em;color:var(--optic);opacity:.8;text-transform:uppercase;margin:0 0 3px}
.ivts-modal.danger .ivts-modal-kicker{color:var(--red)}
.ivts-modal-msg{margin:0;color:var(--sub);font-size:13px;line-height:1.6;white-space:pre-line;overflow-wrap:anywhere}
.ivts-modal-actions{display:flex;flex:0 0 auto;flex-wrap:wrap;justify-content:flex-end;gap:10px;padding:0 26px 24px}
.ivts-modal-actions.stage-ends{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.ivts-modal-actions.stage-ends .ivts-modal-btn{width:100%;min-width:0;min-height:44px;padding:10px 12px;line-height:1.35}
.ivts-modal-actions.stage-ends .ivts-modal-btn.primary{grid-column:1/-1}
.ivts-modal-btn{
  min-width:96px;min-height:42px;padding:0 20px;border-radius:10px;cursor:pointer;
  max-width:100%;white-space:normal;overflow-wrap:anywhere;
  font-family:var(--font-body);font-weight:600;font-size:13px;letter-spacing:.02em;
  transition:transform .16s var(--ease),box-shadow .2s var(--ease),background .2s var(--ease),border-color .2s var(--ease),color .2s var(--ease);
}
.ivts-modal-btn.ghost{border:1px solid var(--line2);background:linear-gradient(180deg,rgba(255,255,255,.04),rgba(255,255,255,.01));color:var(--sub)}
.ivts-modal-btn.ghost:hover{transform:translateY(-1.5px);border-color:#6f8b94;color:var(--text);background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,.02))}
.ivts-modal-btn.primary{border:0;background:linear-gradient(180deg,#63eaf1,#28c3cc);color:#04191b;box-shadow:0 10px 26px -10px rgba(79,224,232,.65)}
.ivts-modal-btn.primary:hover{transform:translateY(-1.5px);box-shadow:0 14px 32px -10px rgba(79,224,232,.8)}
.ivts-modal.danger .ivts-modal-btn.primary{background:linear-gradient(180deg,#f26b64,#d84a43);color:#fff;box-shadow:0 10px 26px -10px rgba(242,107,100,.6)}
.ivts-modal.danger .ivts-modal-btn.primary:hover{box-shadow:0 14px 32px -10px rgba(242,107,100,.75)}
.ivts-modal-btn:active{transform:translateY(0)}

/* ============ Video keep-alive host ============ */
/* The live MJPEG viewport is a single shared element reused by the operations
   and calibration pages. Parking it in an always-rendered, off-screen host
   (never display:none) keeps the stream warm and preserves the last decoded
   frame, so re-parenting it into a page shows instantly instead of flashing. */
#video-keepalive{
  position:fixed;left:-100000px;top:0;width:640px;height:360px;
  pointer-events:none;z-index:-1;opacity:1;
}
#video-keepalive #viewport{width:100%!important;height:auto!important;margin:0!important;max-height:none!important}

/* ============ Card header (global) ============ */
/* Promote the calibration-stage header treatment to every card: a teal-wash
   gradient bar, generous padding, a display-font title, and the capsule badge
   on the right — one consistent header language across all panels. */
.panel-head{
  height:auto!important;min-height:0;padding:15px 18px!important;
  border-bottom:1px solid var(--line);
  background:linear-gradient(180deg,rgba(66,214,223,.05),transparent);
  gap:10px;
}
.panel-head h2{
  font-family:var(--font-display)!important;font-size:12px!important;letter-spacing:.06em!important;
  color:var(--text);margin:0;
}

/* ============ Card header capsule (global) ============ */
/* Promote the readiness "READY" pill to every card header's top-right label so
   all panels share the same capsule design language. */
.panel-head span{
  flex:0 0 auto;padding:4px 11px!important;border-radius:99px;border:1px solid var(--line2);
  background:rgba(255,255,255,.03);color:var(--sub)!important;
  font-family:var(--font-mono)!important;font-size:8.5px!important;letter-spacing:.16em!important;
  line-height:1;white-space:nowrap;
  transition:border-color .2s var(--ease),background .2s var(--ease),color .2s var(--ease);
}
/* An empty header slot must not render as a stray pill. */
.panel-head span:empty{display:none!important}
.panel-head span:hover{border-color:rgba(66,214,223,.4);background:rgba(66,214,223,.06);color:var(--sub)!important}

/* ============ Calibration workspace ============ */
/* Same panel language as operations / maintenance — no unique theatre chrome. */
#workspace-calibration .calibration-dashboard{gap:14px;align-items:stretch}

/* ---- Left/right: readiness rail ---------------------------------------------- */
#workspace-calibration .cal-preflight,
#calibration-workspace-home{
  display:flex;flex-direction:column;
  min-height:calc(100vh - 150px)!important;
  overflow:hidden;
}
#workspace-calibration .cal-preflight .panel-head{
  flex:0 0 auto;
}
#cal-readiness-code{
  display:inline-flex;align-items:center;gap:7px;margin-left:auto;padding:5px 12px 5px 10px;border-radius:99px;
  border:1px solid var(--line2);background:rgba(255,255,255,.03);
  font-family:var(--font-mono);font-size:8.5px;letter-spacing:.16em;color:var(--sub);cursor:default;
  transition:border-color .2s var(--ease),background .2s var(--ease),color .2s var(--ease);
}
#cal-readiness-code:hover{border-color:rgba(66,214,223,.4);background:rgba(66,214,223,.06)}
#cal-readiness-code.is-ready:hover{border-color:rgba(85,201,135,.6);background:rgba(85,201,135,.08)}
#cal-readiness-code::before{
  content:"";width:6px;height:6px;border-radius:50%;flex:0 0 auto;
  background:var(--muted);box-shadow:none;
}
/* Only glow green once we're actually connected AND ready. */
#cal-readiness-code.is-ready{border-color:rgba(85,201,135,.45);color:var(--green)}
#cal-readiness-code.is-ready::before{
  background:var(--green);box-shadow:0 0 0 3px rgba(85,201,135,.16),0 0 10px -1px var(--green);
  animation:calpulse 2.4s var(--ease) infinite;
}
@keyframes calpulse{0%,100%{opacity:1}50%{opacity:.35}}
#workspace-calibration .preflight-body{
  flex:1;display:flex!important;flex-direction:column;padding:16px;gap:12px;min-height:0;overflow:auto;
}
#cal-primary-blocker{overflow-wrap:anywhere}
#cal-primary-blocker.good{display:none!important}

/* Hide the engineering-diagnostic warning under 滑台详细状态 */
#stage-kv + .warning{display:none!important}

/* 滑台详细状态 — premium label-over-value tiles that fill the card exactly */
.drawer:has(#stage-kv){display:flex;flex-direction:column}
.drawer:has(#stage-kv) .drawer-body{flex:1;display:flex;flex-direction:column;min-height:0;padding:12px}
/* Pure CSS — no script ever touches these spans, so the app's 500ms text
   refresh can't fight us and the tiles never flash. Slim, evenly-spread rows. */
#stage-kv{
  flex:1;display:flex;flex-direction:column;justify-content:space-around;gap:8px;margin:0!important;
}
#stage-kv span{
  position:relative;display:flex;align-items:center;
  min-height:36px;padding:0 14px;overflow:hidden;
  border-radius:9px;border:1px solid var(--line);
  border-left:2px solid rgba(66,214,223,.4);
  background:linear-gradient(160deg,rgba(255,255,255,.026),rgba(255,255,255,.003));
  color:var(--sub);font-family:var(--font-mono);font-weight:500;
  font-size:12px!important;letter-spacing:.06em;line-height:1.3;
  transition:border-color .2s var(--ease),background .2s var(--ease),color .2s var(--ease);
}
#stage-kv span:hover{
  border-color:var(--line2);border-left-color:var(--optic);
  background:rgba(255,255,255,.045);color:var(--text);
}

/* Section label above each readout group */
#workspace-calibration .contract-title{
  display:flex;align-items:center;gap:8px;margin:2px 0 -4px;
  font-family:var(--font-mono);font-size:8px;letter-spacing:.22em;color:var(--muted);text-transform:uppercase;
}
#workspace-calibration .contract-title::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}

/* Contract readouts — premium label-over-value tiles */
#workspace-calibration .contract-grid{flex:1 1 auto;gap:7px;align-content:stretch}
#workspace-calibration .contract-grid span{
  position:relative;display:flex;flex-direction:column;gap:5px;padding:10px 11px;min-height:52px;
  border-radius:11px;border:1px solid var(--line);overflow:hidden;
  background:linear-gradient(160deg,rgba(255,255,255,.028),rgba(255,255,255,.004));
  transition:border-color .2s var(--ease),background .2s var(--ease),transform .16s var(--ease);
}
#workspace-calibration .contract-grid span::before{
  content:"";position:absolute;left:0;top:0;height:100%;width:2px;
  background:linear-gradient(180deg,rgba(66,214,223,.5),rgba(66,214,223,0));opacity:.55;
}
#workspace-calibration .contract-grid span:hover{border-color:var(--line2);background:rgba(255,255,255,.05);transform:translateY(-1px)}
#workspace-calibration .contract-grid .ck{
  font-family:var(--font-mono);font-style:normal;font-size:7.5px;letter-spacing:.18em;
  color:var(--muted);text-transform:uppercase;
}
#workspace-calibration .contract-grid .cv{
  font-family:var(--font-mono);font-weight:600;font-size:12px;letter-spacing:.01em;
  color:var(--text);line-height:1.35;word-break:break-word;
}

/* Positioning-mode selector — premium segmented cards */
#cal-mode-deck legend{
  font-family:var(--font-mono);font-size:8.5px;letter-spacing:.18em;color:var(--muted);
  text-transform:uppercase;margin-bottom:8px;
}
#cal-mode-deck .mode-card{
  border-radius:12px!important;border:1px solid var(--line)!important;padding:11px 12px!important;
  background:linear-gradient(160deg,rgba(255,255,255,.022),rgba(255,255,255,.003))!important;
  transition:border-color .2s var(--ease),background .2s var(--ease),transform .16s var(--ease),box-shadow .25s var(--ease);
}
#cal-mode-deck .mode-card:hover{transform:translateY(-1px);border-color:var(--line2)!important}
#cal-mode-deck .mode-card b{letter-spacing:.1em}
#cal-mode-deck input:checked+label.mode-card{
  border-color:rgba(66,214,223,.55)!important;
  background:linear-gradient(160deg,rgba(66,214,223,.12),rgba(66,214,223,.02))!important;
  box-shadow:0 10px 30px -16px rgba(66,214,223,.6),inset 0 0 0 1px rgba(66,214,223,.12)!important;
}
/* Primary CTA — same dark-surface language as the run-page actions */
#cal-start{
  border-radius:10px!important;min-height:48px;
  font-family:var(--font-display);letter-spacing:.04em;font-weight:600;
  transition:transform .16s var(--ease),box-shadow .22s var(--ease),border-color .2s var(--ease),background .2s var(--ease);
}

/* Interlock list — quiet rounded advisories */
#workspace-calibration .interlock-list{gap:5px;flex:0 1 auto;max-height:22vh;overflow:auto}
#workspace-calibration .interlock-list li{
  border-left:0;border-radius:9px;padding:7px 9px;font-size:9px;line-height:1.5;
  border:1px solid rgba(232,166,63,.22);color:#d8bd8c;
  background:linear-gradient(160deg,rgba(232,166,63,.08),rgba(232,166,63,.01));
}
#workspace-calibration #cal-start{margin-top:auto;flex:0 0 auto}

/* Teach sequence fills the empty band under the status banner */
.cal-flow-steps{
  list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;
}
.cal-flow-steps li{
  display:grid;grid-template-columns:28px 1fr;gap:10px;align-items:center;
  min-height:44px;padding:8px 10px;border-radius:10px;border:1px solid var(--line);
  background:linear-gradient(160deg,rgba(255,255,255,.028),rgba(255,255,255,.004));
}
.cal-flow-steps b{
  width:28px;height:28px;display:grid;place-items:center;border-radius:8px;
  border:1px solid var(--line2);color:var(--optic);
  font:10px/1 var(--font-mono);letter-spacing:.04em;
  background:linear-gradient(160deg,#141d21,#0c1315);
}
.cal-flow-steps strong{display:block;font-size:12px;color:var(--text);letter-spacing:.01em}
.cal-flow-steps small{display:block;margin-top:3px;color:var(--muted);font-size:10px;line-height:1.4}

/* ---- Stage panel: same .panel chrome as operations / maintenance ---------- */
#calibration-workspace-home{
  padding:0;
}
#calibration-workspace-home .panel-head{flex:0 0 auto}
#calibration-workspace-home .cal-badge{
  margin-left:auto;padding:4px 11px;border-radius:99px;border:1px solid rgba(66,214,223,.4);
  background:rgba(66,214,223,.08);letter-spacing:.16em;cursor:default;
  transition:border-color .2s var(--ease),background .2s var(--ease),color .2s var(--ease);
}
#calibration-workspace-home .cal-badge:hover{border-color:var(--optic);background:rgba(66,214,223,.16);color:#8ff0f6}

/* Idle copy matches the maintenance empty-state, not a giant empty theatre. */
#cal-inactive-copy{
  flex:1 1 auto;min-height:0;display:grid;place-content:center;text-align:center;
  padding:28px 32px;gap:8px;color:var(--muted);
}
#cal-inactive-copy strong{
  display:block;font-size:15px;letter-spacing:.04em;color:var(--text);margin:0 0 6px;
}
#cal-inactive-copy span{
  display:block;max-width:440px;margin:0 auto;font-size:12px;line-height:1.7;color:var(--sub);
}

/* Live preview fills the panel width dynamically, exactly like the operations
   page — one flush video, not a small framed box. */
#calibration-workspace-home.has-live-video{gap:0;justify-content:flex-start}
#calibration-workspace-home.has-live-video > #cal-inactive-copy{display:none!important}
/* The stock .viewport is pinned to aspect-ratio:16/9, so once its width maxes out at
   the panel width it cannot grow any taller and leaves a large dead band at the bottom
   of the panel on tall screens. Let the frame stretch to fill the panel instead and
   letterbox its contents (object-fit:contain) -- the same treatment the maintenance
   page's SERVICE MONITOR viewport already gets. */
#calibration-workspace-home > #viewport{
  position:relative;flex:1 1 auto;align-self:stretch;min-height:0;
  width:auto!important;max-width:none!important;margin:14px!important;
  border-radius:var(--r-sm);border:1px solid #26343a;box-shadow:none;aspect-ratio:auto!important;
}
#calibration-workspace-home > #viewport > img,
#calibration-workspace-home > #viewport > video,
#calibration-workspace-home > #viewport > canvas{
  width:100%;height:100%;object-fit:contain;
}
/* When calibration is actually running, the embedded flow fills the panel. */
#calibration-workspace-home > .cal-modal.embedded-calibration{flex:1 1 auto;min-height:0}

/* ================= Embedded calibration flow: layout + motion =================
   The stock .cal-modal is styled as a floating dialog (fixed, centred, backdrop).
   Embedded inside the calibration panel it should read as a full workspace instead:
   flush shell, three columns that share one baseline, and a video that fills. */
.embedded-calibration{
  position:static!important;inset:auto!important;padding:0!important;
  background:transparent!important;backdrop-filter:none!important;
  display:flex!important;place-items:stretch!important;
}
.embedded-calibration > .cal-shell{
  width:100%!important;max-width:none!important;max-height:none!important;
  display:flex;flex-direction:column;min-height:0;overflow:hidden;
  border:0!important;background:transparent!important;box-shadow:none!important;
}
.embedded-calibration .cal-head{
  flex:0 0 auto;padding:14px 18px!important;
  border-bottom:1px solid var(--line)!important;
  background:linear-gradient(180deg,rgba(66,214,223,.05),transparent)!important;
}
/* Live flow: three instrument columns (sequence | video | operator). The more
   specific #cal-modal rules own the chrome; these keep the grid from collapsing
   to the older 2-column stack if that ID block is skipped. */
.embedded-calibration .cal-layout{
  flex:1 1 auto;min-height:0;padding:14px!important;gap:12px!important;
  grid-template-columns:minmax(248px,270px) minmax(0,1fr) minmax(360px,400px)!important;
  grid-template-rows:minmax(0,1fr)!important;align-items:stretch!important;
}
.embedded-calibration .cal-rail{grid-column:1;grid-row:1}
.embedded-calibration .cal-main{grid-column:2;grid-row:1}
.embedded-calibration .cal-layout > aside{
  grid-column:3;grid-row:1;min-height:0!important;overflow:auto;
}
.embedded-calibration .cal-rail-legacy{align-content:start;gap:6px!important}
.embedded-calibration .cal-main{display:flex;flex-direction:column;min-height:0;gap:10px}
/* The video is the hero: let it absorb all leftover height instead of sitting in a
   300px box with dead space beneath it. */
.embedded-calibration .cal-video-home{
  flex:1 1 auto;min-height:0!important;display:flex!important;
  border-radius:12px;overflow:hidden;border:1px solid var(--line)!important;
}
.embedded-calibration .cal-video-home > .viewport{
  /* The stock rule centres this box on the cross axis; in a flex row that makes
     its height collapse to its (absolutely positioned) content, i.e. zero -- the
     "video box is black" symptom. Stretch it instead. */
  align-self:stretch!important;
  flex:1 1 auto;min-height:0;width:auto!important;margin:0!important;
  max-width:none!important;max-height:none!important;aspect-ratio:auto!important;
  border:0!important;border-radius:0!important;box-shadow:none!important;
}
.embedded-calibration .cal-video-home > .viewport > img,
.embedded-calibration .cal-video-home > .viewport > video,
.embedded-calibration .cal-video-home > .viewport > canvas{
  width:100%;height:100%;object-fit:contain;
}
/* Step rail: quieter idle state, clear active state, no dark wash on hover. */
.embedded-calibration .cal-phase{
  border-radius:10px;padding:10px 11px!important;
  transition:border-color .18s var(--ease),background .18s var(--ease),transform .18s var(--ease);
}
.embedded-calibration .cal-phase:hover{
  border-color:var(--line2)!important;background:rgba(255,255,255,.04)!important;transform:translateX(1px);
}
.embedded-calibration .cal-phase.active{
  background:linear-gradient(90deg,rgba(66,214,223,.14),rgba(66,214,223,.03))!important;
  border-color:rgba(66,214,223,.55)!important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.05);
}
.embedded-calibration .cal-phase.active:hover{transform:none}
.embedded-calibration .cal-prompt{
  border-radius:10px;line-height:1.6;
}
/* ---- Detail flow: left-column embed --------------------------------------
   While the flow is live it takes over the LEFT column of the calibration page
   (where the landing video panel sat); the preflight rail on the RIGHT is kept
   exactly as-is. Same column proportions as the landing page, so the right side
   never moves. */
body.cal-live #workspace-calibration .calibration-dashboard{
  grid-template-columns:minmax(0,1fr) minmax(310px,370px)!important;gap:14px!important;
  align-items:stretch!important;
}
/* The flow lives INSIDE the stage panel (calibration-workspace-home) so the stock
   renderCalibration never re-parents it. We just flip the stage panel into the LEFT
   column and keep the preflight rail on the RIGHT, unchanged. The stage panel keeps
   its native .calibration-stage height (min-height:calc(100vh - 126px)), so the flow
   is exactly as tall as the original left area -- no separate pinned height. */
body.cal-live #calibration-workspace-home{
  order:0;display:flex!important;flex-direction:column;min-height:0;padding:0!important;overflow:hidden;
}
body.cal-live #workspace-calibration .cal-preflight{order:1}
/* Hide the stage panel's landing chrome (title + idle copy) while the flow runs;
   only the embedded modal should show. */
body.cal-live #calibration-workspace-home > .panel-head,
body.cal-live #calibration-workspace-home > #cal-inactive-copy{display:none!important}
/* The embedded modal fills the stage panel edge-to-edge. */
body.cal-live #cal-modal.embedded-calibration{
  flex:1 1 auto;min-height:0;display:flex!important;overflow:hidden;
}

/* Right column of the flow: results read as one instrument card, the slot map
   as a segmented selector, the primary action as the only filled control. */
.embedded-calibration .cal-layout > aside{display:flex;flex-direction:column;min-height:0;gap:12px}
.embedded-calibration .cal-result{
  border-radius:12px;padding:16px 16px 14px!important;
  border:1px solid rgba(255,255,255,.08)!important;
  background:radial-gradient(120% 90% at 100% 0%,rgba(95,214,148,.1),transparent 60%),linear-gradient(160deg,rgba(255,255,255,.028),rgba(255,255,255,.004))!important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.06);
}
/* Signed image/stage readout (Task 5): a large primary figure over a muted
   secondary line, split by refineCalResult() into .cal-value-main/.cal-value-sub. */
.embedded-calibration .cal-result > label{
  display:block;margin:0 0 6px!important;
  font:8.5px/1.4 "JetBrains Mono",ui-monospace,monospace!important;
  letter-spacing:.16em;text-transform:uppercase;color:var(--sub)!important;
}
.embedded-calibration .cal-value{
  margin:0 0 14px!important;line-height:1.05!important;letter-spacing:.01em;
  display:flex;flex-direction:column;gap:3px;
  font-family:var(--font-display)!important;
}
.embedded-calibration .cal-value .cal-value-main{
  font-size:clamp(22px,2.5vw,32px)!important;font-weight:600!important;
  color:var(--green)!important;font-variant-numeric:tabular-nums;
}
.embedded-calibration .cal-value .cal-value-sub{
  font-size:12px!important;font-weight:500!important;color:var(--muted)!important;
  font-variant-numeric:tabular-nums;
}
.embedded-calibration .cal-quality span{border-bottom-color:rgba(255,255,255,.06)!important;padding:7px 0!important;display:flex;align-items:baseline;justify-content:space-between;gap:10px}
.embedded-calibration .cal-quality span > i{font-style:normal;color:var(--sub)}
.embedded-calibration .cal-quality span > b{font-variant-numeric:tabular-nums}
/* Manual-teaching / operator-decision cards (Task 4): a clean, uncrowded card
   with a mono head, a symmetric jog row, a segmented step selector, and one
   filled confirm action. */
.embedded-calibration .cal-teach{
  border-radius:12px;padding:14px!important;flex-direction:column;gap:12px;
  border:1px solid rgba(255,255,255,.08)!important;
  background:linear-gradient(160deg,rgba(255,255,255,.028),rgba(255,255,255,.004))!important;
}
.embedded-calibration .cal-teach:not([hidden]){display:flex}
.embedded-calibration .cal-teach[hidden]{display:none!important}
.embedded-calibration .cal-teach .cal-launch-head{
  display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin:0!important;
}
.embedded-calibration .cal-teach .cal-launch-head > span{
  font:8px/1 "JetBrains Mono",ui-monospace,monospace!important;
  letter-spacing:.16em;text-transform:uppercase;color:var(--sub)!important;
}
.embedded-calibration .cal-teach .motor-actions{
  display:grid;grid-template-columns:1fr auto 1fr;gap:8px;margin:0!important;
}
.embedded-calibration .cal-teach .motor-actions .btn-danger{align-self:stretch}
.embedded-calibration .cal-teach .teach-speed{width:100%;margin:8px 0}
.embedded-calibration .cal-teach .teach-speed .range{width:100%}
.embedded-calibration #cal-jog-left,.embedded-calibration #cal-jog-right{touch-action:none;user-select:none}
.embedded-calibration .cal-teach .seg{
  display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:0!important;
}
.embedded-calibration .cal-teach .seg button{border-radius:9px}
.embedded-calibration .cal-teach .actions{
  display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0!important;
}
.embedded-calibration .cal-teach #cal-teach-confirm,
.embedded-calibration .cal-teach #cal-position-ok{min-height:46px}
.embedded-calibration .cal-teach .cal-slot-guide{margin:0!important;color:var(--muted)}
.embedded-calibration .cal-teach .cal-note{margin:2px 0 0!important}
.embedded-calibration .cal-quality span:last-child{border-bottom:0!important}
.embedded-calibration .cal-slot-map{gap:6px!important;margin-top:12px!important}
.embedded-calibration .cal-slot-map span{
  border-radius:9px;min-height:40px!important;
  border:1px solid rgba(255,255,255,.08)!important;
  background:linear-gradient(180deg,rgba(255,255,255,.03),rgba(255,255,255,.005))!important;
  transition:border-color .2s var(--ease),background .2s var(--ease),color .2s var(--ease);
}
.embedded-calibration .cal-slot-map span.active{
  border-color:rgba(79,224,232,.5)!important;color:var(--optic)!important;
  background:linear-gradient(180deg,rgba(79,224,232,.16),rgba(79,224,232,.04))!important;
  box-shadow:none!important;
}
.embedded-calibration .cal-stat{
  border-radius:10px;padding:10px 11px!important;
  border:1px solid rgba(255,255,255,.07)!important;
  background:linear-gradient(160deg,rgba(255,255,255,.026),rgba(255,255,255,.004))!important;
}
.embedded-calibration .cal-actions .btn{border-radius:10px}
.embedded-calibration .cal-head .btn{border-radius:10px}
/* Consequence copy under the unload confirmation (see refineCalActions). */
.cal-unload-note{
  margin:7px 2px 0;color:var(--muted);font-size:9px;line-height:1.55;
}
.cal-unload-note.discard{color:rgba(240,176,74,.9)}
.cal-unload-note[hidden]{display:none}

/* Smooth entry for the secondary page: the scrim fades in, then the card lifts and
   settles, and the three columns cascade -- rather than everything snapping at once. */
#cal-modal:not([hidden]){animation:cal-scrim .28s ease both}
#cal-modal:not([hidden]) .cal-shell{animation:cal-rise .4s cubic-bezier(.22,.61,.36,1) both}
#cal-modal:not([hidden]) .cal-layout > *{animation:cal-col .44s cubic-bezier(.22,.61,.36,1) both}
#cal-modal:not([hidden]) .cal-layout > *:nth-child(1){animation-delay:.1s}
#cal-modal:not([hidden]) .cal-layout > *:nth-child(2){animation-delay:.15s}
#cal-modal:not([hidden]) .cal-layout > *:nth-child(3){animation-delay:.2s}
@keyframes cal-scrim{from{opacity:0}to{opacity:1}}
@keyframes cal-rise{from{opacity:0;transform:translateY(14px) scale(.985)}to{opacity:1;transform:none}}
@keyframes cal-col{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@media(prefers-reduced-motion:reduce){
  #cal-modal:not([hidden]),#cal-modal:not([hidden]) .cal-shell,#cal-modal:not([hidden]) .cal-layout > *{animation:none!important}
}

/* ---- Maintenance page: reuse the existing SERVICE MONITOR panel for the
   live feed. The static "泵维护监控画面" placeholder is hidden and the single
   shared live viewport is parked in its place, so there is exactly one video. */
.maint-optical .maint-viewport{display:none!important}
.maint-optical > #viewport{
  position:relative;flex:1 1 auto;align-self:stretch;
  width:auto!important;max-width:none!important;margin:14px!important;
  border-radius:var(--r-sm);border:1px solid #26343a;box-shadow:none;aspect-ratio:auto!important;
}

/* ---- Calibration page: swap the two columns (video left, readiness right) - */
#workspace-calibration .calibration-dashboard{
  grid-template-columns:minmax(0,1fr) minmax(380px,460px)!important;
  width:100%;justify-content:stretch;align-items:stretch;
}
#calibration-workspace-home{order:1}
#workspace-calibration .cal-preflight{order:2}
/* When the secondary calibration page is open, it TAKES OVER the whole content area:
   the readiness column collapses, and the stage panel that hosts the in-flow #cal-modal
   spans full width. Critically, we hide EVERY other child of the stage panel (its
   landing head, idle copy, stray viewport wrapper, telemetry, etc.) so ONLY the
   secondary page shows -- otherwise the landing content stacks ABOVE the page and the
   user has to scroll past it. The page sits below the tab bar (nav stays accessible). */
#workspace-calibration .calibration-dashboard:has(#cal-modal:not([hidden])){
  grid-template-columns:1fr!important;
}
#workspace-calibration .calibration-dashboard:has(#cal-modal:not([hidden])) #calibration-workspace-home{
  min-height:calc(100vh - 126px)!important;
  padding:0!important;background:transparent!important;border:0!important;box-shadow:none!important;
}
#workspace-calibration .calibration-dashboard:has(#cal-modal:not([hidden])) .cal-preflight{
  display:none!important;
}
/* Hide all landing children of the stage panel except the secondary page itself. */
#workspace-calibration .calibration-dashboard:has(#cal-modal:not([hidden])) #calibration-workspace-home > *:not(#cal-modal){
  display:none!important;
}
@media(max-width:1179px){
  #workspace-calibration .calibration-dashboard{grid-template-columns:1fr minmax(320px,380px)!important}
}

/* ---- Debug / simulation mode ---------------------------------------------
   A nav-bar toggle that swaps the real ROSLIB transport for an in-page
   simulator, so the whole workflow can be walked through with no controller,
   no rosbridge and no camera attached. Styled as an amber "instrument" chip so
   it can never be mistaken for a live-control action. */
#btn-debug-mode{
  flex:0 0 auto;display:inline-flex;align-items:center;gap:9px;cursor:pointer;
  padding:4px 5px 4px 13px;border-radius:99px;
  border:1px solid rgba(255,255,255,.1);
  background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.015));
  color:var(--muted);white-space:nowrap;
  transition:border-color .2s var(--ease),background .2s var(--ease),box-shadow .2s var(--ease),color .2s var(--ease);
}
#btn-debug-mode:hover{border-color:rgba(240,176,74,.45);color:var(--text)}
#btn-debug-mode .dbg-label{letter-spacing:.16em;padding-left:1px}
/* The state read-out is a real two-position switch: a sliding knob plus an
   ON/OFF caption that swaps sides with it, so the mode is legible at a glance
   without a banner shouting across the page. */
#btn-debug-mode .dbg-switch{
  position:relative;width:52px;height:20px;border-radius:99px;flex:0 0 auto;
  border:1px solid rgba(255,255,255,.1);background:rgba(0,0,0,.34);
  box-shadow:inset 0 1px 3px rgba(0,0,0,.55);
  transition:background .22s var(--ease),border-color .22s var(--ease),box-shadow .22s var(--ease);
}
#btn-debug-mode .dbg-knob{
  position:absolute;top:3px;left:3px;width:12px;height:12px;border-radius:50%;
  background:linear-gradient(180deg,#8d9aa1,#68757c);
  box-shadow:0 1px 2px rgba(0,0,0,.6);
  transition:transform .26s cubic-bezier(.34,1.36,.5,1),background .22s var(--ease),box-shadow .22s var(--ease);
}
#btn-debug-mode .dbg-state{
  position:absolute;top:0;bottom:0;left:17px;right:7px;
  display:flex;align-items:center;justify-content:center;
  font:9px/1 "Cascadia Mono",ui-monospace,monospace;letter-spacing:.14em;
  color:rgba(255,255,255,.45);
  transition:color .22s var(--ease);
}
#btn-debug-mode.on{
  border-color:rgba(240,176,74,.5);color:#ffd08a;
  background:linear-gradient(180deg,rgba(240,176,74,.14),rgba(240,176,74,.04));
  box-shadow:0 8px 24px -14px rgba(240,176,74,.9);
}
#btn-debug-mode.on .dbg-switch{
  background:linear-gradient(180deg,rgba(240,176,74,.26),rgba(240,176,74,.12));
  border-color:rgba(240,176,74,.55);
  box-shadow:inset 0 1px 3px rgba(0,0,0,.4),0 0 0 3px rgba(240,176,74,.08);
}
#btn-debug-mode.on .dbg-knob{
  transform:translateX(32px);
  background:linear-gradient(180deg,#ffd591,#efab45);
  box-shadow:0 0 10px rgba(240,176,74,.7),0 1px 2px rgba(0,0,0,.5);
}
#btn-debug-mode.on .dbg-state{left:7px;right:17px;color:#ffd08a}
/* Slow breathing halo -- present enough to notice, quiet enough to ignore. */
#btn-debug-mode.on .dbg-switch::after{
  content:"";position:absolute;inset:-1px;border-radius:99px;
  border:1px solid rgba(240,176,74,.35);animation:dbg-pulse 2.6s var(--ease) infinite;
}
@keyframes dbg-pulse{0%,100%{opacity:.15}50%{opacity:.7}}
/* The tabs row lays the scope note out after the tabs; keep it left of the chip. */
.workspace-tabs .all-stop-scope{margin-left:auto}
.workspace-tabs #btn-debug-mode{margin-left:14px}
body.debug-on .connect #controller-host{opacity:.5;pointer-events:none}
/* Amber hairline around the live picture while it is simulated. */
body.debug-on #viewport{position:relative;box-shadow:inset 0 0 0 1px rgba(240,176,74,.3)}
#debug-sim-canvas{display:none;pointer-events:none}
body.debug-on #debug-sim-canvas{
  display:block;position:absolute;inset:0;width:100%;height:100%;
  object-fit:contain;z-index:0;
}
body.debug-on #video-stream{opacity:0!important}
body.debug-on #vision-overlay{position:absolute;inset:0;z-index:2}

/* Final responsive rules must follow the desktop refinements above. They used to
   restore fixed columns after the base mobile rules, clipping controls and video. */
.mast{display:flex;flex-wrap:wrap}
.mast .brand{flex:0 0 auto}
.mast .health{display:flex;flex-wrap:wrap;flex:1 1 auto}
.mast .health .witness{display:flex}
.mast .connect{min-width:0;max-width:100%;flex:1 1 auto}
.workspace,.bay>*,.maintenance-grid>*,.calibration-dashboard>*,
#cal-modal .cal-layout>*{min-width:0}
.motor-actions{grid-template-columns:repeat(5,minmax(0,1fr))}
.motor-actions .btn{min-width:0;white-space:normal;overflow-wrap:anywhere;line-height:1.35}
body.lang-en .drawer .motor-actions .btn{padding-inline:6px;overflow-wrap:normal;word-break:normal}
.workspace-tabs{flex-wrap:wrap;overflow:visible}
.workspace-tab,#btn-debug-mode{flex:0 0 auto}
button:focus-visible,summary:focus-visible,[role="button"]:focus-visible{
  outline:2px solid var(--optic);outline-offset:3px;
}
.mode-deck input:focus-visible+label,.side-choice input:focus-visible+label{
  outline:2px solid var(--optic);outline-offset:3px;
}
.drawer:not([open])>.drawer-body{display:none}
.panel-head{flex-wrap:wrap}
.panel-head h2{min-width:0;overflow-wrap:anywhere}
.panel-head span{max-width:100%;white-space:normal;overflow-wrap:anywhere;line-height:1.4}

@media(max-width:1179px){
  #cal-modal .cal-layout{
    grid-template-columns:minmax(0,1fr) minmax(280px,340px)!important;
    grid-template-rows:auto auto!important;
  }
  #cal-modal .cal-main{grid-column:1!important;grid-row:1!important}
  #cal-modal .cal-layout>aside{grid-column:2!important;grid-row:1!important;position:static}
  #cal-modal .cal-rail{
    grid-column:1/-1!important;grid-row:2!important;
    display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;
  }
  #cal-modal .cal-rail-head,#cal-modal .cal-rail-foot{grid-column:1/-1}
}
@media(max-width:860px){
  .mast .connect{flex-basis:100%}
  .bay{grid-template-columns:minmax(0,1fr)}
  .bay>details.drawer{grid-column:1/-1;order:4}
  .maintenance-grid,#workspace-calibration .calibration-dashboard,
  body.cal-live #workspace-calibration .calibration-dashboard{grid-template-columns:minmax(0,1fr)!important}
  .maint-optical,.service-panel,#workspace-calibration .cal-preflight,
  #calibration-workspace-home{min-height:0!important}
  #workspace-calibration .calibration-dashboard:has(#cal-modal:not([hidden])) #calibration-workspace-home{min-height:0!important}
  #calibration-workspace-home>#viewport,.maint-optical>#viewport{
    flex:0 0 auto;aspect-ratio:16/9!important;min-height:0;
  }
  #cal-inactive-copy{min-height:200px}
  #cal-modal .cal-layout{grid-template-columns:minmax(0,1fr)!important;grid-template-rows:auto auto auto!important}
  #cal-modal .cal-main{grid-column:1!important;grid-row:1!important}
  #cal-modal .cal-layout>aside{grid-column:1!important;grid-row:2!important;position:static}
  #cal-modal .cal-rail{grid-column:1!important;grid-row:3!important;grid-template-columns:repeat(2,minmax(0,1fr))!important}
  #cal-modal .cal-head{position:static;flex-wrap:wrap;gap:12px}
  #cal-modal .cal-layout,#cal-modal .cal-rail,#cal-modal .cal-layout>aside{overflow:visible}
  #cal-modal .cal-teach:not([hidden]){gap:12px}
  .spine{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr));overflow:visible}
}
@media(max-width:560px){
  .mast{gap:12px}
  .mast .health{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));width:100%;flex-basis:100%}
  .mast .health .witness,#connection-status{width:100%!important;min-width:0;max-width:none}
  .link-cluster{width:100%}
  .link-cluster .btn{flex:1 1 auto}
  .auth-seg{display:flex;width:100%;flex-wrap:wrap;border-radius:18px!important}
  .auth-toggle{width:100%;display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}
  .auth-seg #btn-sys-on,.auth-seg #btn-sys-off{min-width:0;padding:8px 10px!important;white-space:normal}
  .auth-seg .auth-div{display:none}
  .auth-seg #auth-stop{width:100%;white-space:normal;padding:8px 12px!important}
  .workspace-tabs{width:100%;border-radius:18px;gap:6px}
  .workspace-tabs #btn-debug-mode{margin-left:0}
  .command .prompt-row{flex-direction:column;align-items:stretch}
  .command #cycle-pause,.command #cycle-resume{width:100%;min-width:0}
  .command .calibration-status-card{flex-direction:column!important;align-items:stretch!important}
  .command .calibration-status-card>button{align-self:stretch;white-space:normal}
  .side-choice label{height:auto!important;min-height:44px;padding:8px;text-align:center}
  #endpoint-guide{grid-template-columns:minmax(0,1fr) minmax(0,1fr)!important;gap:6px}
  #endpoint-guide .endpoint-center{grid-column:1/-1;grid-row:2;max-width:100%}
  #endpoint-guide .endpoint-side{max-width:100%;padding:7px!important}
  #endpoint-guide .endpoint-side small{white-space:normal!important;overflow-wrap:anywhere}
  .vision-summary{max-width:calc(100% - 24px);font-size:9px;line-height:1.4;max-height:3.8em;overflow:auto}
  .motor-actions{grid-template-columns:repeat(2,minmax(0,1fr))}
  .spine{grid-template-columns:minmax(0,1fr)}
  #cal-modal .cal-rail{grid-template-columns:minmax(0,1fr)!important}
  .ivts-modal-overlay{padding:12px}
  .ivts-modal{max-height:calc(100vh - 24px);max-height:calc(100dvh - 24px)}
  .ivts-modal-body{padding:20px 18px}
  .ivts-modal-actions{padding:0 18px 18px}
  .ivts-modal-actions.stage-ends{grid-template-columns:minmax(0,1fr)}
  .ivts-modal-btn{flex:1 1 100%;padding:10px 14px}
}

@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
`;

// Clean up cheap-looking symbols and over-long static button/label text.
// (Done on the raw string since index.html itself must stay untouched.)
const cleanedHtml = consoleHtml
  .replace(/■\s*/g, '')
  .replace('← 反转', '反转')
  .replace('正转 →', '正转')
  .replace('← 左点动', '左点动')
  .replace('右点动 →', '右点动')
  .replace('＋ 加速', '加速')
  .replace('− 减速', '减速')
  .replace('查看实时准入条件 →', '查看准入条件')
  .replace('打开独立视觉标定工作区', '标定工作区')
  .replace('打开标定工作区', '标定工作区')
  .replace('软件全停：终止泵与滑台；不替代硬件急停', '')
  // Remove the "严格按顺序完成" subtitle from the START HERE header.
  .replace('<span>严格按顺序完成</span>', '<span></span>')
  // Remove the "装卸方式" legend above the loading-mode deck.
  .replace('<fieldset class="mode-deck"><legend>装卸方式</legend>', '<fieldset class="mode-deck">')
  // Rework the connection / authority row:
  //  - drop the always-visible IP field; connect() now reads a hidden input
  //    that is filled from a styled popup opened by the connect button.
  //  - keep 断开控制 grouped with 连接控制 on the left.
  //  - turn the executor authority cluster into a large capsule segmented
  //    control (green/neutral executor toggle + separated red all-stop).
  .replace(
    '<div class="connect"><input id="controller-host" class="field" aria-label="控制器 IP 或主机名" placeholder="控制器 IP / 主机名"><button id="connect-button" class="btn btn-optic" onclick="connect()">连接控制</button><button id="disconnect-button" class="btn" onclick="disconnectSafely()" disabled>断开控制</button><div id="connection-status" class="witness"><span class="dot"></span>未连接</div><div class="global-authority"><button id="btn-sys-on" class="btn" onclick="toggleSystem(true)">启用执行器</button><button id="btn-sys-off" class="btn" onclick="toggleSystem(false)">关闭执行器</button><button id="btn-stop-titration" class="btn btn-danger" onclick="stopTitration()">停止滴定</button></div></div>',
    '<div class="connect"><input id="controller-host" type="hidden" value="localhost"><div class="link-cluster"><button id="connect-button" class="btn btn-optic" onclick="openConnectDialog()">连接控制</button><button id="disconnect-button" class="btn" onclick="disconnectSafely()" disabled>断开控制</button></div><div class="global-authority auth-seg"><div class="auth-toggle"><button id="btn-sys-on" onclick="toggleSystem(true)">启用执行器</button><button id="btn-sys-off" title="关闭执行器将停止全部动作并撤销位置参考。" onclick="toggleSystem(false)">关闭执行器</button></div><span class="auth-div"></span><button id="auth-stop" class="btn-danger" onclick="stopTitration()">停止滴定</button></div></div>',
  )
  // Move the connection-status pill into the left health-witness group. Its text
  // is wrapped in a trailing <span> so setWitness() (which writes
  // node.lastChild.textContent) targets that span, letting CSS clamp long
  // failure messages (disconnectOutcome) with an ellipsis without breaking the
  // layout.
  .replace(
    '<div class="witness" id="vision-witness"><span class="dot"></span>VISION</div>',
    '<div class="witness" id="vision-witness"><span class="dot"></span>VISION</div><div id="connection-status" class="witness"><span class="dot"></span><span>未连接</span></div>',
  )
  // Default the (now hidden) host to localhost instead of location.hostname.
  .replace(
    "el('controller-host').value=location.hostname||'localhost';",
    "el('controller-host').value=location.hostname||'localhost';",
  )
  // Fix readiness logic: the last step ("选择流程") was coded as
  // allowed?'done':'pending', so it lit up as the current step even while the
  // prerequisites were unmet. Show it as blocked (fault) until it's unlocked.
  .replace(
    "?'done':'pending',allowed('START_CYCLE')?'可以选择流程并开始'",
    "?'done':'fault',allowed('START_CYCLE')?'可以选择流程并开始'",
  )
  .replace('每次装瓶和卸瓶均等待人工确认', '每步等待人工确认')
  .replace('端点自动取放；滴定区不执行装卸', '端点自动取放')
  .replace('执行装卸、示教定位、终点预检、滴定和转场完整流程', '完整自动流程')
  .replace('人工摆放瓶位 → 终点/基线预检 → 条件通过后开泵', '摆瓶→预检→开泵')
  .replace('按住正转送液 · 最长 30s', '按住正转 30s')
  // Engineering drawers expanded by default.
  .replace(/<details class="drawer">/g, '<details class="drawer" open>')
  // Tidy up verbose / slash-y static copy.
  .replace('检查 / 执行标定', '执行标定')
  .replace(
    '连续运动会清除位置参考；停止后必须重新接触并确认物理端。此滑块不影响视觉标定：自动绝对移动与示教点动使用驱动固定安全时序。',
    '连续运动将使位置参考失效；停止后须重新确认物理端。该速率不用于标定。',
  )
  .replace(
    '连续运动会清除位置参考；停止后必须重新接触并确认物理端。此滑块不影响标定：自动绝对移动与示教点动使用驱动固定安全时序。',
    '连续运动将使位置参考失效；停止后须重新确认物理端。该速率不用于标定。',
  )
  .replace(
    '连续运动会清除位置参考，停止后需重新确认物理端；此滑块不影响标定。',
    '连续运动将使位置参考失效；停止后须重新确认物理端。该速率不用于标定。',
  )
  .replace(
    '物理端确认已移到运行页“启动准备”区域；这里仅显示工程诊断信息。',
    '物理端确认位于运行页；此处为工程诊断。',
  )
  .replace(
    '物理端确认已移至运行页，此处仅显示工程诊断信息。',
    '物理端确认位于运行页；此处为工程诊断。',
  )
  .replace('未建立参考时的连续运动速度', '连续运动速度')
  // Unify terminology: 协调器 -> 执行器 (across markup and script display text).
  .replaceAll('协调器', '执行器')
  // Condense verbose copy across all pages.
  .replace('标定记录无效 · 请重新四孔示教', '标定记录无效')
  .replace('请前往标定工作区重新完成四孔示教', '前往标定工作区重新示教')
  .replace('所有视觉滴定都必须使用与当前相机模式匹配的有效标定。', '视觉滴定须使用与当前相机模式匹配的有效标定。')
  .replace('视觉滴定需与当前相机模式匹配的有效标定。', '视觉滴定须使用与当前相机模式匹配的有效标定。')
  .replace(
    '确认参考只建立坐标并锁定，现在不会移动；开始标定或滴定时，执行器才会向内安全移动 24 mm。',
    '确认物理端以锁定坐标基准；随后按示教坐标定位。',
  )
  .replace(
    '仅建立并锁定坐标，暂不移动；开始标定或滴定时才向内安全移动 24 mm。',
    '确认物理端以锁定坐标基准；随后按示教坐标定位。',
  )
  .replace(
    '仅建立并锁定坐标，暂不移动；标定与滴定均直接依据人工示教位置精确定位。',
    '确认物理端以锁定坐标基准；随后按示教坐标定位。',
  )
  .replace('等待执行器状态。摄像头预览与执行器授权相互独立。', '等待执行器状态。')
  .replace('等待执行器状态；预览与授权相互独立。', '等待执行器状态。')
  .replace(
    '确认左端或右端物理参考后开始：先在本端装入两瓶并确认，滑台逐孔移到针下由您点动对准并记录；随后自动移动到对端再装两瓶并示教其余两孔，最后返回起点保存启用。四瓶保留在托盘上，运行页即可直接开始完整流程。',
    '确认物理端后：本端装瓶并逐孔示教，换端后示教其余孔位，返回起点保存启用。',
  )
  .replace(
    '确认左/右物理参考后开始：本端装两瓶逐孔示教，自动到对端再装两瓶示教，返回起点保存启用；四瓶保留可直接运行。',
    '确认物理端后：本端装瓶并逐孔示教，换端后示教其余孔位，返回起点保存启用。',
  )
  .replace(
    '维护泵送不使用视觉终点检测，仅允许出口已接入安全废液容器时使用。按住运行，松开立即停止。',
    '维护泵送不进行终点检测。仅当出口已接入废液容器时使用；按住运行，松开即停。',
  )
  .replace(
    '维护泵送不做视觉终点检测，仅在出口已接安全废液容器时使用；按住运行，松开即停。',
    '维护泵送不进行终点检测。仅当出口已接入废液容器时使用；按住运行，松开即停。',
  )
  .replace(
    '本操作只建立坐标参考并锁定滑台，现在不会产生任何运动。之后开始滴定流程时，滑台按固定孔位与人工示教位置移动。',
    '确认后锁定坐标基准；随后按示教坐标定位。',
  )
  .replace(
    '请前往标定工作区完成两端装瓶与四孔示教；完成后四瓶保留在托盘上，可直接开始完整流程。',
    '请完成两端装瓶与四孔示教；完成后四瓶保留于托盘，可开始完整流程。',
  )
  .replace('端点装卸需要操作者逐步确认', '端点装卸需逐步确认')
  // Drop the raw coordinate suffixes and reword to a cleaner "<side>确认".
  .replace('确认左端 X=0', '左端确认')
  .replace('确认右端 X=240', '右端确认')
  .replace('每步等待人工确认', '每步需人工确认')
  // Calibration detail header: drop "返回运行页" and the redundant "软件全停"
  // (global stop already lives in the top bar), keep only the exit button and
  // shorten its label. NOTE: the ■ glyph was stripped by the first replace above,
  // so match the de-glyphed "软件全停".
  .replace(
    '<div><button id="cal-close-view" class="btn" onclick="setWorkspace(\'operations\')">返回运行页（不中止）</button> <button id="cal-exit" class="btn cal-exit" onclick="exitCalibration()">退出标定并安全返回</button> <button class="btn btn-danger" onclick="sendCycleAbort()">软件全停</button></div>',
    '<div><button id="cal-exit" class="btn cal-exit" onclick="exitCalibration()">退出标定</button></div>',
  )
  // Trim the verbose calibration action-button labels down to the physical fact
  // each one confirms; the consequence copy lives in the guide text beneath.
  .replace('本端两瓶已装好 · 双手已离开', '本端两瓶已装好')
  // Remove the "01"/"02" index caps (and their blue accent bar via CSS) from the
  // two engineering drawers.
  .replace('<summary><span class="cap">01</span>&nbsp;滑台详细状态</summary>', '<summary>滑台详细状态</summary>')
  .replace('<summary><span class="cap">02</span>&nbsp;独立步进电机</summary>', '<summary>独立步进电机</summary>')
  // Wrap the pump-state readout in a composed status card (mono label header +
  // live value with a status dot). Inner id/classes are preserved so the JS that
  // updates its text/state classes keeps working.
  .replace(
    '<div id="maintenance-pump-state" class="service-state">泵状态未建立</div>',
    '<div class="pump-state-card"><div class="pump-state-label"><span class="cap">PUMP STATE</span><span>泵驱动状态</span></div><div id="maintenance-pump-state" class="service-state">泵状态未建立</div></div>',
  )
  // Give the "查看准入条件" CTA an English cap + display font to match the left label.
  .replace(
    '<span>查看准入条件</span>',
    '<span class="cal-link-cta"><span class="cap">ADMISSION</span><strong>查看准入条件</strong></span>',
  )
  // Add a service-monitor video panel to the maintenance page and turn it into a
  // full-width two-column layout.
  .replace(
    '<div class="maintenance-grid"><section class="panel service-panel">',
    '<div class="maintenance-grid"><section class="panel maint-optical" aria-labelledby="maint-optical-title"><div class="panel-head"><h2 id="maint-optical-title">SERVICE MONITOR</h2><span>MAINTENANCE VIEW</span></div><figure class="viewport maint-viewport"><div class="hud"><span class="tag warn">维护监控</span></div><div class="maint-view-empty">泵维护监控画面<br><small>连接控制后显示实时预览</small></div></figure><div class="metrics" style="grid-template-columns:repeat(2,minmax(0,1fr))"><div class="metric"><label>操作方式</label><strong>按住运行，松开即停</strong></div><div class="metric"><label>单次上限</label><strong>最长 30 秒</strong></div></div></section><section class="panel service-panel">',
  );

// Physically move the two engineering drawers into the operations bay so they
// fill the empty space under the process column and under the video, instead of
// leaving a gap. IDs are preserved, so the imperative JS (getElementById) keeps
// working regardless of DOM position.
function relocateEngineering(html: string): string {
  const eng = html.match(/<section class="engineering">[\s\S]*?<\/section>/);
  if (!eng) return html;
  const inner = eng[0]
    .replace(/^<section class="engineering">/, '')
    .replace(/<\/section>$/, '');
  const withoutEng = html.replace(eng[0], '');
  // Inject the drawers as direct children of .bay, right before it closes
  // (after the command aside). Whitespace-tolerant match; use a replacer fn so
  // the injected HTML is never treated as a $-pattern.
  const injected = withoutEng.replace(
    /<\/aside>\s*<\/section>/,
    () => `</aside>\n${inner}\n</section>`,
  );
  // Safety: if the anchor wasn't found, keep the widgets where they were rather
  // than dropping them entirely.
  return injected === withoutEng ? html : injected;
}

const structuredHtml = relocateEngineering(cleanedHtml);

const refinedHtml = structuredHtml.includes('</head>')
  ? structuredHtml.replace('</head>', `${REFINEMENT}</head>`)
  : REFINEMENT + structuredHtml;

// Purely-visual hold feedback for the two maintenance pump buttons: while held,
// a fill sweeps across the button over the button's own duration (10s prime /
// 30s flush, parsed from the label) and an elapsed-time readout counts up; on
// release the fill drains back slowly. This layers on top of the existing pump
// arming/keepalive logic without interfering with it (extra listeners only,
// driven through CSS custom properties).
const HOLD_SCRIPT = `
<script>
(function(){
  function init(id){
    var btn=document.getElementById(id);if(!btn)return;
    var m=(btn.textContent||'').match(/(\\d+(?:\\.\\d+)?)\\s*s/);
    var dur=(m?parseFloat(m[1]):10)*1000;
    var raf=null,start=0,fill=0,active=false,relStart=0,relFrom=0;
    function fmt(ms){return (ms/1000).toFixed(1)+'s';}
    function paint(pct,ms){
      btn.style.setProperty('--hold-fill',pct.toFixed(2)+'%');
      btn.style.setProperty('--hold-time','"'+fmt(ms)+'"');
      btn.style.setProperty('--hold-edge',pct>0.1&&pct<99.9?'1':'0');
    }
    function press(){
      if(btn.dataset.pumpLive!=='1'){
        if(active){active=false;if(raf)cancelAnimationFrame(raf);relFrom=fill;relStart=Date.now();release();}
        return;
      }
      var e=Date.now()-start;if(e>dur)e=dur;fill=e/dur*100;paint(fill,e);if(active)raf=requestAnimationFrame(press);
    }
    function release(){var t=Date.now()-relStart;var relDur=800+relFrom*20;var pct=relFrom*(1-t/relDur);if(pct<=0){fill=0;paint(0,0);return;}fill=pct;paint(pct,pct/100*dur);raf=requestAnimationFrame(release);}
    function down(){
      if(active)return;
      requestAnimationFrame(function(){
        if(btn.dataset.pumpLive!=='1'||active)return;
        active=true;if(raf)cancelAnimationFrame(raf);fill=0;start=Date.now();press();
      });
    }
    function up(){if(!active)return;active=false;if(raf)cancelAnimationFrame(raf);relFrom=fill;relStart=Date.now();release();}
    btn.addEventListener('pointerdown',down);
    btn.addEventListener('pointerup',up);
    btn.addEventListener('pointercancel',up);
    btn.addEventListener('lostpointercapture',up);
    window.addEventListener('pointerup',up);
    btn.addEventListener('keydown',function(e){if((e.key===' '||e.key==='Enter')&&!e.repeat)down();});
    btn.addEventListener('keyup',function(e){if(e.key===' '||e.key==='Enter')up();});
    paint(0,0);
  }
  function syncAllStop(){
    var stopBtn=document.querySelector('.global-authority .btn-danger');
    var disc=document.getElementById('disconnect-button');
    if(!stopBtn||!disc)return;
    var sync=function(){stopBtn.disabled=disc.disabled;};
    sync();
    new MutationObserver(sync).observe(disc,{attributes:true,attributeFilter:['disabled']});
  }
  /* ---- Unified dialog: replaces native alert()/confirm() with one cohesive,
     centered, premium modal shared across every page ---- */
  var ICON_INFO='<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 8h.01M11 12h1v4h1"/></svg>';
  var ICON_WARN='<svg viewBox="0 0 24 24"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/></svg>';
  var dismissDialog=null,dialogSequence=0;
  function dialog(opts){
    if(dismissDialog)dismissDialog();
    return new Promise(function(resolve){
      var previousFocus=document.activeElement,closed=false;
      var isConfirm=!!opts.confirm;
      var hasInput=!!opts.input;
      var hasCancel=isConfirm||hasInput||!!opts.cancelText;
      var overlay=document.createElement('div');
      overlay.className='ivts-modal-overlay';
      var modal=document.createElement('div');
      modal.className='ivts-modal'+(opts.tone==='danger'?' danger':'');
      modal.setAttribute('role','dialog');modal.setAttribute('aria-modal','true');
      modal.tabIndex=-1;
      modal.innerHTML=
        '<div class="ivts-modal-body">'
        +'<div class="ivts-modal-head">'
        +'<div class="ivts-modal-icon">'+(opts.tone==='danger'?ICON_WARN:ICON_INFO)+'</div>'
        +'<div><p class="ivts-modal-kicker">'+(opts.kicker||(isConfirm?'CONFIRM':'NOTICE'))+'</p>'
        +'<h3 class="ivts-modal-title"></h3></div></div>'
        +'<p class="ivts-modal-msg"></p></div>'
        +'<div class="ivts-modal-actions"></div>';
      modal.querySelector('.ivts-modal-title').textContent=opts.title||(isConfirm?'安全确认':'系统提示');
      var titleId='ivts-dialog-title-'+(++dialogSequence);
      modal.querySelector('.ivts-modal-title').id=titleId;
      modal.setAttribute('aria-labelledby',titleId);
      modal.querySelector('.ivts-modal-msg').textContent=opts.message||'';
      var inputEl=null;
      if(hasInput){
        inputEl=document.createElement('input');
        inputEl.className='ivts-modal-input';
        inputEl.type='text';
        inputEl.value=opts.input.value||'';
        if(opts.input.placeholder)inputEl.placeholder=opts.input.placeholder;
        modal.querySelector('.ivts-modal-body').appendChild(inputEl);
      }
      var actions=modal.querySelector('.ivts-modal-actions');
      if(opts.actionLayout==='stage-ends')actions.classList.add('stage-ends');
      function result(commit){return hasInput?(commit?inputEl.value:null):(commit);}
      function finish(value){
        if(closed)return;
        closed=true;
        if(dismissDialog===dismiss)dismissDialog=null;
        modal.querySelectorAll('button,input').forEach(function(node){node.disabled=true;});
        overlay.classList.remove('show');
        overlay.style.pointerEvents='none';
        window.removeEventListener('keydown',onKey,true);
        setTimeout(function(){if(overlay.parentNode)overlay.parentNode.removeChild(overlay);},240);
        if(previousFocus&&previousFocus.isConnected&&previousFocus.focus)previousFocus.focus();
        resolve(value);
      }
      function close(commit){finish(result(commit));}
      function dismiss(){finish(hasInput||opts.choices?null:false);}
      dismissDialog=dismiss;
      var ok=null;
      if(opts.choices&&opts.choices.length){
        // Multi-choice dialog: each choice resolves with its value; Escape /
        // outside-click resolves null (never triggers an action implicitly).
        var closeWith=finish;
        close=function(_commit){closeWith(null);};
        opts.choices.forEach(function(choice){
          var btn=document.createElement('button');
          btn.className='ivts-modal-btn '+(choice.kind==='primary'?'primary':'ghost');
          btn.textContent=choice.label;
          btn.addEventListener('click',function(){closeWith(choice.value);});
          actions.appendChild(btn);
          if(choice.kind==='primary')ok=btn;
        });
      }else{
        if(hasCancel){
          var cancel=document.createElement('button');
          cancel.className='ivts-modal-btn ghost';cancel.textContent=opts.cancelText||'取消';
          cancel.addEventListener('click',function(){close(false);});
          actions.appendChild(cancel);
        }
        ok=document.createElement('button');
        ok.className='ivts-modal-btn primary';ok.textContent=opts.confirmText||'确定';
        ok.addEventListener('click',function(){close(true);});
        actions.appendChild(ok);
      }
      // Click anywhere outside the modal closes it (cancel for cancelable
      // dialogs, dismiss for plain notices; null for multi-choice).
      overlay.addEventListener('click',function(e){if(e.target===overlay)close(!hasCancel);});
      function onKey(e){
        if(closed)return;
        if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();close(!hasCancel);return;}
        if(e.key==='Tab'){
          var focusable=Array.prototype.slice.call(modal.querySelectorAll('button:not(:disabled),input:not(:disabled),[tabindex="0"]'));
          var at=focusable.indexOf(document.activeElement);
          if(focusable.length){e.preventDefault();focusable[(at+(e.shiftKey?-1:1)+focusable.length)%focusable.length].focus();}
          return;
        }
        if(e.key==='Enter'){
          e.preventDefault();e.stopImmediatePropagation();
          if(e.repeat)return;
          var focused=document.activeElement;
          if(focused&&focused.tagName==='BUTTON'&&modal.contains(focused))focused.click();
          else if(!(opts.choices&&opts.choices.length))close(true);
        }
      }
      window.addEventListener('keydown',onKey,true);
      overlay.appendChild(modal);
      document.body.appendChild(overlay);
      requestAnimationFrame(function(){
        if(closed)return;
        overlay.classList.add('show');
        var first=inputEl||actions.querySelector('.ghost')||ok||modal;
        first.focus();
        // Place the caret at the end without selecting (no blue highlight).
        if(inputEl){var v=inputEl.value;inputEl.value='';inputEl.value=v;}
      });
    });
  }
  // Connect button opens a styled address prompt (default localhost), then
  // fills the hidden #controller-host and runs the original connect().
  window.openConnectDialog=function(){
    if(typeof connectionPhase!=='undefined'&&(connectionPhase==='CONNECTING'||connectionPhase==='DISCONNECTING'))return;
    var f=document.getElementById('controller-host');
    var cur=(f&&f.value)?f.value:(location.hostname||'localhost');
    dialog({
      kicker:'CONNECT',title:'连接控制器',
      message:'输入 rosbridge 控制器的 IP 地址或主机名。连接后可安全断开。',
      input:{value:cur,placeholder:'localhost'},
      confirmText:'连接',cancelText:'取消'
    }).then(function(val){
      if(val==null)return;
      var host=String(val).trim();if(!host)return;
      if(f)f.value=host;
      if(typeof connect==='function')connect();
    });
  };
  function installDialogs(){
    // The control layer cancels pending confirmations on disconnect or navigation.
    // Forward that cancellation to the styled dialog that replaced the base modal.
    var origCloseConfirm=window.closeConfirm;
    window.closeConfirm=function(result){
      if(!result&&dismissDialog)dismissDialog();
      if(typeof origCloseConfirm==='function')return origCloseConfirm(result);
    };
    // alert(): non-blocking styled notice (return value unused by callers).
    window.alert=function(msg){var tone=/停止|失败|无效|禁止|锁定|不允许|无法|急停|观察/.test(String(msg))?'danger':undefined;dialog({message:String(msg==null?'':msg),tone:tone});};
    // prompt(): premium input modal. Resolves the entered string or null, so
    // callers must await it (the stock page wraps calls in Promise.resolve).
    window.prompt=function(message,defaultValue){return dialog({kicker:'INPUT',title:'输入数值',message:String(message==null?'':message),input:{value:defaultValue==null?'':String(defaultValue)},confirmText:'确定',cancelText:'取消'});};
    // Route stock openConfirm() (pump prime/flush, calibration start, etc.)
    // through the same overlay so the safety dialog is actually visible.
    var origOpenConfirm=window.openConfirm;
    if(typeof origOpenConfirm==='function'&&!origOpenConfirm.__ivtsWrapped){
      var wrappedConfirm=function(opts){
        opts=opts||{};
        var parts=[];
        if(opts.body)parts.push(String(opts.body));
        if(opts.note)parts.push(String(opts.note));
        return dialog({
          confirm:true,tone:'danger',kicker:'SAFETY',
          title:opts.title||'操作确认',
          message:parts.join(String.fromCharCode(10,10)),
          confirmText:opts.accept||'确认操作',
          cancelText:'返回检查'
        });
      };
      wrappedConfirm.__ivtsWrapped=true;
      window.openConfirm=wrappedConfirm;
    }
    // The only confirm() lives inside startManualMotor (continuous-motion safety).
    // Wrap that global so its guards + confirm use the styled modal, while the
    // original function still runs with its own closure (keepalive/stop timers
    // stay intact) by forcing its internal confirm() to pass.
    var origStart=window.startManualMotor;
    if(typeof origStart==='function'){
      window.startManualMotor=function(direction){
        if(typeof stageReferenceLocked==='function'&&stageReferenceLocked()){alert('物理端已确认，滑台手动控制已锁定');return;}
        if(typeof manualAllowed==='function'&&!manualAllowed()){alert('当前状态不允许手动滑台');return;}
        var generation=rosGeneration,state=coord.state,epoch=coord.stage&&coord.stage.reference_epoch;
        dialog({
          confirm:true,tone:'danger',title:'连续运动安全确认',kicker:'SAFETY',
          message:'连续运动无限位传感器，须持续观察并及时停止。是否继续？',
          confirmText:'继续运行',cancelText:'取消'
        }).then(function(okToRun){
          if(!okToRun||generation!==rosGeneration||state!==coord.state||epoch!==(coord.stage&&coord.stage.reference_epoch))return;
          var nativeConfirm=window.confirm;
          window.confirm=function(){return true;};
          try{origStart(direction);}finally{window.confirm=nativeConfirm;}
        });
      };
    }
  }

  // Fixed-width status pill: full text on hover (title), and a gentle marquee
  // when the message is too long to fit (instead of stretching the pill).
  function syncStatusTitle(){
    var pill=document.getElementById('connection-status');if(!pill)return;
    var txt=pill.querySelector('span:last-child');if(!txt)return;
    var apply=function(){
      pill.title=txt.textContent||'';
      pill.classList.remove('cs-scroll');
      requestAnimationFrame(function(){
        var over=txt.scrollWidth-txt.clientWidth;
        if(over>2){pill.style.setProperty('--cs-shift',(-over-6)+'px');pill.classList.add('cs-scroll');}
        else{pill.style.removeProperty('--cs-shift');}
      });
    };
    apply();
    new MutationObserver(apply).observe(txt,{childList:true,characterData:true,subtree:true});
  }
  // Collapse toggle (top-right chevron) for the readiness rail.
  function initReadinessCollapse(){
    var section=document.getElementById('startup-readiness');if(!section)return;
    var head=section.querySelector('.panel-head');if(!head)return;
    if(head.querySelector('.panel-collapse'))return;
    var btn=document.createElement('button');
    btn.type='button';btn.className='panel-collapse';
    btn.title='收起 / 展开';btn.setAttribute('aria-label','收起或展开启动准备');
    btn.innerHTML='<svg viewBox="0 0 24 24"><polyline points="6 9 12 15 18 9"/></svg>';
    head.appendChild(btn);
    function set(c){section.classList.toggle('collapsed',c);btn.setAttribute('aria-expanded',String(!c));try{localStorage.setItem('ivts.readyCollapsed',c?'1':'0');}catch(_){}}
    btn.addEventListener('click',function(){set(!section.classList.contains('collapsed'));});
    var saved='0';try{saved=localStorage.getItem('ivts.readyCollapsed')||'0';}catch(_){}
    set(saved==='1');
  }
  // Single shared live camera viewport reused across pages. Capture stays
  // CONTINUOUS in the background (one MJPEG consumer, driven by connection +
  // camera-readiness, never by which tab is shown). To eliminate the flash on
  // page switch we never let this element hit display:none: when its page is
  // not visible it lives in an off-screen keep-alive host (still rendered, so
  // the stream stays warm and the last frame is preserved), and it is moved
  // into the active page's slot SYNCHRONOUSLY before paint, so the frame is
  // carried over with no reload.
  function ensureKeepAlive(){
    var h=document.getElementById('video-keepalive');
    if(!h){h=document.createElement('div');h.id='video-keepalive';h.setAttribute('aria-hidden','true');document.body.appendChild(h);}
    return h;
  }
  // Which container the viewport belongs in right now (null => keep-alive host).
  // There is exactly ONE video element in the whole console, and this function is
  // the single authority on where it lives. Placement is decided purely by the
  // visible workspace, never by whether the calibration flow happens to be
  // running: previously we returned undefined ("app owns it") while calibration
  // was active, and since the stock renderCalibration unconditionally parks the
  // viewport in .cal-video-home, leaving the calibration page stranded the one
  // and only video inside a hidden page -- the run and maintenance pages went
  // black, and a half-placed frame showed up as a squashed strip at the bottom
  // of the calibration page.
  function currentVideoSlot(){
    var active=false;try{var st=String((coord&&coord.state)||'');active=!!(coord&&coord.calibration&&coord.calibration.active&&(st.indexOf('CAL_')===0||(st==='REFERENCE_EXIT'&&coord.reference_exit_purpose==='START_CALIBRATION')));}catch(_){}
    var ws='';try{ws=currentWorkspace;}catch(_){}
    if(ws==='operations'){var o=document.querySelector('.optical');return o?{host:o,before:o.querySelector('.metrics')}:null;}
    if(ws==='calibration'){
      // While the flow is live the detail column (left half) owns the frame via its
      // own cal-video-home; otherwise the landing metrology panel shows it.
      if(active){var home=document.getElementById('cal-video-home');if(home)return {host:home,before:null};}
      var w=document.getElementById('calibration-workspace-home');return w?{host:w,before:null}:null;
    }
    if(ws==='maintenance'){var m=document.querySelector('.maint-optical');return m?{host:m,before:m.querySelector('.metrics')}:null;}
    return null;
  }
  function placeCalViewport(){
    var vp=document.getElementById('viewport');if(!vp)return;
    var slot=currentVideoSlot();
    var wsHome=document.getElementById('calibration-workspace-home');
    if(wsHome)wsHome.classList.toggle('has-live-video',!!(slot&&slot.host===wsHome));
    // (Reverted) The detail flow is the stock secondary page again, so we no longer
    // flip <body> into an embedded split layout.
    var target=slot?slot.host:ensureKeepAlive(),before=slot?slot.before:null;
    if(vp.parentElement!==target){
      if(before&&before.parentElement===target)target.insertBefore(vp,before);
      else target.appendChild(vp);
      try{calViewportInModal=(target.id==='cal-video-home');}catch(_){}
      requestAnimationFrame(function(){try{drawOverlay();}catch(_){}});
    }
  }
  // The stock detail flow (#cal-modal) is a position:fixed full-screen overlay.
  // Per the requested layout it must instead live in the LEFT half of the existing
  // calibration page, with the original video/metrology panel kept on the RIGHT.
  // Move it into the dashboard once, ahead of calibration-workspace-home, so the
  // 2-column grid (see body.cal-live CSS) puts the whole flow on the left.
  function relocateCalDetail(){
    // Keep the embedded-calibration class present so all the polished component
    // styling keyed on it (result card, teach card, slot map, stats, phase rail,
    // prompt, quality) applies to the secondary calibration page. The structural
    // bits of that class (in-flow position, transparent flush shell, 2-col layout)
    // are overridden by the higher-specificity #cal-modal rules, which present it as
    // a proper centred secondary-page card. Idempotent, so it is safe every tick.
    var modal=document.getElementById('cal-modal');
    if(modal)modal.classList.add('embedded-calibration');
  }
  function initCalViewport(){
    relocateCalDetail();
    ensureKeepAlive();placeCalViewport();
    // Reposition before the browser paints whenever a workspace's visibility
    // flips (MutationObserver callbacks run as microtasks, ahead of paint), so
    // the video is already in the visible slot and never shows a blank frame.
    try{
      var mo=new MutationObserver(function(){placeCalViewport();});
      document.querySelectorAll('.workspace').forEach(function(n){mo.observe(n,{attributes:true,attributeFilter:['hidden']});});
      var modal=document.getElementById('cal-modal');
      if(modal)mo.observe(modal,{attributes:true,attributeFilter:['hidden']});
    }catch(_){}
    // The stock renderCalibration re-parents the viewport into .cal-video-home on
    // every status tick, regardless of which page is on screen. Rather than fight
    // it on a timer (which is what produced the flashing / stranded frame), take
    // the correction into the same synchronous pass: run it, then immediately put
    // the frame where the visible page needs it. Top-level function declarations
    // are properties of the global object, so reassigning here also changes what
    // the stock call sites resolve to.
    try{
      var stockRender=window.renderCalibration;
      if(typeof stockRender==='function'&&!stockRender.__ivtsWrapped){
        var wrapped=function(){
          var r=stockRender.apply(this,arguments);
          // Stock renderCalibration re-parents #cal-modal into
          // calibration-workspace-home whenever calibration is active. That undoes
          // our embed (modal belongs in the dashboard's LEFT column) and, because
          // cal-live hides calibration-workspace-home, it also hides the modal --
          // leaving only the preflight panel on screen. Move it back every tick.
          try{relocateCalDetail();}catch(_){}
          try{placeCalViewport();}catch(_){}
          try{refineCalActions();}catch(_){}
          try{refineCalResult();}catch(_){}
          return r;
        };
        wrapped.__ivtsWrapped=true;
        window.renderCalibration=wrapped;
      }
    }catch(_){}
    setInterval(placeCalViewport,500);
  }
  // Keep the header exit button terse; the consequence copy ("结果不保存，
  // 瓶保留在托盘上") lives in the exit prompt itself.
  function refineCalActions(){
    var pending=false;
    try{pending=!!(coord&&coord.calibration&&coord.calibration.exit_pending);}catch(_){}
    var exit=document.getElementById('cal-exit');
    if(exit){var xl=pending?'退出已请求':'退出标定';if(exit.textContent!==xl)exit.textContent=xl;}
  }
  // The signed-value readout ("<primary> · <secondary>") is rendered as one flat
  // text node that reads as a cramped, ugly single line. Split it into a large
  // primary figure with a muted secondary line beneath so the tile matches the
  // premium label/value styling used elsewhere.
  function refineCalResult(){
    var el=document.getElementById('cal-result-value');if(!el)return;
    var raw=(el.textContent||'').trim();
    if(el.querySelector('.cal-value-main')&&el.getAttribute('data-raw')===raw)return;
    var parts=raw.split(' · ');
    el.setAttribute('data-raw',raw);
    el.replaceChildren();
    var main=document.createElement('span');main.className='cal-value-main';
    main.textContent=parts[0]||raw;
    el.appendChild(main);
    if(parts.length>1){
      var sub=document.createElement('span');sub.className='cal-value-sub';
      sub.textContent=parts.slice(1).join(' · ');
      el.appendChild(sub);
    }
  }
  // Reformat the flat contract readout strings into premium label-over-value
  // tiles. The source app rebuilds these spans (~every 500ms) as single text
  // nodes; we observe each grid's childList and re-split on the next microtask.
  function initContractChips(){
    var PREFIXES=['参考侧','驱动 X','协调器 X','执行器 X','参考代次','滑台状态','格式','捕获','分析','帧率 捕获/解码','帧率','视觉处理','心跳'];
    function longestPrefix(t){
      var best='';
      for(var i=0;i<PREFIXES.length;i++){var p=PREFIXES[i];if(t.indexOf(p)===0&&p.length>best.length)best=p;}
      return best;
    }
    function formatGrid(grid){
      if(!grid)return;
      var spans=grid.querySelectorAll(':scope > span');
      for(var i=0;i<spans.length;i++){
        var s=spans[i];
        if(s.querySelector('.cv'))continue; // already formatted this render
        var raw=(s.textContent||'').trim();if(!raw)continue;
        var p=longestPrefix(raw);
        var label=p||raw,value=p?raw.slice(p.length).trim():'';
        s.replaceChildren();
        var k=document.createElement('i');k.className='ck';k.textContent=label;
        var v=document.createElement('b');v.className='cv';v.textContent=value||'—';
        s.appendChild(k);s.appendChild(v);
      }
    }
    function inject(grid,title){
      if(!grid||!grid.parentElement)return;
      var prev=grid.previousElementSibling;
      if(prev&&prev.classList&&prev.classList.contains('contract-title'))return;
      var h=document.createElement('div');h.className='contract-title';h.textContent=title;
      grid.parentElement.insertBefore(h,grid);
    }
    var ref=document.getElementById('cal-reference-contract');
    var cam=document.getElementById('cal-camera-contract');
    inject(ref,'STAGE REFERENCE');inject(cam,'CAMERA PIPELINE');
    function run(){formatGrid(ref);formatGrid(cam);}
    run();
    try{
      var mo=new MutationObserver(function(){run();});
      if(ref)mo.observe(ref,{childList:true});
      if(cam)mo.observe(cam,{childList:true});
    }catch(_){}
    setInterval(run,500);
  }
  // Don't claim READY before any data has arrived. While disconnected, force
  // the header pill to a neutral STANDBY (grey dot); only glow green when the
  // app is connected AND actually reports READY. Rewrites run before paint via
  // the observer, and are guarded so they never loop or flash.
  function initReadinessGate(){
    var pill=document.getElementById('cal-readiness-code');if(!pill)return;
    var mo=null,forced=false;
    function connected(){try{return !!(coord&&coord.state&&coord.state!=='DISCONNECTED');}catch(_){return false;}}
    function isReady(){try{return !!(coord&&coord.state==='READY');}catch(_){return false;}}
    // Drive off the data model (coord.state), never off pill.textContent -- the i18n
    // layer rewrites that text, and reading it back would make this observer fight the
    // translator in an endless synchronous ping-pong (STANDBY -> translated -> STANDBY).
    // The forced flag remembers that we already wrote STANDBY so a translated value
    // doesn't look like "not STANDBY" and retrigger a write.
    function apply(){
      if(!connected()){
        pill.classList.remove('is-ready');
        if(!forced){
          forced=true;
          if(mo)mo.disconnect();
          pill.textContent='STANDBY';
          if(mo)mo.observe(pill,{childList:true,characterData:true,subtree:true});
        }
        return;
      }
      forced=false;
      pill.classList.toggle('is-ready',isReady());
    }
    apply();
    try{mo=new MutationObserver(apply);mo.observe(pill,{childList:true,characterData:true,subtree:true});}catch(_){}
    setInterval(apply,500);
  }
  function initI18n(){
    // Auto-generated bilingual dictionaries (longest-first substring replace).
    var BIG=[["暂停本次流程", "Pause this run"], ["继续本次流程", "Resume this run"], ["本端装瓶", "Load this end"], ["示教前两孔", "Teach first pair"], ["对端装瓶", "Load far end"], ["示教后两孔", "Teach second pair"], ["返回起点完成", "Return & finish"], ["本端两瓶已装好 · 双手已离开", "Both Bottles Loaded · hands clear"], ["本端两瓶已装好", "Both Bottles Loaded"], ["记住本孔针下位置", "Remember this slot's needle position"], ["开始四孔示教标定", "Start four-slot teach calibration"], ["四孔示教标定不可用", "Four-slot teach calibration unavailable"], ["两端各装一次瓶，四孔按扫描顺序逐孔示教。", "Load two bottles at each end; the four slots are taught one by one in sweep order."], ["两端各装一次瓶，四孔逐孔示教", "Two loads (one per end), four slots taught in turn"], ["4号瓶", "Bottle 4"], ["3号瓶", "Bottle 3"], ["2号瓶", "Bottle 2"], ["1号瓶", "Bottle 1"], ["示教顺序", "Teach order"], ["已示教", "taught"], ["当前目标", "current target"], ["孔完成", "slots done"], ["确认左端已装好 1号、2号瓶", "Confirm left load · bottles 1 & 2"], ["确认右端已装好 3号、4号瓶", "Confirm right load · bottles 3 & 4"], ["确认左端已卸下 1号、2号瓶", "Confirm left unload · bottles 1 & 2"], ["确认右端已卸下 3号、4号瓶", "Confirm right unload · bottles 3 & 4"], ["本端装入两瓶", "Load pair at this end"], ["卸下已反应的两瓶", "Unload the reacted pair"], ["按示教坐标绝对定位", "Absolute move to taught position"], ["移动到另一工作端交接", "Moving to the other end for handoff"], ["四孔示教记录有效", "Four-slot teach record valid"], ["必须先完成四孔示教标定", "Complete the four-slot teach calibration first"], ["四孔示教标定有效 · 可完整运行", "Four-slot teach calibration valid · full run ready"], ["未标定 · 完整流程锁定", "Not calibrated · full run locked"], ["请前往标定工作区完成两端装瓶与四孔示教；完成后四瓶保留在托盘上，可直接开始完整流程。", "Go to the calibration workspace to load both ends and teach all four slots; the bottles stay on the tray and the full run can start right away."], ["摆瓶→预检→开泵", "Place → pre-check → pump"], ["【左端起】标定后四瓶就位：顺序滴定 4号(24)→3号(88)→2号(152)→1号(216) → 最右端卸装3、4号 → 滴定3号→4号 → 最左端卸装1、2号 → 滴定2号→1号 → 循环", "[Left start] Four bottles in place after calibration: titrate 4(24)→3(88)→2(152)→1(216) → swap bottles 3&4 at the far right → titrate 3→4 → swap bottles 1&2 at the far left → titrate 2→1 → repeat"], ["【右端起】标定后四瓶就位：顺序滴定 1号(216)→2号(152)→3号(88)→4号(24) → 最左端卸装1、2号 → 滴定2号→1号 → 最右端卸装3、4号 → 滴定3号→4号 → 循环", "[Right start] Four bottles in place after calibration: titrate 1(216)→2(152)→3(88)→4(24) → swap bottles 1&2 at the far left → titrate 2→1 → swap bottles 3&4 at the far right → titrate 3→4 → repeat"], ["演练循环已完成一整圈，参考仍然有效；实机流程会持续循环直到人工暂停或全停。", "The rehearsal completed one full loop; the reference is still valid. On the real machine the cycle keeps repeating until an operator pause or all-stop."], ["拒绝启动：必须先完成四孔示教标定。", "Start refused: complete the four-slot teach calibration first."], ["必须先完成四孔示教标定（两端各装两瓶并逐孔记录针下位置）", "Complete the four-slot teach calibration first (load two bottles at each end and record every slot's needle position)"], ["示教标定进行中，禁止启动完整流程", "Teach calibration in progress; the full run cannot start"], ["装瓶确认完成，滑台正在把", "Load confirmed; the stage is moving"], ["移动到针下，请勿触碰设备。", "under the needle. Do not touch the equipment."], ["已记录本孔针下位置，滑台正在移动到下一孔，请勿触碰设备。", "This slot's needle position is recorded; the stage is moving to the next slot. Do not touch the equipment."], ["前两孔已记录，滑台正在移动到对端工作位进行第二次装瓶，请勿触碰设备。", "First two slots recorded; the stage is moving to the far working end for the second load. Do not touch the equipment."], ["四个孔位针下位置全部记录完成，正在返回起点；到达后立即保存并启用。", "All four needle positions are recorded; returning to the start end. The record is saved and enabled on arrival."], ["四孔示教标定完成并已保存启用；四只瓶保留在托盘上，返回运行页点击“开始流程”即可直接顺序滴定。", "Four-slot teach calibration saved and enabled; all four bottles stay on the tray. Back on the run page, click Start to titrate them in order right away."], ["已退出示教标定，本次结果未保存；托盘上已装入的瓶保持原位。", "Teach calibration exited without saving; any bottles already loaded stay on the tray."], ["退出已请求，正在返回起点；托盘上已装入的瓶保持原位，本次结果不保存。", "Exit requested; returning to the start end. Loaded bottles stay in place and this run is not saved."], ["已到针下：使用点动把瓶口中心精确对准针头正下方，然后点击“记住本孔针下位置”。", "is under the needle: jog until the bottle mouth is exactly under the needle, then click \u201cRemember this slot's needle position\u201d."], ["退出已请求", "Exit requested"], ["退出标定", "Exit calibration"], ["确认标定瓶已卸下", "Confirm the calibration bottle is unloaded"], ["本次标定已在上一步被请求退出，卸下后结果将被放弃，不会写入。", "Exit was requested in the previous step; once unloaded this run is discarded and nothing is written."], ["卸下后本次标定结果将被保存并启用。若要放弃，请改用上方“退出标定并安全返回”。", "Once unloaded, this calibration is saved and enabled. To discard it instead, use \u201CExit calibration and return safely\u201D above."], ["管路预充运行中 · 松开按钮立即停止。", "Line priming running \u00B7 release the button to stop immediately."], ["管路冲洗运行中 · 松开按钮立即停止。", "Line flushing running \u00B7 release the button to stop immediately."], ["泵维护已停止，管路已断电。", "Pump maintenance stopped; the line is de-energised."], ["已达到本次维护泵送的最长时间，泵已自动停止。", "The maximum duration for this maintenance run was reached; the pump stopped automatically."], ["保持信号中断，泵已立即停止。", "The hold signal was lost; the pump stopped immediately."], ["调试模式运行中 · 全部状态、视频与视觉数据均为本机模拟，未连接真实控制器", "Simulation mode running · all state, video and vision data are locally simulated; no real controller is connected"], ["调试模式已开启：以下全部数据均为本机模拟，未连接任何真实硬件。", "Simulation mode on: all data below is locally simulated; no real hardware is connected."], ["调试模式：不连接控制器，用本机模拟数据演练全流程", "Simulation mode: rehearse the full workflow with locally simulated data, no controller required"], ["标定准备：按示教坐标定位。", "Calibration prep: positioning to taught coordinates."], ["参考已确认并锁定，现在不会移动。开始标定或滴定时按示教坐标定位。", "Reference confirmed and locked; it will not move now. Calibration and titration start from taught coordinates."], ["软件全停完成 · 参考已失效。人工回到物理端并重新确认参考后才能继续。", "Software stop complete · reference invalidated. Manually return to the physical end and re-confirm the reference before continuing."], ["自动定位完成。请结合实时瓶底偏差，并从正面和侧面确认：标定瓶中心轴已经准确位于针头正下方。", "Auto-alignment complete. Using the live bottle-bottom deviation, confirm from the front and side that the calibration bottle center axis is accurately directly below the needle."], ["已进入有限点动示教。请点动到标定瓶中心位于针头正下方后确认。", "Limited jog teaching entered. Jog until the calibration bottle center is directly below the needle, then confirm."], ["视觉定位标定已保存并启用，现在可以开始滴定流程。", "Vision alignment calibration saved and enabled; the titration workflow can now start."], ["退出已请求，正在安全返回装卸位。请在返回后卸下标定瓶。", "Exit requested, safely returning to the load position. Unload the calibration bottle once it arrives."], ["已返回装卸位。请卸下标定瓶，然后点击“标定瓶已卸下 · 保存并启用”。", "Returned to the load position. Unload the calibration bottle, then click \\"Calibration bottle unloaded · save and enable\\"."], ["全流程已完成，参考仍然有效，可以开始下一轮循环。", "Full workflow complete; the reference is still valid and the next cycle can start."], ["请在当前工作端人工装入两瓶，双手离开后点击“人工步骤完成”。", "Manually load both bottles at the current working end, then click \\"Manual step complete\\" once your hands are clear."], ["请人工卸下两瓶，双手离开后点击“人工步骤完成”。", "Manually unload both bottles, then click \\"Manual step complete\\" once your hands are clear."], ["执行器已明确启用。请确认物理端参考后开始流程。", "Actuators explicitly enabled. Confirm the physical-end reference, then start the workflow."], ["正在采集稳定视觉证据并自动定位到光轴目标。", "Capturing stable visual evidence and auto-aligning to the optical-axis target."], ["已记住针头正下方位置，开始 22 点自动往返采样。", "Under-needle position recorded; starting 22-point automatic round-trip sampling."], ["位置已确认，开始 22 点自动往返采样。", "Position confirmed; starting 22-point automatic round-trip sampling."], ["本次标定已放弃，标定结果未更新。", "This calibration was abandoned; the calibration result was not updated."], ["执行器已关闭，所有动作已停止。", "Actuators disabled; all motion stopped."], ["正在识别深红印字刻度透明瓶并锁定唯一稳定目标。", "Recognizing the dark-red printed graduated clear bottle and locking the unique stable target."], ["执行视觉微调，将瓶底中心对齐到针轴。", "Performing visual fine-tune to align the bottle-bottom center to the needle axis."], ["滴定进行中：泵运行并持续监测相对颜色变化。", "Titration in progress: pump running with continuous relative color-change monitoring."], ["颜色预检：确认液体、基线与终点颜色。", "Color pre-check: confirm liquid, baseline and endpoint colors."], ["已达终点颜色。终点后静置，再复检。", "Endpoint color reached. Settling after endpoint, then recheck."], ["已到达另一工作端，等待授权进入下一端交接。", "Arrived at the other working end; waiting for authorization to enter next-end handoff."], ["正在识别瓶底，准备视觉微调。", "Recognizing the bottle bottom, preparing visual fine-tune."], ["按固定孔距粗定位到样品孔。", "Coarse locating to the sample hole by fixed hole pitch."], ["正在移动到另一工作端。", "Moving to the other working end."], ["等待新帧复核对齐结果。", "Awaiting a new frame to review the alignment result."], ["尚未确认物理端参考", "Physical-end reference not confirmed yet"], ["执行器未启用 · 请先点击启用执行器", "Actuators not enabled · click Enable Actuators first"], ["正在确认物理端参考…", "Confirming the physical-end reference…"], ["唯一稳定瓶已锁定", "Unique stable bottle locked"], ["退出调试模式", "Exit Simulation"], ["调试模式", "Simulation"], ["调试", "Debug"], ["当前状态不允许开始视觉定位标定维护", "Current state does not allow starting vision alignment calibration service"], ["此滑块不影响视觉标定：自动绝对移动与示教点动使用驱动固定安全时序", "This slider does not affect vision calibration: automatic absolute moves and teach jogs use the driver fixed safe timing"], ["请从正面和侧面确认：标定瓶中心轴已经准确位于针头正下方", "Confirm from the front and side: the calibration bottle center axis is accurately directly below the needle"], ["所有视觉滴定都必须使用与当前相机模式匹配的有效标定", "All visual titration must use a valid calibration matching the current camera mode"], ["执行装卸、定位找正、样品预检、滴定和转场完整流程", "Runs the full load/unload, alignment, sample pre-check, titration and transition workflow"], ["采集稳定视觉证据并立即开始 22 点自动往返采样", "Capture stable visual evidence and immediately start 22-point automatic round-trip sampling"], ["并从正面和侧面确认标定瓶中心是否位于针头正下方", "and confirm from front and side whether the calibration bottle center is directly below the needle"], ["系统按示教坐标定位", "the system positions to taught coordinates"], ["并从正面和侧面确认：当前锁定的是预期标定瓶", "and confirm from front and side: the currently locked bottle is the intended calibration bottle"], ["再进行单瓶针下示教和 22 点往返采样", "then perform single-bottle under-needle teaching and 22-point round-trip sampling"], ["左右任一物理端参考及严格相机条件已满足", "Left or right physical-end reference and strict camera conditions are satisfied"], ["确认后系统会记住当前滑台位置和瓶底像素", "After confirmation the system records the current stage position and bottle-bottom pixels"], ["普通停止最多完成当前短脉冲并保留参考", "A normal stop completes at most the current short pulse and keeps the reference"], ["仅允许出口已接入安全废液容器时使用", "Only allowed when the outlet is connected to a safe waste container"], ["后端将在控制心跳超时后执行软件全停", "The backend will run a software stop after control heartbeat timeout"], ["摄像头设备恢复中 · 等待新鲜心跳", "Camera device recovering · waiting for fresh heartbeat"], ["确认后会把当前参考坐标记为针轴位置", "Confirmation marks the current reference coordinate as the needle-axis position"], ["视觉定位标定无效 · 禁止视觉滴定", "Vision alignment calibration invalid · visual titration disabled"], ["滑台定位中", "Stage positioning"], ["请在 5 秒内再次按住按钮才会开泵", "Press and hold the button again within 5 seconds to run the pump"], ["并立即开始 22 点自动往返采样", "and immediately start 22-point automatic round-trip sampling"], ["请确认出口已可靠接入安全废液容器", "Confirm the outlet is securely connected to a safe waste container"], ["停止后必须重新接触并确认物理端", "After stopping you must re-contact and confirm the physical end"], ["到名义位置后人工确认或转入微调", "Manual confirm at nominal position or switch to fine-tune"], ["协调器错误 · 所有动作已锁定", "Coordinator error · all actions locked"], ["后端将在租约超时后执行软件全停", "The backend will run a software stop after lease timeout"], ["当前状态不允许开始手动视觉预检", "Current state does not allow starting manual visual pre-check"], ["执行器未启用 · 视觉跟踪待机", "Actuators not enabled · vision tracking standby"], ["摄像头已恢复 · 正在刷新画面", "Camera recovered · refreshing view"], ["摄像头预览与执行器授权相互独立", "Camera preview and actuator authority are independent"], ["本操作只建立坐标参考并锁定滑台", "This action only establishes a coordinate reference and locks the stage"], ["松开、失焦、断开或超时都会停止", "Release, blur, disconnect or timeout will stop it"], ["标定瓶已卸下 · 放弃本次标定", "Calibration bottle unloaded · abort this calibration"], ["滑台已经停止且没有人员接触设备", "Stage has stopped and no personnel are touching the equipment"], ["装瓶和卸瓶步骤均等待操作者确认", "Load and unload steps both wait for operator confirmation"], ["视觉标定仍在后台进行或等待恢复", "Vision calibration is still running in the background or awaiting recovery"], ["且人员已离开泵、针头、滑台和", "and personnel have moved clear of the pump, needle, stage and"], ["人工回到物理端并重新确认参考", "Manually return to the physical end and re-confirm the reference"], ["在左侧查看准确准入条件并开始", "Review the exact readiness conditions on the left and begin"], ["实时视觉证据已过期或尚未到达", "Live visual evidence has expired or not yet arrived"], ["摄像头心跳超时 · 等待恢复", "Camera heartbeat timeout · waiting for recovery"], ["智能滴定 · 光学计量工作台", "Smart Titration · Optical Metrology Workbench"], ["标定瓶已卸下 · 保存并启用", "Calibration bottle unloaded · save and enable"], ["标定瓶已装入 · 双手已离开", "Calibration bottle loaded · hands clear"], ["每次装瓶和卸瓶均等待人工确认", "Wait for manual confirmation on every load and unload"], ["瓶中心轴已准确位于针头正下方", "Bottle center axis is accurately directly below the needle"], ["相机 / 视觉 / 泵已就绪", "Camera / Vision / Pump ready"], ["示教点动采用驱动固定安全速度", "Teach jog uses the driver fixed safe speed"], ["视觉跟踪中 · 正在等待识别", "Vision tracking · awaiting recognition"], ["请前往视觉标定工作区完成标定", "Please go to the vision calibration workspace to finish calibration"], ["请确认托盘已经由人工缓慢移动", "Confirm the tray has been slowly moved by hand"], ["软件全停完成 · 参考已失效", "Software stop complete · reference invalidated"], ["退出已请求 · 再次检查状态", "Exit requested · re-check status"], ["位置合适后仍需二次安全确认", "A second safety confirmation is still required once the position is correct"], ["孔位固定按托盘从左到右编号", "Hole positions are numbered fixed from left to right across the tray"], ["实时证据：未检测到稳定瓶底", "Live evidence: no stable bottle bottom detected"], ["尚无新鲜稳定的瓶底视觉证据", "No fresh stable bottle-bottom visual evidence yet"], ["摄像头流已请求 · 等待帧", "Camera stream requested · waiting for frames"], ["未建立参考时的连续运动速度", "Continuous motion speed when reference is not established"], ["标定瓶已卸下 · 孔位为空", "Calibration bottle unloaded · hole empty"], ["毫米误差为开环指令等效换算", "The mm error is an open-loop command-equivalent conversion"], ["确认已位于针头正下方并记住", "Confirm directly under the needle and record"], ["端点装卸需要操作者逐步确认", "Endpoint load/unload requires step-by-step operator confirmation"], ["等待后端失联看门狗确认停机", "Waiting for backend lost-link watchdog to confirm shutdown"], ["维护启动与视觉滴定完全分离", "Service startup is fully separate from visual titration"], ["维护泵送不使用视觉终点检测", "Service pumping does not use visual endpoint detection"], ["视觉跟踪将在流程启动后激活", "Vision tracking activates after the workflow starts"], ["请先停止滑台并等待位置锁定", "Stop the stage first and wait for position lock"], ["动作许可只取自协调器反馈", "Action permissions come only from coordinator feedback"], ["协调器仍是唯一开泵权限源", "The coordinator remains the only pump-run authority source"], ["参考已确认 · 控制锁定", "Reference confirmed · control locked"], ["已确认 · 现在按住冲洗", "Confirmed · now hold to flush"], ["已确认 · 现在按住预充", "Confirmed · now hold to prime"], ["当前标定状态无法安全退出", "Current calibration state cannot exit safely"], ["当前状态不允许启动或继续", "Current state does not allow start or continue"], ["控制器 IP / 主机名", "Controller IP / hostname"], ["正在按示教坐标定位", "Positioning to taught coordinates"], ["泵运行与相对颜色变化确认", "Pump run and relative color-change confirmation"], ["瓶底与颜色检测尚无新数据", "No new data for bottle-bottom and color detection"], ["确认参考只建立坐标并锁定", "Confirming the reference only establishes and locks coordinates"], ["确认后按钮进入已授权状态", "After confirmation the button enters the authorized state"], ["确认左端或右端物理参考后", "After confirming the left or right physical reference"], ["确认液体、基线与终点颜色", "Confirm liquid, baseline and endpoint colors"], ["等待人工点动到针头正下方", "Waiting for manual jog to directly below the needle"], ["等待控制链路和协调器状态", "Waiting for control link and coordinator status"], ["软件全停会停止泵、滑台和", "Software stop halts pump, stage and"], ["软件全停：停止泵、滑台和", "Software stop: halts pump, stage and"], ["之后必须重新确认物理端", "after which the physical end must be re-confirmed"], ["人工装入 / 卸下两瓶", "Manually load / unload both bottles"], ["按人工示教位置精确定位", "positions precisely from taught locations"], ["单瓶手动视觉滴定不可用", "Single-bottle manual visual titration unavailable"], ["单瓶视觉滴定与终点监测", "Single-bottle visual titration and endpoint monitoring"], ["当前动作被安全联锁阻止", "Current action blocked by safety interlock"], ["当前状态不允许手动滑台", "Current state does not allow manual stage"], ["当前状态不允许管路维护", "Current state does not allow line service"], ["当前状态不允许针头点动", "Current state does not allow needle jog"], ["必须先完成视觉定位标定", "Vision alignment calibration must be completed first"], ["必须持续观察并及时停止", "Must be continuously observed and stopped promptly"], ["打开独立视觉标定工作区", "Open standalone vision calibration workspace"], ["控制器 IP 或主机名", "Controller IP or hostname"], ["物理端确认已移到运行页", "Physical-end confirmation has moved to the Run page"], ["相机 / 视觉 / 泵", "Camera / Vision / Pump"], ["确认并授权本次按住操作", "Confirm and authorize this hold operation"], ["等待协调器发布当前证据", "Waiting for coordinator to publish current evidence"], ["等待授权进入下一端交接", "Waiting for authorization to enter next-end handoff"], ["识别深红印字刻度透明瓶", "Recognizing dark-red printed graduated clear bottle"], ["请检查设备后按步骤恢复", "Check the equipment then recover step by step"], ["请等待画面更新后再确认", "Wait for the view to update before confirming"], ["这里仅显示工程诊断信息", "Only engineering diagnostics are shown here"], ["连续运动会清除位置参考", "Continuous motion clears the position reference"], ["连续运动没有限位传感器", "Continuous motion has no limit sensors"], ["静置、跨端与下一端授权", "Settle, cross-end and next-end authorization"], ["不合适时开放有限点动", "Limited jog is enabled when not correct"], ["人工接触物理端后确认", "Confirm after manually contacting the physical end"], ["允许范围 · 置信度", "Allowed range · confidence"], ["全局启停位于页面顶部", "Global on/off is at the top of the page"], ["单瓶：样品与基线预检", "Single bottle: sample and baseline pre-check"], ["单瓶：验证唯一稳定瓶", "Single bottle: verify the unique stable bottle"], ["开始单瓶手动视觉滴定", "Start single-bottle manual visual titration"], ["当前状态不能确认位置", "Current state cannot confirm position"], ["当前状态不能进入微调", "Current state cannot enter fine-tune"], ["有限点动确认针下位置", "Limited jog to confirm under-needle position"], ["校正值保留物理正负号", "Correction values keep the physical sign"], ["泵软件状态 · 就绪", "Pump software state · ready"], ["泵软件状态 · 运行", "Pump software state · running"], ["现在不会产生任何运动", "No motion will occur now"], ["等待开始自动视觉标定", "Waiting to start automatic vision calibration"], ["紧急情况使用软件全停", "Use software stop in an emergency"], ["终点后静置，复检终点", "Settle after endpoint, then recheck"], ["继续自动流程至下一端", "Continue automatic workflow to next end"], ["视觉定位标定状态未知", "Vision alignment calibration status unknown"], ["采样期间请勿触碰设备", "Do not touch equipment during sampling"], ["防止误触导致滑台移动", "Prevent accidental stage motion"], ["不是编码器实测位置", "not an encoder-measured position"], ["仍有设备联锁未通过", "Device interlocks still not passed"], ["单瓶视觉准备进行中", "Single-bottle visual prep in progress"], ["单瓶视觉滴定进行中", "Single-bottle visual titration in progress"], ["单瓶：执行有限微调", "Single bottle: performing limited fine-tune"], ["单瓶：等待新帧复核", "Single bottle: awaiting new frame review"], ["单瓶：针下视觉找正", "Single bottle: under-needle visual alignment"], ["可以选择流程并开始", "You can select a workflow and start"], ["完成前置步骤后解锁", "Unlocks after prerequisite steps"], ["执行器保持当前状态", "Actuators keep current state"], ["按住冲洗 · 最长", "Hold to flush · max"], ["按住预充 · 最长", "Hold to prime · max"], ["操作者松开按住按钮", "Operator releases the hold button"], ["操作者点击立即停止", "Operator clicks to stop immediately"], ["未收到后端停机确认", "No backend shutdown confirmation received"], ["检查 / 执行标定", "Check / Run Calibration"], ["检测样品与终点颜色", "Detect sample and endpoint colors"], ["正在等待摄像头就绪", "Waiting for camera to be ready"], ["滑台左右端方向提示", "Stage left/right end direction hint"], ["滑台手动控制已锁定", "Stage manual control locked"], ["独立视觉标定工作区", "Standalone Vision Calibration Workspace"], ["确认位置并开始采样", "Confirm position and start sampling"], ["确认右端两瓶已卸下", "Confirm both right-end bottles unloaded"], ["确认右端两瓶已装好", "Confirm both right-end bottles loaded"], ["确认左端两瓶已卸下", "Confirm both left-end bottles unloaded"], ["确认左端两瓶已装好", "Confirm both left-end bottles loaded"], ["租约看门狗继续生效", "Lease watchdog remains in effect"], ["端点自动卸瓶与装瓶", "Automatic unload and load at endpoints"], ["等待建立物理端参考", "Waiting to establish physical-end reference"], ["自动滴定与终点监测", "Automatic titration and endpoint monitoring"], ["自动视觉滴定不可用", "Automatic visual titration unavailable"], ["视觉定位标定不可用", "Vision alignment calibration unavailable"], ["记住针头正下方位置", "Record the position directly below the needle"], ["请先连接并启用系统", "Connect and enable the system first"], ["请按需明确点击启用", "Explicitly click to enable as needed"], ["请结合实时瓶底偏差", "Use the live bottle-bottom deviation"], ["退出标定并安全返回", "Exit calibration and return safely"], ["以协调器反馈为准", "per coordinator feedback"], ["停止当前手动滴定", "Stop current manual titration"], ["单瓶手动视觉滴定", "Single-bottle Manual Visual Titration"], ["取消单瓶视觉准备", "Cancel single-bottle visual prep"], ["在工作端自动取放", "Automatic pick/place at working end"], ["安全断开请求异常", "Safe disconnect request error"], ["实时滴定监控画面", "Live titration monitoring view"], ["实时画面等待连接", "Live view waiting for connection"], ["帧率 捕获/解码", "FPS capture/decode"], ["并使滑台参考失效", "and invalidates the stage reference"], ["开始标定或滴定时", "when calibration or titration begins"], ["开始自动视觉滴定", "Start automatic visual titration"], ["开始视觉定位标定", "Start vision alignment calibration"], ["当前位置是否合适", "Is the current position correct"], ["当前无需人工确认", "No manual confirmation needed now"], ["执行器已明确启用", "Actuators explicitly enabled"], ["控制链路意外断开", "Control link unexpectedly disconnected"], ["无需人工确认装卸", "No manual load/unload confirmation needed"], ["查看实时准入条件", "View live readiness conditions"], ["标定会先安全离端", "Calibration first backs off safely"], ["正在安全停止滑台", "Safely stopping the stage"], ["滴定区不执行装卸", "No load/unload in the titration zone"], ["确认人工步骤完成", "Confirm manual step complete"], ["确认自动定位位置", "Confirm auto-alignment position"], ["移动到另一工作端", "Move to the other working end"], ["等待稳定视觉证据", "Waiting for stable visual evidence"], ["等待进入针头示教", "Waiting to enter needle teaching"], ["视觉定位标定有效", "Vision alignment calibration valid"], ["请输入控制器地址", "Enter controller address"], ["运行中 · 会话", "Running · session"], ["连接不会自动授权", "Connecting does not auto-authorize"], ["重新打开标定视图", "Reopen calibration view"], ["针头中心人工示教", "Manual teach of needle center"], ["不替代硬件急停", "does not replace hardware E-stop"], ["严格按顺序完成", "Complete strictly in order"], ["光学滴定控制台", "Optical Titration Console"], ["全自动视觉标定", "Fully Automatic Vision Calibration"], ["全部通过后启动", "Start once all pass"], ["关闭请求待确认", "Disable request pending confirmation"], ["单瓶流程准备中", "Single-bottle workflow preparing"], ["参考 · 装入", "Reference · load"], ["启用请求待确认", "Enable request pending confirmation"], ["固定孔距粗定位", "Fixed-pitch coarse locate"], ["安全区人工示教", "Manual teach in safe zone"], ["实时证据：偏差", "Live evidence: deviation"], ["当前步骤未检测", "Current step not detected"], ["手动停止后静置", "Settle after manual stop"], ["执行器状态未知", "Actuator state unknown"], ["控制链路已断开", "Control link disconnected"], ["控制链路已连接", "Control link connected"], ["控制链路未连接", "Control link not connected"], ["摄像头启动超时", "Camera startup timeout"], ["条件通过后开泵", "Pump runs once conditions pass"], ["样品/基线预检", "Sample/baseline pre-check"], ["正在确认物理端", "Confirming physical end"], ["滴定前必须有效", "Must be valid before titration"], ["立即停止泵维护", "Stop pump service now"], ["等待协调器授权", "Waiting for coordinator authorization"], ["等待协调器状态", "Waiting for coordinator status"], ["终点颜色已确认", "Endpoint color confirmed"], ["自动定位并复核", "Auto-align and review"], ["记住并开始采样", "Record and start sampling"], ["速度滑块已锁定", "Speed slider locked"], ["人工步骤完成", "Manual step complete"], ["人工装卸流程", "Manual Load/Unload Workflow"], ["停止单瓶滴定", "Stop single-bottle titration"], ["前往视觉标定", "Go to Vision Calibration"], ["可以开始标定", "Ready to start calibration"], ["右侧共同端面", "Right common end face"], ["定位确认方式", "Alignment Confirmation Mode"], ["左侧共同端面", "Left common end face"], ["已达终点颜色", "Endpoint color reached"], ["开始自动标定", "Start automatic calibration"], ["手动流程锁定", "Manual workflow locked"], ["执行器已启用", "Actuators enabled"], ["执行器未启用", "Actuators not enabled"], ["执行视觉微调", "Performing visual fine-tune"], ["控制台工作区", "Console workspace"], ["摄像头启动中", "Camera starting"], ["明确授权系统", "Explicitly authorize system"], ["松开立即停止", "Release to stop immediately"], ["标定针轴找正", "Calibrated needle-axis alignment"], ["正在识别瓶底", "Recognizing bottle bottom"], ["泵状态未建立", "Pump state not established"], ["滑台详细状态", "Stage Detail Status"], ["点击前往处理", "Click to go handle"], ["物理端已确认", "Physical end confirmed"], ["独立步进电机", "Standalone Stepper Motor"], ["现在不会移动", "Will not move now"], ["瓶底视觉微调", "Bottle-bottom visual fine-tune"], ["短脉冲运动中", "Short-pulse motion"], ["确认参考位置", "Confirm reference position"], ["确认管路冲洗", "Confirm line flush"], ["确认管路预充", "Confirm line prime"], ["端点自动取放", "Automatic endpoint pick/place"], ["等待新帧复核", "Awaiting new frame review"], ["等待视觉数据", "Waiting for vision data"], ["管路连接正确", "Line connected correctly"], ["网页准备断开", "Web page preparing to disconnect"], ["自动流程锁定", "Automatic workflow locked"], ["自动装卸流程", "Automatic Load/Unload Workflow"], ["自动视觉滴定", "Automatic Visual Titration"], ["视觉定位标定", "Vision Alignment Calibration"], ["请勿确认位置", "Do not confirm position"], ["跟踪中无候选", "No candidate while tracking"], ["传输重试中", "Transport retrying"], ["位置不合适", "Position incorrect"], ["关闭执行器", "Disable Actuators"], ["参考将失效", "Reference will be invalidated"], ["参考已锁定", "Reference locked"], ["参考：未知", "Reference: Unknown"], ["反转运行中", "Reverse running"], ["可开始循环", "Ready to start cycle"], ["右起第2孔", "2nd hole from right"], ["后处理转场", "Post-process Transition"], ["启用执行器", "Enable Actuators"], ["唯一瓶识别", "Unique bottle ID"], ["基线未就绪", "Baseline not ready"], ["基线采集中", "Baseline sampling"], ["安全断开中", "Safe disconnecting"], ["已中止锁定", "Lock aborted"], ["已安全断开", "Safely disconnected"], ["并可靠接触", "and reliably contact"], ["开始后内移", "moves inward after start"], ["往返重复性", "Round-trip repeatability"], ["操作者停止", "Operator stop"], ["方向：未知", "Direction: Unknown"], ["未确认样品", "Sample not confirmed"], ["标定进行中", "Calibration in progress"], ["样品与基线", "Sample and baseline"], ["样品已确认", "Sample confirmed"], ["样品未确认", "Sample not confirmed"], ["正转运行中", "Forward running"], ["泵保持关闭", "Pump stays off"], ["流程已锁定", "Workflow locked"], ["物理端参考", "Physical-end reference"], ["瓶底已检测", "Bottle bottom detected"], ["确认物理端", "Confirm physical end"], ["终点未确认", "Endpoint not confirmed"], ["视频已停止", "Video stopped"], ["返回装卸位", "Return to load position"], ["返回运行页", "Back to Run page"], ["进入下一步", "Continue"], ["驱动未就绪", "Driver not ready"], ["上次锁定", "Last lock"], ["不受网页", "unaffected by the web"], ["人工装卸", "Manual Load/Unload"], ["仍在运行", "Still running"], ["位置合适", "Position correct"], ["停止滑台", "Stop stage"], ["光轴目标", "Optical-axis target"], ["分析发布", "Analysis published"], ["单瓶卸下", "Single-bottle Unload"], ["单瓶流程", "Single-bottle workflow"], ["单瓶装入", "Single-bottle Load"], ["卸下两瓶", "Unload both bottles"], ["参考代次", "Reference generation"], ["参考失效", "Reference invalid"], ["参考完成", "Reference complete"], ["右端起始", "Start at Right"], ["均方残差", "Mean-square residual"], ["基线就绪", "Baseline ready"], ["安全预检", "Safety Pre-check"], ["定位找正", "Alignment"], ["工作范围", "Working range"], ["左端起始", "Start at Left"], ["建立参考", "Establish Reference"], ["开始流程", "Start workflow"], ["按住运行", "Hold to run"], ["操作确认", "Operation confirmation"], ["故障锁定", "Fault locked"], ["断开控制", "Disconnect"], ["是否继续", "Continue?"], ["最大残差", "Max residual"], ["最深失败", "Deepest failure"], ["松开即停", "Release to stop"], ["标定锁定", "Calibration locked"], ["检测待机", "Detection standby"], ["正在断开", "Disconnecting"], ["泵不可用", "Pump unavailable"], ["滑台状态", "Stage status"], ["滑块影响", "slider effect"], ["滴定终点", "Titration Endpoint"], ["点击顶部", "Click the top"], ["目标锁定", "Target Lock"], ["确认右端", "Confirm Right"], ["确认左端", "Confirm Left"], ["确认操作", "Confirm operation"], ["窗口失焦", "Window blur"], ["端点交接", "Endpoint Handoff"], ["等待视频", "Waiting for video"], ["等待轨迹", "Waiting for track"], ["统计验证", "Statistical Validation"], ["自动采样", "Auto Sampling"], ["装入两瓶", "Load both bottles"], ["装卸方式", "Load/Unload Mode"], ["视觉处理", "Vision processing"], ["视觉待机", "Vision standby"], ["视觉故障", "Vision fault"], ["视觉标定", "Vision Calibration"], ["视觉滴定", "Visual titration"], ["设备就绪", "Devices Ready"], ["请先连接", "Connect first"], ["跟踪活跃", "Tracking active"], ["软件全停", "Software Stop"], ["返回检查", "Back to review"], ["连接控制", "Connect"], ["选择流程", "Select Workflow"], ["重新连接", "Reconnect"], ["针下找正", "Under-needle alignment"], ["链路状态", "Link status"], ["锁定确认", "Lock confirmation"], ["随后点击", "then click"], ["需要微调", "needs fine-tune"], ["页面离开", "Page left"], ["页面隐藏", "Page hidden"], ["项待处理", " pending"], ["颜色预检", "Color Pre-check"], ["下一步", "Next"], ["不中止", "no abort"], ["个候选", " candidate(s)"], ["净移动", "net move"], ["协调器", "Coordinator"], ["参考侧", "Reference side"], ["右点动", "Jog Right"], ["工作端", "Working end"], ["左点动", "Jog Left"], ["左起第", "L#"], ["已停止", "Stopped"], ["已关闭", "Off"], ["已断开", "Disconnected"], ["已标定", "Calibrated"], ["已确认", "Confirmed"], ["已记住", "Recorded"], ["已锁定", "Locked"], ["待确认", "Pending"], ["未定端", "End undefined"], ["未建立", "Not established"], ["未开始", "Not started"], ["未收到", "Not received"], ["未标定", "Not calibrated"], ["未检测", "Not detected"], ["未连接", "Disconnected"], ["未锁定", "Not locked"], ["泵反馈", "Pump feedback"], ["物理端", "Physical end"], ["线性度", "Linearity"], ["置信度", "Confidence"], ["运动中", "Moving"], ["连接中", "Connecting"], ["重连中", "Reconnecting"], ["位于", "at"], ["候选", "candidate"], ["偏差", "deviation"], ["偏移", "offset"], ["停止", "Stop"], ["冲洗", "Flush"], ["减速", "Slower"], ["分析", "Analysis"], ["加速", "Faster"], ["区域", "zone"], ["危险", "Danger"], ["反转", "Reverse"], ["右侧", "Right"], ["右端", "Right end"], ["图像", "Image"], ["左侧", "Left"], ["左端", "Left end"], ["左起", "L"], ["开始", "Start"], ["当前", "Current"], ["待机", "Standby"], ["心跳", "Heartbeat"], ["捕获", "Capture"], ["方向", "Direction"], ["无效", "Invalid"], ["有效", "Valid"], ["未知", "Unknown"], ["格式", "Format"], ["正转", "Forward"], ["注意", "Note"], ["滑台", "Stage"], ["真实", "Real"], ["确认", "Confirm"], ["空闲", "Idle"], ["窗口", "Window"], ["维护", "Service"], ["装卸", "Load/Unload"], ["记录", "Record"], ["超出", "Exceeds"], ["运行", "Run"], ["连接", "Connect"], ["针孔", "Pinhole"], ["针轴", "Needle axis"], ["锁定", "Locked"], ["预充", "Prime"], ["驱动", "Driver"], ["验证", "Verify"], ["右", "R"], ["孔", " hole"], ["左", "L"], ["帧", " frame"], ["或", " or "], ["时", " when "], ["第", "No."]];
    var EN2ZH=[["COMMAND DECK", "指挥台"], ["OPTICAL MEASUREMENT", "光学测量"], ["PROCESS SPINE", "流程主线"], ["CALIBRATION READINESS", "标定准入"], ["OPTICAL / STAGE METROLOGY", "光学 / 滑台计量"], ["PUMP SERVICE", "泵维护"], ["REQUIRED METROLOGY", "必需计量"], ["SINGLE BOTTLE PROGRESS", "单瓶进度"], ["VISUAL TITRATION", "视觉滴定"], ["COORDINATOR AUTHORITY", "协调器授权"], ["COORDINATOR LEASED", "协调器已租用"], ["OPERATOR DECISION", "操作者决策"], ["REFERENCED JOG", "参考点动"], ["SAFETY CONFIRMATION", "安全确认"], ["SIGNED IMAGE ΔX / STAGE ΔX", "带符号图像 ΔX / 滑台 ΔX"], ["PUMP DRIVER STATE", "泵驱动状态"], ["BOTTLE BOTTOM", "瓶底"], ["SAMPLE / COLOR", "样品 / 颜色"], ["BASELINE / ENDPOINT", "基线 / 终点"], ["TRAY AXIS", "托盘轴"], ["METROLOGY", "计量"], ["START HERE", "启动准备"], ["LEFT", "左端"], ["RIGHT", "右端"], ["CONTROL", "控制链路"], ["CAMERA", "相机"], ["VISION", "视觉"], ["SAMPLE", "样品"], ["POSITION", "位置"], ["CONFIDENCE", "置信度"], ["SLOT", "孔位"], ["TAUGHT", "已示教"], ["STAGE X", "滑台位置"], ["SERVICE MONITOR", "服务监视"], ["MAINTENANCE VIEW", "维护视图"], ["PUMP STATE", "泵状态"], ["DURATION", "时长"], ["MANUAL TEACH", "人工示教"], ["TITRATION FLOW", "滴定流量"], ["SERVICE FLOW", "正转速度"], ["FLOW", "流量"], ["MODE", "模式"], ["DISCONNECTED", "未连接"], ["STANDBY", "待机"], ["LOCKED", "已锁定"], ["READY", "就绪"], ["NOTICE", "提示"], ["MAINTENANCE", "维护"], ["ANALYSIS", "分析"]];
    BIG.push(
      ["切换语言", "Switch language"],
      ["请先断开控制器，再开启调试模式", "Disconnect the controller before enabling simulation mode"],
      ["切换工作区", "Workspace changed"],
      ["协调器状态未建立或已过期，启动操作已锁定", "Coordinator status is unavailable or stale; starting is disabled"],
      ["协调器状态未建立或已过期，请等待新状态。", "Coordinator status is unavailable or stale. Wait for a fresh update."],
      ["协调器状态过期", "Coordinator status stale"],
      ["当前状态不允许暂停滴定流程", "Pausing titration is unavailable in the current state"],
      ["当前状态不允许确认物理端参考", "Physical end confirmation is unavailable in the current state"],
      ["控制状态失效", "Control state expired"],
      ["控制链路初始化失败：", "Control link initialization failed: "],
      ["控制链路已连接，等待协调器与摄像头状态。", "Control link connected; awaiting coordinator and camera status."],
      ["无法连接：", "Connection failed: "],
      ["等待连接控制器。", "Waiting for controller connection."],
      ["请先连接控制器。", "Connect the controller first."],
      ["请确认出口已接入废液或接收容器，人员已离开泵、针头与滑台。", "Confirm the outlet leads to a waste or receiving container and everyone is clear of the pump, needle and stage."],
      ["请等待协调器状态恢复后再启用", "Wait for coordinator status to recover before enabling actuators"],
      ["请输入有效的控制器主机名或 IP 地址", "Enter a valid controller hostname or IP address"],
      ["达到网页最长按住时间", "Maximum browser hold duration reached"],
      ["连接组件未加载，请刷新页面或检查本地资源", "Connection library unavailable; reload the page or check local resources"],
      ["连接超时，请检查控制器地址和 rosbridge 服务", "Connection timed out; check the controller address and rosbridge service"],
      ["执行器状态未知", "Actuator state unknown"],
      ["页面已离开；请重新连接后继续", "Page session ended; reconnect to continue"],
      ["四孔示教标定", "Four-slot teach calibration"]
    );
    var EXACT={"← 左端 / LEFT":{zh:"← 左端",en:"← LEFT"},"右端 / RIGHT →":{zh:"右端 →",en:"RIGHT →"},"启动准备 / START HERE":{zh:"启动准备",en:"START HERE"}};
    EXACT["泵状态已过期"]={zh:"泵状态已过期",en:"Pump status stale"};
    EXACT["参考状态未知"]={zh:"参考状态未知",en:"Reference status unknown"};
    EXACT["位置状态未知"]={zh:"位置状态未知",en:"Position status unknown"};
    EXACT["滑台状态未知"]={zh:"滑台状态未知",en:"Stage status unknown"};
    BIG.push(
      ["手动视觉预检", "Manual vision pre-check"],
      ["视觉预检", "Vision pre-check"],
      ["内部错误: 上一条滑台自动运动尚未终结", "Internal error: the previous stage move has not finished"],
      ["到达工作端时网页控制授权已失效，未创建标定装瓶会话", "Control authorization expired on arrival; calibration loading was not started"],
      ["到达工作端时网页控制授权已失效，未开始单瓶预检", "Control authorization expired on arrival; single-bottle pre-check was not started"],
      ["单瓶样品预检缺少有效会话", "Single-bottle pre-check has no valid session"],
      ["单瓶滴定开始位置不在 24..216mm 安全工作范围", "The single-bottle starting position is outside the 24–216 mm working range"],
      ["已发送停泵命令，但未在限定时间内收到水泵关闭反馈", "Pump stop command sent, but no stopped feedback arrived before the timeout"],
      ["视觉或网页控制心跳已失效", "Vision or web-control heartbeat expired"],
      ["手动急停: 自动滴定中收到停泵请求", "Manual stop: a pump stop was requested during automatic titration"],
      ["操作者松开或停止", "Operator released the control or requested a stop"],
      ["标定返回完成，但最终位置未回到记录的起始端", "Calibration return finished, but the position differs from the recorded starting end"],
      ["泵驱动反馈仍在运行, 但协调器不处于授权泵送状态", "The pump still reports running without control authorization"],
      ["泵驱动意外停止, 已中止滴定", "The pump stopped unexpectedly; titration was aborted"],
      ["滑台位置未知，无法自动返回标定起始端；保持锁定并人工检查", "Stage position unknown; automatic calibration return is blocked. Keep the stage locked and inspect it"],
      ["滑台结果估算位置与绝对目标不一致", "The reported stage position differs from the absolute target"],
      ["滑台自动运动命令发布失败", "The stage motion command could not be sent"],
      ["滑台软件位置未知，禁止自动定位；请重新确认物理原点", "Stage position unknown; automatic positioning is blocked. Reconfirm the physical-end reference"],
      ["滑台软件位置未知，禁止自动跨端移动；请重新确认物理原点", "Stage position unknown; end-to-end motion is blocked. Reconfirm the physical-end reference"],
      ["滴定前安全条件不完整，未启动滴定泵", "Pre-titration safety checks failed; the pump was not started"],
      ["滴定泵停止但视觉未确认自然终点", "The titration pump stopped before vision confirmed the endpoint"],
      ["物理端离端结果与授权上下文不一致", "The physical-end departure result does not match the authorized operation"],
      ["维护泵送期间网页或内部监督链路失效", "Web control or internal monitoring failed during pump service"],
      ["网页控制租约失效", "Web-control authorization expired"],
      ["针头示教缺少有效标定会话", "Needle teaching has no valid calibration session"],
      ["非法进入滴定后处理: 未确认自然终点", "Post-titration settling was requested before the endpoint was confirmed"],
      ["已发送泵与滑台停止命令，流程已锁定。", "Pump and stage stop commands sent; the run is locked."],
      ["确认设备停止后检查故障；恢复前重新确认左/右物理端参考。", "Confirm the equipment has stopped before inspection. Reconfirm the left/right physical-end reference before recovery."]
    );
    EXACT["滑台启动未获确认，已发送停止命令。请检查驱动后重试。"]={zh:"滑台启动未获确认，已发送停止命令。请检查驱动后重试。",en:"Stage start was not acknowledged; a stop command was sent. Check the driver before retrying."};
    // Reviewed UI copy: preserve older controller messages as lookup keys.
    EXACT["PROCESS SPINE"]={zh:"运行流程",en:"RUN WORKFLOW"};
    EXACT["运行流程"]={zh:"运行流程",en:"RUN WORKFLOW"};
    EXACT["OPTICAL MEASUREMENT"]={zh:"实时画面",en:"LIVE VIEW"};
    EXACT["实时画面"]={zh:"实时画面",en:"LIVE VIEW"};
    EXACT["/camera/image_preview + ANALYSIS METADATA"]={zh:"实时预览 · 终点检测",en:"LIVE PREVIEW · ENDPOINT DETECTION"};
    EXACT["实时预览 · 终点检测"]={zh:"实时预览 · 终点检测",en:"LIVE PREVIEW · ENDPOINT DETECTION"};
    EXACT["COMMAND DECK"]={zh:"运行控制",en:"RUN CONTROLS"};
    EXACT["运行控制"]={zh:"运行控制",en:"RUN CONTROLS"};
    EXACT["COORDINATOR AUTHORITY"]={zh:"控制器授权",en:"CONTROLLER AUTHORITY"};
    EXACT["控制器授权"]={zh:"控制器授权",en:"CONTROLLER AUTHORITY"};
    EXACT["COORDINATOR LEASED"]={zh:"按住运行 · 松开停止",en:"HOLD TO RUN · RELEASE TO STOP"};
    EXACT["按住运行 · 松开停止"]={zh:"按住运行 · 松开停止",en:"HOLD TO RUN · RELEASE TO STOP"};
    EXACT["CALIBRATION READINESS"]={zh:"标定准备",en:"CALIBRATION CHECK"};
    EXACT["标定准备"]={zh:"标定准备",en:"CALIBRATION CHECK"};
    EXACT["OPTICAL / STAGE METROLOGY"]={zh:"孔位示教",en:"SLOT CALIBRATION"};
    EXACT["孔位示教"]={zh:"孔位示教",en:"SLOT CALIBRATION"};
    EXACT["METROLOGY"]={zh:"孔位标定",en:"CALIBRATION"};
    EXACT["孔位标定"]={zh:"孔位标定",en:"CALIBRATION"};
    EXACT["REQUIRED METROLOGY"]={zh:"必需标定",en:"CALIBRATION REQUIRED"};
    EXACT["必需标定"]={zh:"必需标定",en:"CALIBRATION REQUIRED"};
    EXACT["STAGE REFERENCE"]={zh:"滑台参考",en:"STAGE REFERENCE"};
    EXACT["滑台参考"]={zh:"滑台参考",en:"STAGE REFERENCE"};
    EXACT["CAMERA PIPELINE"]={zh:"相机状态",en:"CAMERA STATUS"};
    EXACT["相机状态"]={zh:"相机状态",en:"CAMERA STATUS"};
    EXACT["选择流程"]={zh:"启动滴定",en:"Start Titration"};
    EXACT["启动滴定"]={zh:"启动滴定",en:"Start Titration"};
    EXACT["可以选择流程并开始"]={zh:"条件满足，可启动滴定",en:"Ready to start titration"};
    EXACT["条件满足，可启动滴定"]={zh:"条件满足，可启动滴定",en:"Ready to start titration"};
    EXACT["人工装卸流程"]={zh:"自动滴定 · 人工装卸",en:"Titration · Manual Loading"};
    EXACT["自动滴定 · 人工装卸"]={zh:"自动滴定 · 人工装卸",en:"Titration · Manual Loading"};
    EXACT["装瓶与卸瓶均须操作者确认"]={zh:"装卸完成后需人工确认",en:"Confirm after loading or unloading"};
    EXACT["装卸完成后需人工确认"]={zh:"装卸完成后需人工确认",en:"Confirm after loading or unloading"};
    EXACT["每步需人工确认"]={zh:"装瓶、卸瓶后分别确认",en:"Confirm loading and unloading"};
    EXACT["装瓶、卸瓶后分别确认"]={zh:"装瓶、卸瓶后分别确认",en:"Confirm loading and unloading"};
    EXACT["端点装瓶交接"]={zh:"两端装卸",en:"Load / Unload"};
    EXACT["两端装卸"]={zh:"两端装卸",en:"Load / Unload"};
    EXACT["瓶位找正定位"]={zh:"孔位定位",en:"Position Bottle"};
    EXACT["孔位定位"]={zh:"孔位定位",en:"Position Bottle"};
    EXACT["颜色基线预检"]={zh:"终点与基线预检",en:"Pre-check"};
    EXACT["终点与基线预检"]={zh:"终点与基线预检",en:"Pre-check"};
    EXACT["确认液体、基线与终点颜色"]={zh:"确认终点状态并建立颜色基线",en:"Check endpoint and establish baseline"};
    EXACT["确认终点状态并建立颜色基线"]={zh:"确认终点状态并建立颜色基线",en:"Check endpoint and establish baseline"};
    EXACT["视觉滴定终点"]={zh:"滴定与终点检测",en:"Titrate"};
    EXACT["滴定与终点检测"]={zh:"滴定与终点检测",en:"Titrate"};
    EXACT["自动视觉滴定与终点监测"]={zh:"自动滴定并监测终点",en:"Titrate and monitor endpoint"};
    EXACT["自动滴定并监测终点"]={zh:"自动滴定并监测终点",en:"Titrate and monitor endpoint"};
    EXACT["转场下瓶装新瓶"]={zh:"换端卸装",en:"Change Ends"};
    EXACT["换端卸装"]={zh:"换端卸装",en:"Change Ends"};
    EXACT["终点静置后复检，再平移至对侧装新瓶并循环"]={zh:"本轮完成后，换端卸装并继续",en:"Finish the batch, then change ends"};
    EXACT["本轮完成后，换端卸装并继续"]={zh:"本轮完成后，换端卸装并继续",en:"Finish the batch, then change ends"};
    EXACT["完整自动流程"]={zh:"自动定位与滴定，装卸需人工确认",en:"Automatic titration; manual loading"};
    EXACT["自动定位与滴定，装卸需人工确认"]={zh:"自动定位与滴定，装卸需人工确认",en:"Automatic titration; manual loading"};
    EXACT["开始自动视觉滴定"]={zh:"开始滴定",en:"Start Titration"};
    EXACT["开始滴定"]={zh:"开始滴定",en:"Start Titration"};
    EXACT["参考完成，可开始循环"]={zh:"待机",en:"Idle"};
    EXACT["待机"]={zh:"待机",en:"Idle"};
    EXACT["自动滴定与碘色终点监测"]={zh:"滴定中 · 监测终点",en:"Titrating · Endpoint monitoring"};
    EXACT["滴定中 · 监测终点"]={zh:"滴定中 · 监测终点",en:"Titrating · Endpoint monitoring"};
    EXACT["固定观察区确认终点状态与基线"]={zh:"终点与基线预检",en:"Endpoint / baseline check"};
    EXACT["终点与基线预检"]={zh:"终点与基线预检",en:"Endpoint / baseline check"};
    EXACT["四孔示教标定有效 · 可完整运行"]={zh:"四孔示教标定有效",en:"Four-slot calibration valid"};
    EXACT["四孔示教标定有效"]={zh:"四孔示教标定有效",en:"Four-slot calibration valid"};
    EXACT["观察区未见深色（正常）"]={zh:"观察区未检出深色",en:"No dark region detected"};
    EXACT["观察区未检出深色"]={zh:"观察区未检出深色",en:"No dark region detected"};
    EXACT["观察区检出深色液体"]={zh:"观察区检出深色区域",en:"Dark region detected"};
    EXACT["观察区检出深色区域"]={zh:"观察区检出深色区域",en:"Dark region detected"};
    EXACT["样品 / 颜色"]={zh:"观察区颜色",en:"Observation Color"};
    EXACT["观察区颜色"]={zh:"观察区颜色",en:"Observation Color"};
    EXACT["SAMPLE / COLOR"]={zh:"观察区颜色",en:"OBSERVATION COLOR"};
    EXACT["观察区颜色"]={zh:"观察区颜色",en:"OBSERVATION COLOR"};
    EXACT["停止滴定仅停泵并结束流程，参考保留；软件全停会撤销参考，均不替代硬件急停。"]={zh:"停止滴定会停泵、停止滑台并结束流程，正常停止保留参考；紧急情况请用硬件急停。",en:"Stop Titration stops the pump, stops the stage and ends the run. A normal stop preserves the reference. Use the hardware E-stop in an emergency."};
    EXACT["停止滴定会停泵、停止滑台并结束流程，正常停止保留参考；紧急情况请用硬件急停。"]={zh:"停止滴定会停泵、停止滑台并结束流程，正常停止保留参考；紧急情况请用硬件急停。",en:"Stop Titration stops the pump, stops the stage and ends the run. A normal stop preserves the reference. Use the hardware E-stop in an emergency."};
    EXACT["示教标定进行中不适用停止滴定；请退出标定，或使用标定工作区的软件全停。"]={zh:"标定期间请用“停止滑台”或“退出标定”；关闭执行器会停止全部动作并撤销参考。",en:"During calibration, use Stop Stage or Exit Calibration. Disable Actuators stops all motion and invalidates the reference."};
    EXACT["标定期间请用“停止滑台”或“退出标定”；关闭执行器会停止全部动作并撤销参考。"]={zh:"标定期间请用“停止滑台”或“退出标定”；关闭执行器会停止全部动作并撤销参考。",en:"During calibration, use Stop Stage or Exit Calibration. Disable Actuators stops all motion and invalidates the reference."};
    EXACT["标定进行中不可暂停完整流程。请退出标定，或使用软件全停。"]={zh:"标定期间请用“停止滑台”或“退出标定”。",en:"During calibration, use Stop Stage or Exit Calibration."};
    EXACT["标定期间请用“停止滑台”或“退出标定”。"]={zh:"标定期间请用“停止滑台”或“退出标定”。",en:"During calibration, use Stop Stage or Exit Calibration."};
    EXACT["标定进行中不能暂停完整流程；请先退出标定，或使用软件全停。"]={zh:"标定期间请用“停止滑台”或“退出标定”。",en:"During calibration, use Stop Stage or Exit Calibration."};
    EXACT["标定期间请用“停止滑台”或“退出标定”。"]={zh:"标定期间请用“停止滑台”或“退出标定”。",en:"During calibration, use Stop Stage or Exit Calibration."};
    EXACT["已停止继续点动；当前短脉冲完成后自动锁定。紧急情况请使用软件全停。"]={zh:"已停止继续点动；当前短脉冲完成后锁定。紧急情况请用硬件急停。",en:"Further jogging is stopped; the stage locks after the current pulse. Use the hardware E-stop in an emergency."};
    EXACT["已停止继续点动；当前短脉冲完成后锁定。紧急情况请用硬件急停。"]={zh:"已停止继续点动；当前短脉冲完成后锁定。紧急情况请用硬件急停。",en:"Further jogging is stopped; the stage locks after the current pulse. Use the hardware E-stop in an emergency."};
    EXACT["示教点动使用驱动安全速度。普通停止保留参考；软件全停将撤销参考。"]={zh:"按住方向键移动，松开停止；速度由滑条设置。到达本孔边界自动停止并提醒。",en:"Hold a direction button to move; release to stop. Set the speed with the slider. The stage stops and alerts you at this slot's travel limit."};
    EXACT["按住方向键移动，松开停止；速度由滑条设置。到达本孔边界自动停止并提醒。"]={zh:"按住方向键移动，松开停止；速度由滑条设置。到达本孔边界自动停止并提醒。",en:"Hold a direction button to move; release to stop. Set the speed with the slider. The stage stops and alerts you at this slot's travel limit."};
    EXACT["连续运动将使位置参考失效；停止后须重新确认物理端。该速率不用于标定。"]={zh:"手动运动后须重新确认物理端。此速度不影响示教点动。",en:"Re-confirm the physical end after manual motion. This speed does not affect teach jogging."};
    EXACT["手动运动后须重新确认物理端。此速度不影响示教点动。"]={zh:"手动运动后须重新确认物理端。此速度不影响示教点动。",en:"Re-confirm the physical end after manual motion. This speed does not affect teach jogging."};
    EXACT["独立步进电机"]={zh:"滑台手动控制",en:"Manual Stage Control"};
    EXACT["滑台手动控制"]={zh:"滑台手动控制",en:"Manual Stage Control"};
    EXACT["滑台详细状态"]={zh:"滑台状态",en:"Stage Status"};
    EXACT["滑台状态"]={zh:"滑台状态",en:"Stage Status"};
    EXACT["输入 rosbridge 控制器的 IP 地址或主机名。连接后可安全断开。"]={zh:"输入控制器 IP 地址或主机名。连接后仍需启用执行器。",en:"Enter the controller IP address or hostname. Actuators must be enabled separately."};
    EXACT["输入控制器 IP 地址或主机名。连接后仍需启用执行器。"]={zh:"输入控制器 IP 地址或主机名。连接后仍需启用执行器。",en:"Enter the controller IP address or hostname. Actuators must be enabled separately."};
    EXACT["确认后锁定坐标基准；随后按示教坐标定位。"]={zh:"本次确认仅建立坐标参考，不移动滑台。",en:"This confirmation sets the coordinate reference without moving the stage."};
    EXACT["本次确认仅建立坐标参考，不移动滑台。"]={zh:"本次确认仅建立坐标参考，不移动滑台。",en:"This confirmation sets the coordinate reference without moving the stage."};
    EXACT["左端或右端物理端锁定后开始"]={zh:"确认左端或右端物理参考",en:"Confirm either physical end"};
    EXACT["确认左端或右端物理参考"]={zh:"确认左端或右端物理参考",en:"Confirm either physical end"};
    EXACT["自动到对端再装两瓶，记录其余两孔"]={zh:"换端后装两瓶，示教其余两孔",en:"Change ends, load and teach the other pair"};
    EXACT["换端后装两瓶，示教其余两孔"]={zh:"换端后装两瓶，示教其余两孔",en:"Change ends, load and teach the other pair"};
    EXACT["返回起点保存；四瓶保留可直接运行"]={zh:"返回起点保存，四瓶留在托盘",en:"Return, save and keep all four bottles"};
    EXACT["返回起点保存，四瓶留在托盘"]={zh:"返回起点保存，四瓶留在托盘",en:"Return, save and keep all four bottles"};
    EXACT["记住本孔针下位置"]={zh:"记录本孔位置",en:"Record Position"};
    EXACT["记录本孔位置"]={zh:"记录本孔位置",en:"Record Position"};
    EXACT["记录本孔并移动到下一孔"]={zh:"记录并前往下一孔",en:"Record & Next Slot"};
    EXACT["记录并前往下一孔"]={zh:"记录并前往下一孔",en:"Record & Next Slot"};
    EXACT["记录本孔并前往对端装瓶"]={zh:"记录并前往对端",en:"Record & Change Ends"};
    EXACT["记录并前往对端"]={zh:"记录并前往对端",en:"Record & Change Ends"};
    EXACT["记录本孔并完成标定"]={zh:"记录并返回保存",en:"Record & Save"};
    EXACT["记录并返回保存"]={zh:"记录并返回保存",en:"Record & Save"};
    EXACT["本端两瓶已装好"]={zh:"两瓶已装好 · 双手离开",en:"Both Loaded · Hands Clear"};
    EXACT["两瓶已装好 · 双手离开"]={zh:"两瓶已装好 · 双手离开",en:"Both Loaded · Hands Clear"};
    EXACT["退出标定并安全返回"]={zh:"退出并返回起点",en:"Exit & Return"};
    EXACT["退出并返回起点"]={zh:"退出并返回起点",en:"Exit & Return"};
    EXACT["退出已请求 · 再次检查状态"]={zh:"正在退出，请等待",en:"Exiting · Please Wait"};
    EXACT["正在退出，请等待"]={zh:"正在退出，请等待",en:"Exiting · Please Wait"};
    EXACT["沿用既有标定并返回运行页"]={zh:"沿用标定",en:"Use Saved Calibration"};
    EXACT["沿用标定"]={zh:"沿用标定",en:"Use Saved Calibration"};
    EXACT["检测到已保存并通过校验的四孔示教标定记录，尚未在本次会话中确认。"]={zh:"检测到有效的四孔标定记录，请确认本次是否沿用。",en:"A valid four-slot calibration was found. Confirm whether to reuse it."};
    EXACT["检测到有效的四孔标定记录，请确认本次是否沿用。"]={zh:"检测到有效的四孔标定记录，请确认本次是否沿用。",en:"A valid four-slot calibration was found. Confirm whether to reuse it."};
    EXACT["可沿用该记录直接开始滴定流程；若托盘、瓶架或针头位置已变动，应重新执行四孔示教标定。"]={zh:"托盘、瓶架或针头位置变动后须重新标定。沿用记录仍需满足运行条件。",en:"Recalibrate if the tray, bottle holder or needle has moved. Reusing a record does not bypass run checks."};
    EXACT["托盘、瓶架或针头位置变动后须重新标定。沿用记录仍需满足运行条件。"]={zh:"托盘、瓶架或针头位置变动后须重新标定。沿用记录仍需满足运行条件。",en:"Recalibrate if the tray, bottle holder or needle has moved. Reusing a record does not bypass run checks."};
    EXACT["滴定已停止，参考保持有效。可将滑台复位至左端或右端工作位（示教轨迹的初始位置），或保持当前位置。"]={zh:"滴定已停止。可移至左、右工作端，或保持当前位置；移动不重新建立物理参考。",en:"Titration has stopped. Move to either working end or stay here. This move does not re-establish the physical reference."};
    EXACT["滴定已停止。可移至左、右工作端，或保持当前位置；移动不重新建立物理参考。"]={zh:"滴定已停止。可移至左、右工作端，或保持当前位置；移动不重新建立物理参考。",en:"Titration has stopped. Move to either working end or stay here. This move does not re-establish the physical reference."};
    EXACT["滑台复位"]={zh:"移动至工作端",en:"Move to Working End"};
    EXACT["移动至工作端"]={zh:"移动至工作端",en:"Move to Working End"};
    EXACT["复位到左端"]={zh:"移至左工作端",en:"Move to Left Working End"};
    EXACT["移至左工作端"]={zh:"移至左工作端",en:"Move to Left Working End"};
    EXACT["复位到右端"]={zh:"移至右工作端",en:"Move to Right Working End"};
    EXACT["移至右工作端"]={zh:"移至右工作端",en:"Move to Right Working End"};
    EXACT["保持当前位置"]={zh:"保持当前位置",en:"Stay Here"};
    EXACT["滴定流量速度"]={zh:"滴定泵速（PWM）",en:"Titration Pump Duty"};
    EXACT["滴定泵速（PWM）"]={zh:"滴定泵速（PWM）",en:"Titration Pump Duty"};
    EXACT["正转速度"]={zh:"维护泵速（PWM）",en:"Service Pump Duty"};
    EXACT["维护泵速（PWM）"]={zh:"维护泵速（PWM）",en:"Service Pump Duty"};
    EXACT["TITRATION FLOW"]={zh:"滴定设置",en:"TITRATION DUTY"};
    EXACT["滴定设置"]={zh:"滴定设置",en:"TITRATION DUTY"};
    EXACT["SERVICE FLOW"]={zh:"维护设置",en:"SERVICE DUTY"};
    EXACT["维护设置"]={zh:"维护设置",en:"SERVICE DUTY"};
    EXACT["按住滴定流量出水 · 最长 30s"]={zh:"按住测试滴定泵速 · 最长 30s",en:"Hold to Test Titration Duty · Max 30 s"};
    EXACT["按住测试滴定泵速 · 最长 30s"]={zh:"按住测试滴定泵速 · 最长 30s",en:"Hold to Test Titration Duty · Max 30 s"};
    EXACT["滴定与“滴定流量出水”共用此速度（泵 PWM 占空比）。修改立即写入泵驱动并持久化，下次开泵生效。"]={zh:"设置 PWM 占空比，并非实测流量。滴定与泵速测试共用；驱动保存后，下次开泵生效。",en:"PWM duty, not measured flow. Shared by titration and its pump test; applies at the next start after the driver saves it."};
    EXACT["设置 PWM 占空比，并非实测流量。滴定与泵速测试共用；驱动保存后，下次开泵生效。"]={zh:"设置 PWM 占空比，并非实测流量。滴定与泵速测试共用；驱动保存后，下次开泵生效。",en:"PWM duty, not measured flow. Shared by titration and its pump test; applies at the next start after the driver saves it."};
    EXACT["正转送液使用此速度。修改立即写入泵驱动并持久化，下次开泵生效。"]={zh:"仅用于维护正转送液；驱动保存后，下次开泵生效。",en:"Used for service dispensing; applies at the next start after the driver saves it."};
    EXACT["仅用于维护正转送液；驱动保存后，下次开泵生效。"]={zh:"仅用于维护正转送液；驱动保存后，下次开泵生效。",en:"Used for service dispensing; applies at the next start after the driver saves it."};
    EXACT["维护启动与视觉滴定完全分离；执行器仍是唯一开泵权限源。"]={zh:"维护测试不按视觉终点停泵。出口须接入接收容器；松开停止，每次最长 30 秒。",en:"No vision-based stop in service mode. Route the outlet to a receiving container; release to stop. Maximum 30 s per hold."};
    EXACT["维护测试不按视觉终点停泵。出口须接入接收容器；松开停止，每次最长 30 秒。"]={zh:"维护测试不按视觉终点停泵。出口须接入接收容器；松开停止，每次最长 30 秒。",en:"No vision-based stop in service mode. Route the outlet to a receiving container; release to stop. Maximum 30 s per hold."};
    EXACT["维护启动与视觉滴定完全分离；协调器仍是唯一开泵权限源。"]={zh:"维护测试不按视觉终点停泵。出口须接入接收容器；松开停止，每次最长 30 秒。",en:"No vision-based stop in service mode. Route the outlet to a receiving container; release to stop. Maximum 30 s per hold."};
    EXACT["维护测试不按视觉终点停泵。出口须接入接收容器；松开停止，每次最长 30 秒。"]={zh:"维护测试不按视觉终点停泵。出口须接入接收容器；松开停止，每次最长 30 秒。",en:"No vision-based stop in service mode. Route the outlet to a receiving container; release to stop. Maximum 30 s per hold."};
    EXACT["CONTROL OFF"]={zh:"控制链路未连接",en:"CONTROL OFFLINE"};
    EXACT["控制链路未连接"]={zh:"控制链路未连接",en:"CONTROL OFFLINE"};
    EXACT["CONTROL LIVE"]={zh:"控制链路正常",en:"CONTROL LIVE"};
    EXACT["控制链路正常"]={zh:"控制链路正常",en:"CONTROL LIVE"};
    EXACT["VISION LIVE"]={zh:"视觉处理正常",en:"VISION LIVE"};
    EXACT["视觉处理正常"]={zh:"视觉处理正常",en:"VISION LIVE"};
    EXACT["ANALYSIS LIVE"]={zh:"分析运行中",en:"ANALYSIS LIVE"};
    EXACT["分析运行中"]={zh:"分析运行中",en:"ANALYSIS LIVE"};
    EXACT["ANALYSIS IDLE"]={zh:"分析待机",en:"ANALYSIS IDLE"};
    EXACT["分析待机"]={zh:"分析待机",en:"ANALYSIS IDLE"};
    EXACT["MAINTENANCE VIEW"]={zh:"维护预览",en:"SERVICE VIEW"};
    EXACT["维护预览"]={zh:"维护预览",en:"SERVICE VIEW"};
    EXACT["REFERENCED JOG"]={zh:"定步长点动",en:"STEP JOG"};
    EXACT["定步长点动"]={zh:"定步长点动",en:"STEP JOG"};
    EXACT["SEQUENCE"]={zh:"标定顺序",en:"SEQUENCE"};
    EXACT["标定顺序"]={zh:"标定顺序",en:"SEQUENCE"};
    EXACT["OPERATOR"]={zh:"操作",en:"OPERATOR"};
    EXACT["操作"]={zh:"操作",en:"OPERATOR"};
    EXACT["流程已暂停"]={zh:"流程已暂停",en:"Run paused"};
    EXACT["手动停止后静置"]={zh:"单瓶滴定后静置",en:"Single-bottle settling"};
    EXACT["单瓶滴定后静置"]={zh:"单瓶滴定后静置",en:"Single-bottle settling"};
    EXACT["流程已暂停。泵已停止，参考保持有效。可自当前工作端恢复；软件全停将撤销参考。"]={zh:"流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。",en:"Run paused; the pump is off. Resume this run to continue. Disable Actuators invalidates the reference."};
    EXACT["流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。"]={zh:"流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。",en:"Run paused; the pump is off. Resume this run to continue. Disable Actuators invalidates the reference."};
    EXACT["已暂停本次流程，泵已停止，物理端参考仍然有效。点击“继续本次流程”从当前工作端继续；软件全停才会使参考失效。"]={zh:"流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。",en:"Run paused; the pump is off. Resume this run to continue. Disable Actuators invalidates the reference."};
    EXACT["流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。"]={zh:"流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。",en:"Run paused; the pump is off. Resume this run to continue. Disable Actuators invalidates the reference."};
    EXACT["已暂停本次流程，泵已停止，物理端参考仍然有效。滑台移动到对端不会要求重新确认物理端。点击“继续本次流程”从当前工作端继续；软件全停才会使参考失效。"]={zh:"流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。",en:"Run paused; the pump is off. Resume this run to continue. Disable Actuators invalidates the reference."};
    EXACT["流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。"]={zh:"流程已暂停，泵已停止。可继续本次流程；关闭执行器会撤销参考。",en:"Run paused; the pump is off. Resume this run to continue. Disable Actuators invalidates the reference."};
    EXACT["退出标定并安全返回"]={zh:"退出标定",en:"Exit Calibration"};
    EXACT["退出标定"]={zh:"退出标定",en:"Exit Calibration"};
    EXACT["泵流量"]={zh:"泵速设置",en:"Pump Duty"};
    EXACT["泵速设置"]={zh:"泵速设置",en:"Pump Duty"};
    EXACT["标定状态未知"]={zh:"标定状态未知",en:"Calibration status unknown"};
    EXACT["等待状态更新"]={zh:"等待状态更新",en:"Awaiting status"};
    EXACT["流程运行中"]={zh:"流程运行中",en:"Run in progress"};
    EXACT["标定进行中"]={zh:"标定进行中",en:"Calibration in progress"};
    EXACT["关闭执行器将停止全部动作并撤销位置参考。"]={zh:"关闭执行器将停止全部动作并撤销位置参考。",en:"Disable Actuators stops all motion and invalidates the position reference."};
    EXACT["退出后将返回起点，本次未保存的标定结果将丢弃。"]={zh:"退出后将返回起点，本次未保存的标定结果将丢弃。",en:"Exit returns to the start and discards the unsaved calibration."};
    EXACT["终点后静置，复检终点"]={zh:"终点后静置",en:"Settling before recheck"};
    EXACT["终点后静置"]={zh:"终点后静置",en:"Settling before recheck"};
    EXACT["确认滴定流量出水"]={zh:"确认滴定泵速测试",en:"Confirm Titration Pump Test"};
    EXACT["确认滴定泵速测试"]={zh:"确认滴定泵速测试",en:"Confirm Titration Pump Test"};
    EXACT["已确认 · 按住出水"]={zh:"已确认 · 按住送液",en:"Armed · Hold to Dispense"};
    EXACT["已确认 · 按住送液"]={zh:"已确认 · 按住送液",en:"Armed · Hold to Dispense"};
    EXACT["确认并授权本次按住操作"]={zh:"确认本次操作",en:"Confirm This Operation"};
    EXACT["确认本次操作"]={zh:"确认本次操作",en:"Confirm This Operation"};
    EXACT["输入滴定流量占空比（1–100 的整数，单位 %）"]={zh:"输入滴定 PWM 占空比（1–100%，自动取整）",en:"Titration PWM duty: 1–100%, rounded to a whole number."};
    EXACT["输入滴定 PWM 占空比（1–100%，自动取整）"]={zh:"输入滴定 PWM 占空比（1–100%，自动取整）",en:"Titration PWM duty: 1–100%, rounded to a whole number."};
    EXACT["输入正转占空比（1–100 的整数，单位 %）"]={zh:"输入维护 PWM 占空比（1–100%，自动取整）",en:"Service PWM duty: 1–100%, rounded to a whole number."};
    EXACT["输入维护 PWM 占空比（1–100%，自动取整）"]={zh:"输入维护 PWM 占空比（1–100%，自动取整）",en:"Service PWM duty: 1–100%, rounded to a whole number."};
    EXACT["尚未收到泵驱动状态，无法调整滴定流量"]={zh:"等待泵驱动状态后再设置滴定泵速",en:"Wait for pump-driver status before setting titration duty."};
    EXACT["等待泵驱动状态后再设置滴定泵速"]={zh:"等待泵驱动状态后再设置滴定泵速",en:"Wait for pump-driver status before setting titration duty."};
    EXACT["尚未收到泵驱动状态，无法调整正转速度"]={zh:"等待泵驱动状态后再设置维护泵速",en:"Wait for pump-driver status before setting service duty."};
    EXACT["等待泵驱动状态后再设置维护泵速"]={zh:"等待泵驱动状态后再设置维护泵速",en:"Wait for pump-driver status before setting service duty."};
    EXACT["减小 2%"]={zh:"降低 2 个百分点",en:"Decrease by 2 percentage points"};
    EXACT["降低 2 个百分点"]={zh:"降低 2 个百分点",en:"Decrease by 2 percentage points"};
    EXACT["增大 2%"]={zh:"提高 2 个百分点",en:"Increase by 2 percentage points"};
    EXACT["提高 2 个百分点"]={zh:"提高 2 个百分点",en:"Increase by 2 percentage points"};
    EXACT["减小 5%"]={zh:"降低 5 个百分点",en:"Decrease by 5 percentage points"};
    EXACT["降低 5 个百分点"]={zh:"降低 5 个百分点",en:"Decrease by 5 percentage points"};
    EXACT["增大 5%"]={zh:"提高 5 个百分点",en:"Increase by 5 percentage points"};
    EXACT["提高 5 个百分点"]={zh:"提高 5 个百分点",en:"Increase by 5 percentage points"};
    EXACT["减小滴定流量占空比"]={zh:"降低滴定 PWM 占空比",en:"Decrease titration PWM duty"};
    EXACT["降低滴定 PWM 占空比"]={zh:"降低滴定 PWM 占空比",en:"Decrease titration PWM duty"};
    EXACT["增大滴定流量占空比"]={zh:"提高滴定 PWM 占空比",en:"Increase titration PWM duty"};
    EXACT["提高滴定 PWM 占空比"]={zh:"提高滴定 PWM 占空比",en:"Increase titration PWM duty"};
    EXACT["泵维护已停止，管路已断电。"]={zh:"维护泵送已停止。",en:"Service pumping stopped."};
    EXACT["维护泵送已停止。"]={zh:"维护泵送已停止。",en:"Service pumping stopped."};
    EXACT["开始四孔示教标定"]={zh:"开始四孔标定",en:"Start Four-slot Calibration"};
    EXACT["开始四孔标定"]={zh:"开始四孔标定",en:"Start Four-slot Calibration"};
    EXACT["本端两瓶已装好"]={zh:"本端两瓶已装好",en:"Both Bottles Loaded"};
    EXACT["COORDINATOR LEASED"]={zh:"手动泵送",en:"MANUAL PUMP CONTROL"};
    EXACT["手动泵送"]={zh:"手动泵送",en:"MANUAL PUMP CONTROL"};
    EXACT["SERVICE MONITOR"]={zh:"维护画面",en:"SERVICE VIEW"};
    EXACT["CAMERA STALE"]={zh:"相机状态未更新",en:"CAMERA STALE"};
    EXACT["CONTROL STALE"]={zh:"控制状态未更新",en:"CONTROL STALE"};
    EXACT["VISION IDLE"]={zh:"视觉待机",en:"VISION IDLE"};
    // Whole-sentence entries for the connection-status reason (set by the connect
    // watchdog / disconnect handlers). These are dynamic strings absent from the raw
    // markup, so without an exact mapping en-mode would only translate stray fragments.
    EXACT["连接超时：未能连接到控制器（8秒），请检查地址与网络后重试。"]={zh:"连接超时：未能连接到控制器（8秒），请检查地址与网络后重试。",en:"Connection timeout: no response from controller (8s). Check the address and network, then retry."};
    // Dialog strings created by installDialogs (not present in the raw HTML).
    BIG.push(
      ["维护泵送不进行终点检测。仅当出口已接入废液容器时使用；按住运行，松开即停。","Service pumping does not perform endpoint detection. Use only with the outlet connected to a waste vessel; hold to run, release to stop."],
      ["维护泵送不使用视觉终点检测，仅允许出口已接入安全废液容器时使用。按住运行，松开立即停止。","Service pumping does not use visual endpoint detection and is only allowed when the outlet is connected to a waste container. Hold to run, release to stop immediately."],
      ["输入 rosbridge 控制器的 IP 地址或主机名。连接后可安全断开。","Enter the rosbridge controller IP address or hostname. After connecting, a safe disconnect is available."],
      ["输入 rosbridge 控制器的 IP 地址或主机名。连接后可随时安全断开。","Enter the rosbridge controller IP address or hostname. You can safely disconnect at any time after connecting."],
      ["暂停本次流程", "Pause this run"],
      ["继续本次流程", "Resume this run"],
      ["正在暂停本次流程", "Pausing this run"],
      ["当前没有正在运行的滴定流程", "No titration run is in progress"],
      ["流程已暂停。泵已停止，参考保持有效。可自当前工作端恢复；软件全停将撤销参考。", "The run is paused. The pump is stopped and the reference remains valid. Resume from the current working end. Software stop invalidates the reference."],
      ["流程已暂停，参考保持有效。可自当前工作端恢复。", "The run is paused and the reference remains valid. Resume from the current working end."],
      ["完成当前滑台运动后暂停。泵已停止，参考保持有效。", "The run will pause after the current stage motion. The pump is stopped and the reference remains valid."],
      ["正在原位停住滑台并完成暂停；泵已停止，参考保持有效。", "Stopping the stage in place to complete the pause; the pump is stopped and the reference remains valid."],
      ["正在暂停：滑台正在原位停住，请稍候。", "Pausing: the stage is stopping in place; please stand by."],
      ["流程已暂停：滑台已停在当前位置，泵已停止，参考保持有效。可自当前进度恢复；软件全停将撤销参考。", "Run paused: the stage stopped at its current position, the pump is off and the reference remains valid. Resume from current progress; software stop invalidates the reference."],
      ["暂停等待的滑台运动未正常完成，参考已失效；请将托盘移到左/右物理端并重新确认。", "The stage motion drained for the pause did not finish normally; the reference is invalidated. Move the tray to the left/right physical end and re-confirm."],
      ["停止滴定已登记：滑台停住后立即结束本次流程。", "Stop Titration registered: the run ends as soon as the stage has stopped."],
      ["标定进行中不可暂停完整流程。请退出标定，或使用软件全停。", "The full run cannot be paused during calibration. Exit calibration, or use software stop."],
      ["跨端运动不要求重新确认参考。", "Cross-end motion does not require re-confirming the reference."],
      ["已暂停本次流程，泵已停止，物理端参考仍然有效。滑台移动到对端不会要求重新确认物理端。点击“继续本次流程”从当前工作端继续；软件全停才会使参考失效。", "Run paused; the pump is off and the physical-end reference stays valid. Moving to the other end does not require re-confirming the reference. Click Resume this run to continue from the current working end; only Software Stop invalidates the reference."],
      ["已暂停本次流程，泵已停止，物理端参考仍然有效。点击“继续本次流程”从当前工作端继续；软件全停才会使参考失效。", "Run paused; the pump is off and the physical-end reference stays valid. Click Resume this run to continue from the current working end; only Software Stop invalidates the reference."],
      ["正在完成本次滑台移动后暂停；泵已停止，已确认的物理端参考保持有效。", "Finishing this stage move, then pausing; the pump is off and the confirmed physical-end reference stays valid."],
      ["流程进行中，启动端保持为", "A run is in progress; the start end stays"],
      ["滑台移动到对端不会要求重新确认物理端参考。", "Moving the stage to the other end does not require re-confirming the physical-end reference."],
      ["标定进行中不可暂停完整流程。请退出标定，或使用软件全停。", "The full run cannot be paused during calibration. Exit calibration, or use software stop."],
      ["标定进行中不能暂停完整流程；请先退出标定，或使用软件全停。", "Cannot pause the full run during calibration; exit calibration first, or use Software Stop."],
      ["本次流程已经暂停，物理端参考仍然有效。点击“继续本次流程”从当前工作端继续。", "This run is already paused; the physical-end reference stays valid. Click Resume this run to continue from the current working end."],
      ["继续本次流程：从", "Resuming this run from the "],
      ["当前进度恢复，物理端参考保持有效。", " current progress; the physical-end reference stays valid."],
      ["拒绝启动：尚未确认物理端参考。", "Start refused: the physical-end reference has not been confirmed."],
      ["拒绝继续: ", "Resume refused: "],
      ["本次流程仍处于暂停，物理端参考保持有效。", "This run is still paused; the physical-end reference stays valid."],
      ["当前没有正在运行的滴定流程。", "No titration run is in progress."],
      ["连接控制后显示实时预览","Shows live preview after connecting"],
      ["泵维护监控画面","Pump service monitoring view"],
      ["标定记录无效","Calibration record invalid"],
      ["四孔示教标定有效","Four-slot teach calibration valid"],
      ["未示教 · 使用固定孔距名义位置","Not taught · using nominal fixed-pitch positions"],
      ["视觉标定工作区","Calibration workspace"],
      ["标定工作区","Calibration workspace"],
      ["打开标定工作区","Open calibration workspace"],
      ["前往标定","Go to Calibration"],
      ["开始标定","Start calibration"],
      ["全自动标定","Fully automatic calibration"],
      ["标定状态未知","Calibration status unknown"],
      ["标定准备","Calibration prep"],
      ["标定仍在后台进行或等待恢复","Calibration is still running in the background or awaiting recovery"],
      ["此滑块不影响标定","This slider does not affect calibration"],
      ["左端或右端物理端锁定后开始","Start after the left or right physical end is locked"],
      ["装入两瓶，逐孔点动对准并记录","Load two bottles; jog and record each slot"],
      ["自动到对端再装两瓶，记录其余两孔","Move to the far end, load two more, and record the remaining slots"],
      ["返回起点保存；四瓶保留可直接运行","Return to start and save; the four bottles stay for an immediate run"],
      ["确认参考","Confirm reference"],
      ["本端示教","Teach this end"],
      ["对端示教","Teach far end"],
      ["保存启用","Save and enable"],
      ["标定流程","Calibration sequence"],
      ["本步操作","This step"],
      ["互锁与参考确认","Interlocks and reference"],
      ["本端两瓶就位","Two bottles seated at this end"],
      ["点动对准并记录","Jog, align, and record"],
      ["自动换端再装瓶","Auto-move, then load the far end"],
      ["其余两孔记录","Record the remaining two slots"],
      ["保存并启用标定","Save and enable calibration"],
      ["标定步骤","Calibration steps"],
      ["维护监控","Maintenance monitor"],
      ["系统提示","System Notice"],
      ["安全确认","Safety Confirmation"],
      ["工作区","workspace"],
      ["系统","System"],
      ["提示","notice"],
      ["确定","OK"],
      ["连续运动无限位传感器，须持续观察并及时停止。是否继续？","Continuous motion has no limit sensors; continuous observation and prompt stopping are required. Continue?"],
      ["连续运动没有限位传感器，必须持续观察并及时停止。是否继续？","Continuous motion has no limit sensors; you must watch continuously and stop promptly. Continue?"],
      ["物理端已确认，滑台手动控制已锁定","Physical end confirmed; stage manual control locked"],
      ["连续运动安全确认","Continuous Motion Safety Confirmation"],
      ["连接控制器","Connect Controller"],
      ["继续运行","Continue"],
      ["继续","Continue"],
      ["取消","Cancel"],
      ["连接","Connect"]
    );
    // Late-added whole phrases + fragments so the single-pass scanner has a clean
    // match at every position (longest-first ordering means these never conflict
    // with the composites that already contain them).
    BIG.push(
      ["流程主线","Process Spine"],
      ["光学测量","Optical Measurement"],
      ["故障恢复","Fault Recovery"],
      ["指挥台","Command Deck"],
      ["必需计量","Required Metrology"],
      ["标定准入","Calibration Readiness"],
      ["泵驱动状态","Pump Driver State"],
      ["协调器授权","Coordinator Authority"],
      ["操作者决策","Operator Decision"],
      ["启动准备","Start Here"],
      ["等待连接","Awaiting connection"],
      ["等待","Awaiting"],
      ["参考","Reference"],
      ["完成","Complete"],
      ["计量","Metrology"],
      ["标定","Calibration"]
    );
    // Residual composites/fragments caught by the multi-view CJK audit. Whole
    // phrases come first (longest-first sort makes them win over their own
    // fragments), then the atomic fragments that compose everything else.
    BIG.push(
      ["参考已确认并锁定，现在不会移动。开始标定或滴定时按示教坐标定位。","Reference confirmed and locked; it will not move now. Calibration and titration start from taught coordinates."],
      ["仅建立并锁定坐标，暂不移动","Only establishes and locks coordinates; no motion for now"],
      ["开始标定或滴定时按示教坐标定位","positions to taught coordinates when calibration or titration begins"],
      ["按示教坐标定位","positions to taught coordinates"],
      ["仅建立并锁定坐标","Only establishes and locks coordinates"],
      ["每步需人工确认","Each step needs manual confirmation"],
      ["摄像头预览与执行器授权相互独立","Camera preview and actuator authority are independent"],
      ["预览与授权相互独立","Preview and authority are independent"],
      ["动作许可只取自执行器反馈","Action permissions come only from actuator feedback"],
      ["此处仅显示工程诊断信息","Only engineering diagnostics are shown here"],
      ["物理端确认已移至运行页","Physical-end confirmation has moved to the Run page"],
      ["维护泵送不做视觉终点检测","Service pumping does not use visual endpoint detection"],
      ["仅在出口已接安全废液容器时使用","only allowed when the outlet is connected to a safe waste container"],
      ["执行器仍是唯一开泵权限源","The actuator remains the only pump-run authority source"],
      ["滑台逐孔移动到针下由您点动对准并记录","the stage moves each slot under the needle for you to jog-align and record"],
      ["标定先安全离端","Calibration first backs off safely"],
      ["未建立参考时的连续运动速度","Continuous motion speed when reference is not established"],
      ["连续运动速度","Continuous motion speed"],
      ["执行器状态未知","Actuator state unknown"],
      ["执行器状态","Actuator state"],
      ["查看实时准入条件","View live readiness conditions"],
      ["查看准入条件","View readiness conditions"],
      ["完整自动流程","Full automatic cycle"],
      ["执行标定","Run Calibration"],
      ["此滑块不影响","this slider does not affect"],
      ["工程诊断信息","engineering diagnostics"],
      ["单瓶针下示教","single-bottle under-needle teaching"],
      ["往返采样","round-trip sampling"],
      ["已移至","moved to"],
      ["泵送","pumping"],
      ["不做","does not perform"],
      ["执行器","Actuator"],
      ["物理","physical"],
      ["识别","Detect"],
      ["找正","Align"],
      ["预检","Precheck"],
      ["开泵","Pump on"],
      ["坐标","coordinates"],
      ["暂不移动","no motion for now"],
      ["状态","status"],
      ["停止后需重新确认物理端","After stopping, re-contact and re-confirm the physical end"],
      ["后需重新",", then re-"],
      ["后"," after"],
      ["在","at "],
      ["并"," and "],
      ["，","; "],
      ["；","; "],
      ["。","."],
      ["、",", "]
    );
    // Native-English status constants the reverse map never covered, so zh-mode is
    // fully Chinese. Whole phrases first (longest-first sort keeps them ahead of the
    // bare-token fallbacks so e.g. "STAGE REFERENCE" wins over "STAGE").
    EN2ZH.push(
      ["OPTICAL CELL","光学检测池"],
      ["STAGE REFERENCE","滑台参考"],
      ["CAMERA PIPELINE","相机流水线"],
      ["OPERATOR","操作"],
      ["SEQUENCE","流程"],
      ["ADMISSION","准入"],
      ["PIPELINE","流水线"],
      ["REFERENCE","参考"],
      ["STAGE","滑台"],
      ["STALE","已过期"],
      ["IDLE","空闲"],
      ["CHECK","检查"],
      ["AUTO","自动"],
      ["HAND","手动"],
      ["OFF","关闭"]
    );
    // Shortened calibration action-button labels (see the cleanedHtml trims). The
    // longer composites they were cut down from already exist above; these atomic
    // forms give the en-mode scanner a clean 1:1 match after trimming.
    BIG.push(
      ["标定瓶已装入","Bottle loaded"],
      ["标定瓶已卸下","Bottle unloaded"],
      ["确认针下位置","Confirm under needle"],
      ["退出已请求","Exit requested"],
      ["退出标定","Exit calibration"],
      ["针下位置","under-needle position"],
      ["左端确认","Confirm Left"],
      ["右端确认","Confirm Right"]
    );
    BIG.push(
      ["确认物理端以锁定坐标基准；随后按示教坐标定位。","Confirm the physical end to lock the coordinate datum; subsequent positioning uses taught coordinates."],
      ["确认后锁定坐标基准；随后按示教坐标定位。","Confirmation locks the coordinate datum; subsequent positioning uses taught coordinates."],
      ["坐标已锁定；标定与滴定按示教坐标定位。","Coordinates are locked. Calibration and titration use taught coordinates."],
      ["物理端已确认，坐标已锁定。标定与滴定按示教坐标定位。","Physical end confirmed; coordinates are locked. Calibration and titration use taught coordinates."],
      ["确认物理端后：本端装瓶并逐孔示教，换端后示教其余孔位，返回起点保存启用。","After confirming the physical end: load and teach slots at this end, teach remaining slots at the opposite end, then return to the start and save."],
      ["系统已启用。请确认物理端以锁定坐标基准。","The system is enabled. Confirm the physical end to lock the coordinate datum."],
      ["请将托盘接触左端 X=0 或右端 X=240 后确认物理端，以锁定坐标基准。","Contact the tray to the left end (X=0) or the right end (X=240), then confirm the physical end to lock the coordinate datum."],
      ["等待执行器状态。","Awaiting actuator status."],
      ["等待控制链路与执行器状态。","Awaiting the control link and actuator status."],
      ["确认物理端并锁定坐标基准","Confirm the physical end and lock the coordinate datum"],
      ["确认后 5 秒内按住开泵。松开、失焦、断连或超时即停。维护泵送不进行终点检测。","Within 5 s of confirmation, hold to run the pump. Release, focus loss, disconnect or timeout stops the pump. Service pumping does not perform endpoint detection."],
      ["请确认出口已接入废液容器，人员已离开泵、针头与滑台。","Confirm that the outlet is connected to a waste vessel and that personnel are clear of the pump, needle and stage."],
      ["示教点动使用驱动安全速度。普通停止保留参考；软件全停将撤销参考。","Teach jog uses the driver safe speed. A normal stop retains the reference; software stop invalidates it."],
      ["已有四孔示教记录，请前往标定页确认沿用或重新标定。","A four-slot teach record exists; go to the calibration page to reuse it or recalibrate."],
      ["已保存示教记录，须前往标定页确认沿用或重新标定。","A saved teach record exists; confirm reuse or recalibrate on the calibration page."],
      ["已有示教记录 · 待标定页确认","Teach record on file · confirm on the calibration page"],
      ["已有记录，请前往标定页确认","Record on file; confirm on the calibration page"],
      ["检测到已保存并通过校验的四孔示教标定记录，尚未在本次会话中确认。","A saved and validated four-slot teach calibration record was detected; it has not yet been confirmed in this session."],
      ["可沿用该记录直接开始滴定流程；若托盘、瓶架或针头位置已变动，应重新执行四孔示教标定。","The record may be reused to start the titration workflow directly; if the tray, bottle rack, or needle position has changed, the four-slot teach calibration should be repeated."],
      ["标定记录确认","Calibration Record Confirmation"],
      ["沿用既有标定并返回运行页","Reuse existing calibration and return to Run page"],
      ["沿用既有标定","Reuse existing calibration"],
      ["重新标定","Recalibrate"],
      ["记录时间：","Recorded at: "],
      ["示教坐标：","Taught slot coordinates: "],
      ["停止滴定仅停泵并结束流程，参考保留；软件全停会撤销参考，均不替代硬件急停。","Stop Titration only stops the pump and ends the run, keeping the reference; a software stop invalidates the reference. Neither replaces the hardware E-stop."],
      ["滴定已停止，参考保持有效。可将滑台复位至左端或右端工作位（示教轨迹的初始位置），或保持当前位置。","Titration stopped; the reference remains valid. The stage may be reset to the left or right working position (the initial position of the taught trajectory), or kept where it is."],
      ["滴定已停止：泵已关闭，本次流程已结束；参考与示教记录保持有效。可直接开始新流程，或将滑台复位至左端/右端工作位。","Titration stopped: the pump is off and this run has ended; the reference and teach record remain valid. A new run may be started directly, or the stage may be reset to the left/right working position."],
      ["当前没有正在运行的滴定流程；泵保持关闭，参考保持有效。","No titration run is in progress; the pump stays off and the reference remains valid."],
      ["示教标定进行中不适用停止滴定；请退出标定，或使用标定工作区的软件全停。","Stop Titration does not apply during teach calibration; exit calibration, or use the software stop in the calibration workspace."],
      ["拒绝复位滑台：仅在空闲状态下允许复位。","Stage reset refused: reset is only allowed while idle."],
      ["拒绝复位滑台：须先启用执行器并确认物理端参考。","Stage reset refused: enable the actuators and confirm the physical-end reference first."],
      ["拒绝复位滑台：滑台仍有未完成运动。","Stage reset refused: the stage still has an unfinished motion."],
      ["拒绝复位滑台：水泵反馈仍在运行，已发送停泵命令。","Stage reset refused: pump feedback still reports running; a stop command has been sent."],
      ["滑台正在复位至工作位","Stage resetting to working position"],
      ["保持当前位置","Keep current position"],
      ["复位到左端","Reset to left end"],
      ["复位到右端","Reset to right end"],
      ["滑台复位","Stage Reset"],
      ["停止滴定","Stop Titration"],
      ["拒绝针头点动：将超出名义孔位±15mm示教范围或物理端保护区。","Teach jog refused: it would exceed the ±15 mm teach range around the nominal slot or enter the physical-end guard zone."],
      ["拒绝针头点动：滑台参考、位置或运动状态无效。","Teach jog refused: stage reference, position or motion state is invalid."],
      ["拒绝针头点动：仅允许 0.10 / 0.25 / 0.50 mm。","Teach jog refused: only 0.10 / 0.25 / 0.50 mm steps are allowed."],
      ["滴定定位使用各孔示教坐标。标定完成后四瓶保留于托盘，可开始完整流程。","Titration positioning uses taught slot coordinates. After calibration the four bottles remain on the tray and the full run may start."],
      ["连续运动将使位置参考失效；停止后须重新确认物理端。该速率不用于标定。","Continuous motion invalidates the position reference; after stopping, re-confirm the physical end. This rate is not used for calibration."],
      ["物理端确认位于运行页；此处为工程诊断。","Physical-end confirmation is on the run page; this panel is engineering diagnostics."],
      ["视觉仅用于终点判定；定位由示教坐标保证","Vision is used only for endpoint determination; positioning is guaranteed by taught coordinates."],
      ["视觉滴定须使用与当前相机模式匹配的有效标定。","Visual titration requires a valid calibration matching the current camera mode."],
      ["控制链路已连接，等待摄像头就绪。执行器保持当前状态，须明确启用。","Control link connected; awaiting camera readiness. Actuators remain in the current state and must be enabled explicitly."],
      ["请完成两端装瓶与四孔示教；完成后四瓶保留于托盘，可开始完整流程。","Complete loading at both ends and four-slot teaching; the four bottles remain on the tray and the full run may then start."],
      ["物理端参考已满足，可开始四孔示教标定。","The physical-end reference is satisfied; four-slot teach calibration may start."],
      ["物理端已确认，速度滑块已锁定。","Physical end confirmed; the speed slider is locked."],
      ["末孔记录后返回起点并保存启用。","After the last slot is recorded, return to the start and save."],
      ["本端示教完成；随后移至对端装瓶。","Teaching at this end is complete; the stage then moves to the opposite end for loading."],
      ["记录本孔坐标后移至下一孔。","This slot coordinate is recorded, then the stage moves to the next slot."],
      ["四孔示教标定完成并已保存启用。四瓶保留于托盘，可于运行页开始顺序滴定。","Four-slot teach calibration is saved and enabled. The four bottles remain on the tray; sequential titration may start on the run page."],
      ["四瓶保留于托盘，可于运行页开始顺序滴定。","The four bottles remain on the tray; sequential titration may start on the run page."],
      ["请人工将托盘移到左/右物理端并重新确认参考以恢复。","Manually move the tray to the left/right physical end and re-confirm the reference to recover."],
      ["软件全停完成，参考已撤销。须重新确认物理端后方可继续。","Software stop complete; the reference is invalidated. Re-confirm the physical end before continuing."],
      ["演练循环已完成一周，参考保持有效。实机将持续循环，直至暂停或软件全停。","The rehearsal completed one loop; the reference remains valid. On hardware the cycle continues until pause or software stop."],
      ["按该孔示教坐标绝对定位。","Absolute positioning to the taught coordinate of this slot."],
      ["终点预检：固定针下观察区确认未达终点并采集基线。","Endpoint pre-check: confirm non-endpoint status in the fixed under-needle observation zone and acquire the baseline."],
      ["滴定进行中：泵运行并持续监测终点。","Titration in progress: the pump is running with continuous endpoint monitoring."],
      ["已达终点。终点后静置 60 秒，再复检。","Endpoint reached. Settle 60 s after endpoint, then recheck."],
      ["已达终点。终点后静置，再复检。","Endpoint reached. Settle after endpoint, then recheck."],
      ["本轮扫描完成，正在移至另一工作端交接。","This sweep is complete; moving to the other working end for handoff."],
      ["装瓶与卸瓶均须操作者确认","Load and unload both require operator confirmation"],
      ["端点自动装卸，无需逐步确认","Automatic endpoint load/unload; stepwise confirmation is not required"],
      ["执行器未启用 · 须先启用执行器","Actuators not enabled · enable actuators first"],
      ["执行器未启用 · 终点检测待机","Actuators not enabled · endpoint detection standby"],
      ["固定针下观察区检测中 · 等待观测帧…","Fixed under-needle observation in progress · awaiting an observation frame"],
      ["须先确认同侧物理端以锁定坐标基准。","The same-side physical end must be confirmed first to lock the coordinate datum."],
      ["双手离开后确认装瓶。","Confirm loading once both hands are clear."],
      ["双手离开后确认卸瓶。","Confirm unloading once both hands are clear."],
      ["随后向对端扫描滴定该对。","The stage then sweeps toward the opposite end, titrating this pair."],
      ["可停止，当前短脉冲完成后锁定。","Stop is available; the stage locks after the current short pulse."],
      ["可继续微调、停止锁定，或确认针下位置。","Continue fine adjustment, stop to lock, or confirm the under-needle position."],
      ["对照针头与瓶口点动，使瓶口中心对准针头正下方后确认“记住针下位置”。","Jog while comparing the needle and bottle mouth until the mouth centre is aligned under the needle, then confirm Remember needle position."],
      ["对照十字丝与瓶底圆心点动，使瓶底圆心对准此框后确认“记住本孔针下位置”。","Jog the bottle-bottom centre onto the crosshair, then confirm Remember this slot's needle position."],
      ["对照针头与瓶口点动，使瓶口中心对准针头正下方后确认“记住本孔针下位置”。","Jog while comparing the needle and bottle mouth until the mouth centre is aligned under the needle, then confirm Remember this slot's needle position."],
      ["请确认托盘已可靠接触","Confirm that the tray is in reliable contact with"],
      ["请确认瓶口中心已对准针头正下方，滑台已停止且无人接触设备。","Confirm that the bottle-mouth centre is aligned under the needle, the stage is stopped, and no personnel are in contact with the equipment."],
      ["请确认瓶底圆心已对准针头正下方，滑台已停止且无人接触设备。","Confirm that the bottle-bottom centre is aligned under the needle, the stage is stopped, and no personnel are in contact with the equipment."],
      ["正在移动至工作位置，准备示教标定。","Moving to the working position in preparation for teach calibration."],
      ["【步骤 6/6：返回起点】四孔已全部记录，滑台正在返回起点；到达后保存并启用，四瓶保留于托盘。","Step 6/6 · Returning to start: all four slots are recorded; the stage is returning to the start. On arrival the record is saved and enabled, and the four bottles remain on the tray."],
      ["【步骤 4/6：对端装瓶】前两孔已记录，滑台正在移至对端工作位进行第二次装瓶，请勿触碰设备。","Step 4/6 · Load at far end: the first two slots are recorded; the stage is moving to the far working end for the second load. Do not touch the equipment."],
      ["执行器错误 · 所有动作已锁定","Actuator fault · all motion locked"],
      ["等待执行器授权。","Awaiting actuator authorization."],
      ["以执行器反馈为准","per actuator feedback"],
      ["须启用执行器","Actuators must be enabled"],
      ["须明确启用","must be enabled explicitly"],
      ["前往处理","Proceed to resolution"],
      ["操作者停止泵维护","Operator stopped pump service"],
      ["已确认 · 按住预充","Confirmed · hold to prime"],
      ["已确认 · 按住冲洗","Confirmed · hold to flush"],
      ["请前往标定工作区重新示教","Return to the calibration workspace and re-teach"],
      ["尚不能确认针下位置：请先停止点动并等待滑台锁定。","The under-needle position cannot be confirmed yet: stop jogging and wait for the stage to lock."],
      ["管路预充运行中；松开即停，","Line priming in progress; release to stop, "],
      ["管路冲洗运行中；松开即停，","Line flushing in progress; release to stop, "],
      ["确认左侧物理端参考","Confirm the left physical-end reference"],
      ["确认右侧物理端参考","Confirm the right physical-end reference"],
      ["请确认托盘已可靠接触左侧共同端面 X=0。","Confirm that the tray is in reliable contact with the left common end face X=0."],
      ["请确认托盘已可靠接触右侧共同端面 X=240。","Confirm that the tray is in reliable contact with the right common end face X=240."],
      ["视觉滴定需与当前相机模式匹配的有效标定。","Visual titration requires a valid calibration matching the current camera mode."],
      ["在当前端点装入两瓶；本端滴定完成后平移对侧","Load two bottles at this end; after local titration, move to the opposite end"],
      ["终点静置 60 秒，复检后平移至对侧装新瓶并循环","Settle 60 s after endpoint, recheck, then move to the opposite end, reload, and repeat"],
      ["终点静置后复检，再平移至对侧装新瓶并循环","After endpoint settle and recheck, move to the opposite end, reload, and repeat"],
      ["终点静置时间","Endpoint settle time"],
      ["滴定停泵后静置，再复检终点。范围 10–600 秒。","After the pump stops, settle then recheck the endpoint. Range 10–600 s."],
      ["结束后复检终点","Recheck endpoint when the timer ends"],
      ["结束后解锁","Unlock when the timer ends"],
      ["终点后静置，复检终点","Settle after endpoint, then recheck"],
      ["终点静置","Endpoint settle"],
      ["模式: 人工装卸。","Mode: manual load/unload."],
      ["装卸动作尚未完成","A load/unload action is still pending"],
      ["装卸动作尚未清空","Load/unload actions are not yet cleared"],
      ["减少静置时间","Decrease settle time"],
      ["增加静置时间","Increase settle time"],
      ["点击输入静置秒数","Click to enter settle seconds"],
      ["自动视觉滴定与终点监测","Automatic visual titration and endpoint monitoring"],
      ["固定观察区确认终点状态与基线","Confirm endpoint status and baseline in the fixed observation zone"],
      ["单瓶：终点状态与基线预检","Single bottle: endpoint status and baseline pre-check"],
      ["自动滴定与碘色终点监测","Automatic titration with iodine-colour endpoint monitoring"],
      ["自动滴定与深褐色终点监测","Automatic titration with dark-brown endpoint monitoring"],
      ["单瓶滴定与终点监测","Single-bottle titration and endpoint monitoring"],
      ["管路预充运行中 · 维护","Line priming in progress · service"],
      ["管路冲洗运行中 · 维护","Line flushing in progress · service"],
      ["维护启动与视觉滴定完全分离；协调器仍是唯一开泵权限源。","Service start is fully separate from visual titration; the coordinator remains the only pump-run authority."],
      ["泵反馈：仍在运行（危险）","Pump feedback: still running (hazard)"],
      ["泵反馈：已关闭","Pump feedback: off"],
      ["下一步：人工回到物理端并重新确认参考","Next: return to the physical end and re-confirm the reference"],
      ["仍在运行（危险）","still running (hazard)"],
      ["物理端 X=0 · 工作端 X=24","Physical X=0 · working X=24"],
      ["工作端 X=216 · 物理端 X=240","Working X=216 · physical X=240"],
      ["观察区未见深色（正常）","No dark liquid in the observation zone (normal)"],
      ["观察区未见深色(正常)","No dark liquid in the observation zone (normal)"],
      ["观察区检出深色液体","Dark liquid detected in the observation zone"],
      ["参考完成，可开始循环","Reference complete; ready to start cycle"],
      ["已中止锁定，参考失效","Aborted and locked; reference invalid"],
      ["标定记录无效，请重新四孔示教","Calibration record invalid; re-teach all four slots"],
      ["标定记录无效 · 请重新四孔示教","Calibration record invalid · re-teach all four slots"],
      ["请先连接 rosbridge","Connect rosbridge first"],
      ["连接 rosbridge","Connect rosbridge"],
      ["孔位针下人工示教","Under-needle slot teaching"],
      ["端点装瓶交接","Endpoint load/unload handoff"],
      ["瓶位找正定位","Slot positioning"],
      ["颜色基线预检","Color baseline pre-check"],
      ["视觉滴定终点","Visual titration endpoint"],
      ["转场下瓶装新瓶","Transfer: unload and reload"],
      ["正在停止维护泵送","Stopping service pumping"],
      ["记录本孔并完成标定","Record this slot and finish calibration"],
      ["记录本孔并前往对端装瓶","Record this slot and load at the far end"],
      ["记录本孔并移动到下一孔","Record this slot and move to the next"],
      ["确认左端 X=0","Confirm left end X=0"],
      ["确认右端 X=240","Confirm right end X=240"],
      ["连接中…","Connecting…"],
      ["正在断开…","Disconnecting…"],
      ["安全断开中…","Safe disconnect…"],
      ["待确认左端","Pending: left end"],
      ["待确认右端","Pending: right end"],
      ["左端已确认","Left end confirmed"],
      ["右端已确认","Right end confirmed"],
      ["左端起","From the left end"],
      ["右端起","From the right end"],
      ["未选定瓶位","No bottle selected"],
      ["当前孔位","Current slot"],
      ["终点已确认","Endpoint confirmed"],
      ["终点监测中","Monitoring endpoint"],
      ["瓶底圆心对准此框","Align bottle-bottom center here"],
      ["滑台到位中","Stage moving into place"],
      ["针下目标","Under-needle target"],
      ["深色像素","Dark pixels"],
      ["装瓶端","Loading end"],
      ["已记录：","Recorded: "],
      ["名义 X=","nominal X="],
      ["驱动 X","Driver X"],
      ["协调器 X","Coordinator X"],
      ["滑台：运动中","Stage: moving"],
      ["滑台：已锁定","Stage: locked"],
      ["滑台：未锁定","Stage: unlocked"],
      ["滑台：","Stage: "],
      ["泵反馈：","Pump feedback: "],
      ["下一步：","Next: "],
      ["示教","taught"],
      ["名义","nominal"],
      ["收起或展开启动准备","Collapse or expand start-here"],
      ["收起 / 展开","Collapse / expand"],
      ["当前状态不允许开始四孔示教标定","Current state does not allow starting four-slot teach calibration"],
      ["当前状态不允许启动","Current state does not allow start"],
      ["1号瓶(216mm)","Bottle 1 (216 mm)"],
      ["2号瓶(152mm)","Bottle 2 (152 mm)"],
      ["3号瓶(88mm)","Bottle 3 (88 mm)"],
      ["4号瓶(24mm)","Bottle 4 (24 mm)"],
      ["端点装卸需逐步确认","Endpoint load/unload requires stepwise confirmation"],
      ["本端两瓶","both bottles at this end"],
      ["按住预充 10s","Hold to prime 10 s"],
      ["按住冲洗 30s","Hold to flush 30 s"],
      ["按住预充 · 最长 10s","Hold to prime · max 10 s"],
      ["按住冲洗 · 最长 30s","Hold to flush · max 30 s"],
      ["按住正转 30s","Hold forward 30 s"],
      ["按住反转 30s","Hold reverse 30 s"],
      ["按住正转送液 · 最长 30s","Hold forward dispense · max 30 s"],
      ["按住反转回收 · 最长 30s","Hold reverse recovery · max 30 s"],
      ["已确认 · 按住正转","Confirmed · hold to run forward"],
      ["已确认 · 按住反转","Confirmed · hold to run reverse"],
      ["确认泵正转送液","Confirm forward dispensing"],
      ["确认泵反转回收","Confirm reverse recovery"],
      ["泵正转送液运行中 · 维护","Pump forward dispensing · service"],
      ["泵反转回收运行中 · 维护","Pump reverse recovery · service"],
      ["泵正转送液运行中 · 松开按钮立即停止。","Pump forward dispensing · release the button to stop immediately."],
      ["泵反转回收运行中 · 松开按钮立即停止。","Pump reverse recovery · release the button to stop immediately."],
      ["将以维护速度向针头方向送液。请确认出口已接入废液或接收容器，人员已离开泵、针头与滑台。","Dispenses toward the needle at the service speed. Confirm the outlet is connected to a waste or receiving vessel and personnel are clear of the pump, needle and stage."],
      ["将以维护速度反向抽液，把针头与管路中的碘液送回试剂瓶。请确认进液端仍在试剂瓶液面下、针头处有液可回抽，人员已离开泵、针头与滑台。","Runs the pump in reverse at the service speed, returning the iodine in the needle and tubing to the reagent bottle. Confirm the intake end is below the reagent-bottle liquid level, there is liquid at the needle to draw back, and personnel are clear of the pump, needle and stage."],
      ["维护泵送不进行终点检测。正转向针头送液（出口须接容器）；反转把管路中的碘液抽回试剂瓶；按住运行，松开即停。","Service pumping does not perform endpoint detection. Forward feeds toward the needle (outlet must go to a vessel); reverse draws the iodine in the line back to the reagent bottle. Hold to run, release to stop."],
      ["泵反转通道未接线或未验证，无法反转回收","Pump reverse channel not wired or not verified; reverse recovery unavailable"],
      ["正转送液与反转回收共用此速度。修改立即写入泵驱动并持久化，下次开泵生效。","Forward dispensing and reverse recovery share this speed. Changes are written to the pump driver and persisted immediately; they take effect at the next pump start."],
      ["输入正反转占空比（1–100 的整数，单位 %）","Enter the forward/reverse duty (integer 1\u2013100, %)"],
      ["尚未收到泵驱动状态，无法调整正反转速度","Pump driver status not received yet; cannot adjust forward/reverse speed"],
      ["拒绝设置正反转速度: 占空比必须在 1% 到 100% 之间","Forward/reverse speed change refused: duty must be between 1% and 100%"],
      ["减小正反转占空比","Decrease forward/reverse duty"],
      ["增大正反转占空比","Increase forward/reverse duty"],
      ["减小 5%","Decrease 5%"],
      ["增大 5%","Increase 5%"],
      ["正反转速度","Forward/reverse speed"],
      ["正转送液使用此速度。修改立即写入泵驱动并持久化，下次开泵生效。","Forward dispensing uses this speed. Changes are written to the pump driver and persisted immediately; they take effect at the next pump start."],
      ["输入正转占空比（1–100 的整数，单位 %）","Enter the forward duty (integer 1\u2013100, %)"],
      ["尚未收到泵驱动状态，无法调整正转速度","Pump driver status not received yet; cannot adjust forward speed"],
      ["拒绝设置正转速度: 占空比必须在 1% 到 100% 之间","Forward speed change refused: duty must be between 1% and 100%"],
      ["减小正转占空比","Decrease forward duty"],
      ["增大正转占空比","Increase forward duty"],
      ["正转速度","Forward speed"],
      ["正转送液","Forward dispensing"],
      ["反转回收","Reverse recovery"],
      ["按住滴定流量出水 · 最长 30s","Hold titration-rate dispense · max 30 s"],
      ["已确认 · 按住出水","Confirmed · hold to dispense"],
      ["确认滴定流量出水","Confirm titration-rate dispense"],
      ["滴定流量出水运行中 · 维护","Titration-rate dispensing in progress · service"],
      ["滴定流量出水运行中 · 松开按钮立即停止。","Titration-rate dispensing running · release the button to stop immediately."],
      ["将以标准滴定占空比出水，用于称重法标定滴定流量。请确认出口已接入称量或废液容器，人员已离开泵、针头与滑台。","Dispenses at the standard titration duty for weigh-based flow calibration. Confirm the outlet is connected to a weighing or waste vessel and personnel are clear of the pump, needle and stage."],
      ["滴定与“滴定流量出水”共用此速度（泵 PWM 占空比）。修改立即写入泵驱动并持久化，下次开泵生效。","Titration and titration-rate dispense share this speed (pump PWM duty). Changes are written to the pump driver and persisted immediately; they take effect at the next pump start."],
      ["输入滴定流量占空比（1–100 的整数，单位 %）","Enter the titration flow duty (integer 1\u2013100, %)"],
      ["占空比必须是 1 到 100 之间的数值","Duty must be a number between 1 and 100"],
      ["尚未收到泵驱动状态，无法调整滴定流量","Pump driver status not received yet; cannot adjust titration flow"],
      ["拒绝设置滴定流量速度: 占空比必须在 1% 到 100% 之间","Titration flow change refused: duty must be between 1% and 100%"],
      ["点击输入精确占空比","Click to type an exact duty"],
      ["滴定流量速度","Titration flow speed"],
      ["减小滴定流量占空比","Decrease titration flow duty"],
      ["增大滴定流量占空比","Increase titration flow duty"],
      ["减小 2%","Decrease 2%"],
      ["增大 2%","Increase 2%"],
      ["请先连接控制","Connect control first"],
      ["输入数值","Enter a value"],
      ["滴定流量出水","Titration-rate dispense"],
      ["维护启动与视觉滴定完全分离；执行器仍是唯一开泵权限源。","Service start is fully separate from visual titration; the actuator remains the only pump-run authority."]
    );
    // ── 后端提示语 / 联锁消息补全（学术化整句；参数化句见 PATTERNS）──
    BIG.push(
      // 联锁消息（blocker.message）
      ["执行器尚未启用","The actuators are not yet enabled"],
      ["网页控制心跳未建立或已超时","The web-control heartbeat is not established or has timed out"],
      ["视觉处理节点心跳未建立或已超时","The vision-processing node heartbeat is not established or has timed out"],
      ["滑台物理端参考无效或软件位置未知","The stage physical-end reference is invalid or its software position is unknown"],
      ["滑台参考代次与协调器不一致","The stage reference epoch does not match the coordinator"],
      ["滑台电机方向尚未标定","The stage motor direction is not yet calibrated"],
      ["滑台仍在运动","The stage is still moving"],
      ["水泵反馈仍为运行","Pump feedback still reports running"],
      ["尚未收到滑台状态","No stage status has been received yet"],
      ["尚未收到摄像头心跳","No camera heartbeat has been received yet"],
      ["请先确认左端或右端物理参考","Confirm the left- or right-end physical reference first"],
      ["滑台参考侧无效，必须明确为 LEFT 或 RIGHT","The stage reference side is invalid; it must be explicitly LEFT or RIGHT"],
      ["滑台起始坐标不可用","The stage start coordinate is unavailable"],
      ["当前坐标既不是已确认物理端，也不在 24..216 mm 自动安全范围","The current coordinate is neither a confirmed physical end nor within the 24–216 mm automatic safe range"],
      ["当前坐标既不是已确认物理端，也不在 24..216 mm 自动软范围","The current coordinate is neither a confirmed physical end nor within the 24–216 mm automatic soft range"],
      ["滑台仍有待完成或待发布的自动动作","The stage still has a pending or unpublished automatic motion"],
      ["滑台仍有待完成动作","The stage still has a pending motion"],
      ["装卸动作尚未完成","A load/unload action is still pending"],
      ["水泵仍在运行，标定前必须停止","The pump is still running; it must be stopped before calibration"],
      ["示教标定会话已经在进行","A teach-calibration session is already in progress"],
      ["示教标定会话尚未结束","The teach-calibration session has not ended yet"],
      ["当前装机未启用管路维护泵送","Line-service pumping is not enabled on this build"],
      ["管路维护模式无效","The line-service mode is invalid"],
      ["滑台尚未锁定","The stage is not yet locked"],
      ["已有管路维护泵送会话","A line-service pumping session already exists"],
      ["摄像头图像管线版本不匹配","The camera image-pipeline version does not match"],
      ["摄像头没有使用 MJPEG 格式","The camera is not using the MJPEG format"],
      ["摄像头正在建立帧率测量窗口，请稍候","The camera is establishing its frame-rate measurement window; please wait"],
      ["驱动不可用","the driver is unavailable"],
      // 拒绝类前缀（与内层消息组合翻译）
      ["拒绝启动: ","Start refused: "],
      ["拒绝管路维护: ","Line service refused: "],
      ["拒绝示教标定：","Teach calibration refused: "],
      ["拒绝单瓶滴定: ","Single-bottle titration refused: "],
      ["拒绝单瓶开泵: ","Single-bottle pump-on refused: "],
      ["拒绝手动滑台: ","Manual stage refused: "],
      ["拒绝物理端确认: ","Physical-end confirmation refused: "],
      ["拒绝启用系统: ","System enable refused: "],
      ["拒绝标定装瓶确认：","Calibration load confirmation refused: "],
      ["拒绝无效物理端确认: ","Invalid physical-end confirmation refused: "],
      ["拒绝继续: ","Resume refused: "],
      ["拒绝复位滑台：","Stage reset refused: "],
      ["拒绝针头点动：","Needle jog refused: "],
      // 拒绝类内层/尾部片段
      ["；当前未执行任何装瓶或滑台运动。","; no loading or stage motion has been performed."],
      ["。流程仍暂停，参考保持有效。",". The run stays paused and the reference remains valid."],
      [" 泵从未启动，滑台参考保持有效，可检查后重试。"," The pump never started; the stage reference remains valid — inspect and retry."],
      ["请先把滑台放到左/右物理端并明确确认。","Place the stage at the left/right physical end and confirm it explicitly first."],
      ["当前位置在物理端。请先把样品孔移到针下后再开始。","The stage is at a physical end. Move the sample slot under the needle before starting."],
      ["工作端位置或滑台参考无效。","The working-end position or the stage reference is invalid."],
      ["标定起点必须位于已确认物理端或 24..216 mm 自动软范围。","The calibration start point must lie at a confirmed physical end or within the 24–216 mm automatic soft range."],
      ["会话或确认令牌已失效。","The session or confirmation token has expired."],
      ["缺少本次安全确认标识","The safety-confirmation token for this run is missing"],
      ["终点或基线复检尚未完成，或滑台未锁定","the endpoint or baseline re-check is incomplete, or the stage is not locked"],
      ["网页控制会话无效或心跳已超时，请重新连接。","The web-control session is invalid or its heartbeat has timed out; reconnect."],
      ["上一条启动请求仍在等待驱动确认","the previous start request is still awaiting driver confirmation"],
      ["协调器正被其它流程占用","the coordinator is occupied by another workflow"],
      ["控制会话无效或已超时","the control session is invalid or has timed out"],
      ["物理端已经确认；为保护参考坐标，需先中止并使参考失效后才能手动移动","the physical end is already confirmed; to protect the reference coordinate, abort and invalidate the reference before moving manually"],
      ["自动运动尚未结束","the automatic motion has not finished"],
      ["系统尚未启用","the system is not yet enabled"],
      ["水泵反馈仍在运行，已发送停泵命令","pump feedback still reports running; a stop command has been sent"],
      ["拒绝物理端确认: 装卸动作尚未清空","Physical-end confirmation refused: load/unload actions are not yet cleared"],
      ["当前自动流程状态为 ","the current automatic-workflow state is "],
      ["当前流程状态为 ","the current workflow state is "],
      // 状态/流转提示（无参数整句）
      ["正在等待滑台解锁确认。","Awaiting stage-unlock confirmation."],
      ["正在等待滑台解锁确认后执行运动。","Awaiting stage-unlock confirmation before executing the motion."],
      ["手动连续运动已启动；请持续观察机构并在接触物理端面前低速停止。","Manual continuous motion has started; keep observing the mechanism and stop it slowly before it contacts the physical-end face."],
      ["正在解锁滑台并启动手动连续运动；参考位置已失效，停止后请重新确认左/右物理端。","Unlocking the stage and starting manual continuous motion; the reference position is invalidated — after stopping, re-confirm the left/right physical end."],
      ["已取消手动滑台启动: 网页控制会话已失效。","Manual stage start cancelled: the web-control session has expired."],
      ["控制会话已安全撤销；泵和滑台均确认停止，网页可以断开。","The control session has been safely released; the pump and stage are both confirmed stopped, and the web page may disconnect."],
      ["未发布的滑台运动已取消；参考位置未知，请重新确认左/右物理端。","The unpublished stage motion was cancelled; the reference position is unknown — re-confirm the left/right physical end."],
      ["停止等待超时，滑台参考位置未知且保持锁定；请检查后重新确认左/右物理端。","The stop wait timed out; the stage reference position is unknown and remains locked — inspect, then re-confirm the left/right physical end."],
      ["已停止但滑台参考位置未知。请检查机构，将托盘移到标记的左/右物理端后重新确认。","Stopped, but the stage reference position is unknown. Inspect the mechanism, move the tray to the marked left/right physical end, and re-confirm."],
      ["已停止继续点动；当前短脉冲完成后自动锁定。紧急情况请使用软件全停。","Jogging stopped; the stage locks automatically after the current short pulse. In an emergency, use the software stop."],
      ["滑台已停止且参考位置失效；检查后重新确认左/右物理端，系统将开始新循环。","The stage has stopped and its reference position is invalidated; inspect and re-confirm the left/right physical end, and the system will begin a new cycle."],
      ["滑台已停止并锁定，当前位置参考保持有效。","The stage has stopped and is locked; the current-position reference remains valid."],
      ["滑台参考位置在示教标定期间失效","The stage reference position was lost during teach calibration"],
      ["滑台参考位置在示教标定期间失效；已停止标定并保持锁定。托盘上可能仍装有瓶，请人工检查后重新确认物理端。","The stage reference position was lost during teach calibration; calibration has stopped and remains locked. Bottles may still be on the tray — inspect manually, then re-confirm the physical end."],
      ["滑台参考位置已失效，请重新移动到左/右物理端面并确认。","The stage reference position is invalidated; move to the left/right physical-end face again and confirm."],
      ["已中止并保持锁定，滑台参考已失效；托盘上可能仍装有瓶。请检查机构并重新确认物理端，随后可退出标定。","Aborted and held locked; the stage reference is invalidated. Bottles may still be on the tray — inspect the mechanism and re-confirm the physical end, after which calibration can be exited."],
      ["已中止并保持锁定，滑台参考已失效；托盘上可能仍装有瓶。请检查机构并重新确认物理端。","Aborted and held locked; the stage reference is invalidated. Bottles may still be on the tray — inspect the mechanism and re-confirm the physical end."],
      ["已中止并保持锁定，滑台参考已失效；请将托盘移到标记的左/右物理端并重新确认。","Aborted and held locked; the stage reference is invalidated. Move the tray to the marked left/right physical end and re-confirm."],
      ["手动滴定结束, 60秒后解锁。","Manual titration finished; unlocking after 60 s."],
      ["单瓶预检未通过：滴定前底色已呈碘色。","Single-bottle pre-check failed: the pre-titration colour already shows iodine."],
      ["手动滴定后处理结束，滑台保持锁定；需要动作时由协调器按流程解锁。","Manual-titration post-processing finished; the stage stays locked and is released by the coordinator as the workflow requires."],
      ["单瓶终点或基线状态已变化","The single-bottle endpoint or baseline state has changed"],
      ["单瓶视觉预检：未达终点已确认，正在采集滴定前基线。","Single-bottle visual pre-check: not-at-endpoint confirmed; acquiring the pre-titration baseline."],
      ["单瓶视觉预检：检测到终点颜色，正在复核，泵保持关闭。","Single-bottle visual pre-check: endpoint colour detected; re-verifying, pump kept off."],
      ["单瓶滴定 1/2：请确认目标瓶已人工放到针头正下方；正在用固定针下观察区确认未达终点并采集滴定前基线。","Single-bottle titration 1/2: confirm the target bottle is placed manually directly under the needle; the fixed under-needle observation zone is confirming not-at-endpoint and acquiring the pre-titration baseline."],
      ["单瓶滴定 2/2：滴定中，持续监测终点颜色。","Single-bottle titration 2/2: titrating; the endpoint colour is monitored continuously."],
      ["已请求退出标定；当前移动完成后将自动返回起始端。","Exit requested; the stage will return to the start end automatically after the current motion completes."],
      ["已请求退出；当前短点动完成后将自动返回起始端。","Exit requested; the stage will return to the start end automatically after the current short jog completes."],
      ["退出已请求；正在继续返回起始端，请勿触碰设备。","Exit requested; continuing to return to the start end — do not touch the equipment."],
      ["已退出示教标定，本次结果未保存；托盘上已装入的瓶保持原位。","Teach calibration exited without saving; bottles already loaded remain in place."],
      ["已退出示教标定，本次结果未保存；滑台参考保持有效。","Teach calibration exited without saving; the stage reference remains valid."],
      ["已退出示教标定；未装入任何瓶，滑台参考保持有效。","Teach calibration exited; no bottles were loaded and the stage reference remains valid."],
      ["已关闭示教标定页面；托盘上可能仍装有瓶，禁止自动运动，请检查机构并重新确认物理端。","The teach-calibration page was closed; bottles may still be on the tray. Automatic motion is disabled — inspect the mechanism and re-confirm the physical end."],
      ["已关闭示教标定页面；托盘上可能仍装有瓶，请检查机构。","The teach-calibration page was closed; bottles may still be on the tray — inspect the mechanism."],
      ["已关闭示教标定页面。","The teach-calibration page was closed."],
      ["四个孔位针下位置全部记录完成，正在返回起始端；到达后保存并启用。","All four under-needle positions are recorded; returning to the start end. The record is saved and enabled on arrival."],
      ["正在停止滑台并等待当前运动终态: ","Stopping the stage and awaiting the final motion state: "],
      ["正在停止管路维护泵送：","Stopping line-service pumping: "],
      ["物理端参考完成，但自动流程尚未启动：","Physical-end reference complete, but the automatic workflow has not started: "],
      ["。滑台已停于工作端。完成示教标定后开始流程。",". The stage is parked at the working end; start the workflow after completing teach calibration."],
      ["模式: ","Mode: "],
      ["用户退出示教标定","Operator exited teach calibration"],
      ["视觉错误","Vision error"],
      ["执行装卸、示教定位、终点预检、滴定和转场完整流程","Runs the complete workflow: load/unload, teach positioning, endpoint pre-check, titration and transfer"],
      ["操作者停止滴定","Operator stopped titration"],
      ["操作者停止","Operator stop"],
      ["软件全停：终止泵与滑台；不替代硬件急停","Software stop: terminates the pump and stage; it does not replace the hardware E-stop"],
      ["注意：软件全停终止泵与滑台并撤销参考，不替代硬件急停。","Note: software stop terminates the pump and stage and invalidates the reference; it does not replace a hardware emergency stop."],
      // 词汇补齐
      ["左端起","From the left end"],
      ["右端起","From the right end"],
      ["帧率","frame rate"],
      // 失联/故障提示（前后缀分片，故障原因经内层词条组合翻译）
      ["从未收到网页控制心跳","No web-control heartbeat has ever been received"],
      ["从未收到视觉帧","No vision frame has ever been received"],
      ["视觉帧超时 ","vision frame timed out for "],
      ["网页控制心跳超时 ","web-control heartbeat timed out for "],
      [", 已强制停泵",", pump force-stopped"],
      [", 单瓶滴定准备已中止",", single-bottle titration preparation aborted"],
      ["故障：","Fault: "],
      ["。泵与滑台已停止并锁定。请人工将托盘移到左/右物理端并重新确认参考以恢复。",". The pump and stage are stopped and locked. Manually move the tray to the left/right physical end and re-confirm the reference to recover."],
      ["滑台未保持停止锁定","The stage did not hold its stop lock"],
      ["物理端确认结果与配置不一致，请检查滑台节点和launch参数版本。","The physical-end confirmation result disagrees with the configuration; check the stage node and the launch-parameter version."],
      ["管路维护泵送已停止，水泵软件反馈为关闭。","Line-service pumping stopped; the pump software reports off."],
      ["标定结束，但记录保存失败：","Calibration finished, but saving the record failed: "],
      ["；瓶保留在托盘上，请排查后重新示教。","; the bottles remain on the tray — investigate, then re-teach."],
      ["标定进行中","Calibration in progress"],
      ["等待左端装瓶确认","awaiting left-end load confirmation"],
      ["等待右端装瓶确认","awaiting right-end load confirmation"]
    );
    // cleanedHtml renames coordinator display copy to actuator copy. Keep both
    // spellings available: ROS still publishes the original coordinator wording.
    function actuatorTerms(s){return s.replace(/协调器/g,'执行器').replace(/Coordinator/g,'Actuator').replace(/coordinator/g,'actuator');}
    BIG=BIG.concat(BIG.filter(function(p){return p[0].indexOf('协调器')>=0;}).map(function(p){return [actuatorTerms(p[0]),actuatorTerms(p[1])];}));
    BIG.push(["终点色像素", "Endpoint-color pixels"],["左端参考有效", "Left reference valid"],["右端参考有效", "Right reference valid"],["操作方式", "Operation"],["按住运行，松开即停", "Hold to run; release to stop"],["单次上限", "Per-hold Limit"],["最长 30 秒", "Maximum 30 s"],["点动中", "Jogging"],["点动对准后记录", "Jog to align, then record"],["瓶号顺序：", "Bottle order: "],["左端起：四瓶就位时首轮 4→3→2→1；之后两端交替卸装两瓶。", "Left start: with four bottles loaded, first pass 4→3→2→1; then replace pairs at alternate ends."],["右端起：四瓶就位时首轮 1→2→3→4；之后两端交替卸装两瓶。", "Right start: with four bottles loaded, first pass 1→2→3→4; then replace pairs at alternate ends."]);
    BIG.push(
      ["存在尚未结束的暂停流程", "A paused run is still pending"],
      ["拒绝连续出液测量: 当前滴定速度与指定值不一致", "Continuous flow measurement rejected: the titration duty differs from the requested setting"],
      ["拒绝连续出液测量: 时长须大于0且不超过600秒", "Continuous flow measurement rejected: duration must be greater than 0 and at most 600 seconds"],
      ["泵驱动尚不支持独立的600秒连续测量时限", "The pump driver does not support the independent 600-second continuous measurement limit"],
      ["连续测量不得从全停锁定或运行状态启动", "Continuous measurement cannot start while stopped and locked or while another operation is running"],
      ["连续测量期间滴定速度发生变化", "The titration duty changed during continuous measurement"],
      ["连续测量的滑台静止互锁失效", "The stationary-stage interlock failed during continuous measurement"]
    );
    BIG.push(
      ["等待控制状态更新后再选择起始端。", "Wait for fresh control status before selecting the start end."],
      ["请先连接控制器，再选择起始端。", "Connect the controller before selecting the start end."],
      ["流程或滑台运动进行中，暂不能切换起始端。", "The start end cannot be changed during a workflow or while the stage is moving."],
      ["按住向左", "Hold left"],
      ["按住向右", "Hold right"],
      ["示教速度", "Teach speed"],
      ["按住移动 · 松开停止", "Hold to move · release to stop"],
      ["向左", "Move left"],
      ["向右", "Move right"],
      ["向左运行中", "Moving left"],
      ["向右运行中", "Moving right"],
      ["移动中", "Moving"],
      ["对准后记录", "Align, then record"],
      ["面对设备的左端；当前实时画面的下方", "Left when facing the device; bottom of the current live view"],
      ["面对设备的右端；当前实时画面的上方", "Right when facing the device; top of the current live view"],
      ["左右以面对设备为准。手动移动会撤销参考；靠端后重新确认。针下示教使用独立调速滑条。", "Left/right are viewed from the front of the device. Manual motion clears the position reference; confirm it again at a physical end. Teaching has its own speed slider."],
      ["左右以面对设备为准，瓶号从左到右 1–4。按住移动、松开停止；到达本孔边界自动停止并提醒。", "Viewed from the front: bottles 1–4 run left to right. Hold to move; release to stop. The stage stops and alerts you at this slot's travel limit."],
      ["以面对设备时的左右为准。请确认托盘已可靠接触左侧共同端面 X=0。", "Left/right are viewed from the front of the device. Confirm that the tray is firmly against the left physical stop at X=0."],
      ["以面对设备时的左右为准。请确认托盘已可靠接触右侧共同端面 X=240。", "Left/right are viewed from the front of the device. Confirm that the tray is firmly against the right physical stop at X=240."],
      ["左右定义已更新，请刷新控制页；旧页面不能发送滑台操作。", "The left/right convention has changed. Reload the control page; the old page cannot send stage commands."],
      ["已请求停止示教移动，等待滑台停稳锁定。", "Teaching stop requested; waiting for the stage to stop and lock."],
      ["拒绝针头移动：滑台参考、位置或运动状态无效。", "Teach motion refused: the stage reference, position or motion state is invalid."],
      ["请先松开方向键并等待滑台停稳，再记录本孔。", "Release the direction button and wait for the stage to stop before recording this slot."],
      ["已到达本孔左侧允许移动边界，滑台已停止。", "The left travel limit for this slot has been reached; the stage has stopped."],
      ["已到达本孔右侧允许移动边界，滑台已停止。", "The right travel limit for this slot has been reached; the stage has stopped."]
    );
    var lang;try{lang=sessionStorage.getItem('ivts-lang')||'zh';}catch(_){lang='zh';}
    BIG.sort(function(a,b){return b[0].length-a[0].length;});
    EN2ZH.sort(function(a,b){return b[0].length-a[0].length;});
    // Compile one alternation regex per direction. A single left-to-right scan
    // with longest-first alternatives guarantees the longest entry wins at each
    // position and the scanner then advances PAST the matched region, so
    // overlapping entries can never steal each other's fragments (the bug that
    // produced "待Confirm Left"). Far faster than N sequential split/joins too.
    // Escape regex specials WITHOUT a regex literal or a whole-match replacement
    // token. Such a token would be re-interpreted as a replacement pattern by the
    // outer refinedHtml.replace(body-close-tag, HOLD_SCRIPT) and silently inject a
    // stray closing body tag into the script, breaking the whole page.
    // Char-by-char avoids that and also dodges template-literal backslash mangling.
    // BS is a literal backslash produced WITHOUT writing "\\" — because this whole
    // script lives inside a template literal, any "\\" here collapses to a single
    // "\" in the emitted HTML and breaks the string (the syntax error that silently
    // killed the entire i18n script). fromCharCode(92) sidesteps that entirely.
    // Only true alternation specials need escaping ("/" and "-" do not in a
    // RegExp built from a string), so they are omitted.
    var BS=String.fromCharCode(92);
    var RXSPECIAL='.*+?^\${}()|[]'+BS;
    function esc(s){var o='',i,c;for(i=0;i<s.length;i++){c=s.charAt(i);o+=(RXSPECIAL.indexOf(c)>=0?BS:'')+c;}return o;}
    function build(pairs){
      var m=Object.create(null),i;
      for(i=0;i<pairs.length;i++){if(!(pairs[i][0] in m))m[pairs[i][0]]=pairs[i][1];}
      var re=new RegExp(pairs.map(function(p){return esc(p[0]);}).join('|'),'g');
      return {re:re,map:m};
    }
    var EN=build(BIG),ZH=build(EN2ZH);
    // convFrom translates any string toward the CURRENT lang. It is safe to run
    // on already-translated text (idempotent): in en-mode it maps zh->en, so
    // English input finds no zh fragments and passes through unchanged; in
    // zh-mode it maps en->zh likewise. This two-way property lets us both
    // intercept fresh writes and re-walk the DOM on toggle without any per-node
    // bookkeeping.
    // Translate the PRISTINE original toward the current lang. Because callers pass
    // the pristine value (never an already-translated one), both directions are
    // lossless: a zh-origin node uses BIG (zh->en) in en-mode and passes through in
    // zh-mode; a natively-English header uses EN2ZH (en->zh) in zh-mode and passes
    // through in en-mode. No exhaustive reverse map required.
    // Whole-sentence templates for prose published by the backend over ROS topics
    // (coord-prompt-main / cal-prompt / cal-slot-guide). These strings never appear in
    // the markup and carry live numbers, so the fragment dictionary shredded them into
    // Chinglish ("请仅at L#2 hole [S1] 装入一只标定瓶"). Digits are captured and reused.
    // NOTE: every backslash below is DOUBLED because this whole script lives inside a
    // template literal -- a single \s collapses to s, and a single \/ emits a bare /
    // that terminates the regex literal and throws a SyntaxError for the entire script.
    var PATTERNS=[
      [/^已到达本孔左侧允许移动边界，滑台已停止。本孔示教范围为 X=([\\d.]+)–([\\d.]+) mm；可向另一侧调整。$/,
       'The left travel limit for this slot has been reached; the stage has stopped. Teaching range: X=$1–$2 mm. You can move in the opposite direction.'],
      [/^已到达本孔右侧允许移动边界，滑台已停止。本孔示教范围为 X=([\\d.]+)–([\\d.]+) mm；可向另一侧调整。$/,
       'The right travel limit for this slot has been reached; the stage has stopped. Teaching range: X=$1–$2 mm. You can move in the opposite direction.'],
      [/^(\\d)号瓶 · 名义 X=([\\d.]+) mm · (移动中|对准后记录) · 范围 ([\\d.]+)–([\\d.]+) mm$/,
       'Bottle $1 · nominal X=$2 mm · $3 · range $4–$5 mm'],
      [/^连续出液测量运行中；最长 ([\\d.]+) 秒，可随时停止。$/,
       'Continuous flow measurement is running; maximum $1 seconds. Stop at any time.'],
      [/^内部错误: 无效滑台模式 (.+)$/,"Internal error: invalid stage mode $1"],
      [/^单瓶滴定标定复检失败: (.+)$/,"Single-bottle calibration recheck failed: $1"],
      [/^手动滴定视觉错误: (.+)$/,"Manual titration vision error: $1"],
      [/^样品预检在 ([\\d.]+)s 内未完成终点状态与基线确认$/,"Sample pre-check did not confirm endpoint status and baseline within $1 s"],
      [/^水泵状态异常: (.+)$/,"Pump status fault: $1"],
      [/^水泵驱动故障: (.+)$/,"Pump driver fault: $1"],
      [/^滴定超过 ([\\d.]+)s 仍未检测到自然终点$/,"No endpoint was detected after $1 s of titration"],
      [/^直线滑台未完成运动: (.+)$/,"Stage motion did not complete: $1"],
      [/^直线滑台运动超过 ([\\d.]+)s 未完成$/,"Stage motion did not complete within $1 s"],
      [/^示教标定滑台运动失败: (.+)$/,"Teach-calibration stage motion failed: $1"],
      [/^维护按住续租超时 ([\\d.]+)s$/,"Service hold heartbeat timed out after $1 s"],
      [/^视觉终点检测错误: (.+)$/,"Vision endpoint detection error: $1"],
      [/^达到维护最长运行时间 ([\\d.]+)s$/,"Maximum service run time reached: $1 s"],
      [/^针头示教点动未完成: (.+)$/,"Needle teach jog did not complete: $1"],
      [/^(手动视觉预检|视觉预检|[A-Z_]+)错误: (.+)$/,"$1 error: $2"],
      [/^故障：(.+)。已发送泵与滑台停止命令，流程已锁定。确认设备停止后检查故障；恢复前重新确认左\\/右物理端参考。$/,"Fault: $1. Pump and stage stop commands sent; the run is locked. Confirm the equipment has stopped before inspection. Reconfirm the physical-end reference before recovery."],
      [/^滴定联锁失效: (.+)$/,'Titration interlock failed: $1'],
      [/^开泵前安全复检失败: (.+)$/,'Pre-pump safety check failed: $1'],
      [/^开泵前单瓶安全复检失败: (.+)$/,'Single-bottle pre-pump safety check failed: $1'],
      [/^水泵状态监督失效: (.+)$/,'Pump status monitoring failed: $1'],
      [/^第(\\d+)\\/(\\d+)孔 (.+?) 人工示教：点动滑台，使瓶底圆心对准十字丝，核对瓶口位于针头正下方后记录本孔位置。$/,
       'Slot $1/$2 · $3. Align the bottle bottom with the crosshair, check the mouth is under the needle, then record.'],
      [/^【步骤 ([35])\\/6：逐孔示教】第(\\d)\\/4孔 (\\d)号瓶：点动滑台，使瓶底圆心对准十字丝，核对瓶口位于针头正下方后记录本孔位置。$/,
       'Step $1/6 · Slot $2/4 · Bottle $3. Align the bottle bottom with the crosshair, check the mouth is under the needle, then record.'],
      [/^第(\\d)\\/4孔 (\\d)号瓶：点动滑台，使瓶底圆心对准十字丝，核对瓶口位于针头正下方后记录本孔位置。$/,
       'Slot $1/4 · Bottle $2. Align the bottle bottom with the crosshair, check the mouth is under the needle, then record.'],
      [/^请确认(\\d)号瓶瓶底圆心对准十字丝、瓶口位于针头正下方；滑台已停止且双手离开。$/,
       'Confirm bottle $1: bottom centered on the crosshair, mouth under the needle, stage stopped and hands clear.'],
      [/^(\\d)号瓶 · 名义 X=([\\d.]+) mm · (点动中|点动对准后记录)$/,
       'Bottle $1 · nominal X=$2 mm · $3'],
      // ── 后端参数化提示语（数字/端别/孔位由捕获组带入，端别与号瓶经下方后处理转写）──
      [/^协调器状态 (\\S+) 不允许启动$/,'The coordinator state $1 does not allow starting'],
      [/^协调器状态 (\\S+) 不允许开始单瓶视觉滴定$/,'The coordinator state $1 does not allow starting single-bottle visual titration'],
      [/^协调器状态 (\\S+) 不允许开始标定$/,'The coordinator state $1 does not allow starting calibration'],
      [/^协调器状态 (\\S+) 不允许管路维护$/,'The coordinator state $1 does not allow line service'],
      [/^已确认(LEFT|RIGHT)端，但当前选择(LEFT|RIGHT)端$/,'The $1 end is confirmed, but the current selection is $2'],
      [/^拒绝启动: 已确认(LEFT|RIGHT)工作端，但当前选择(LEFT|RIGHT)。$/,'Start refused: the $1 working end is confirmed, but the current selection is $2.'],
      [/^协调器坐标 ([\\d.]+)mm 与滑台坐标 ([\\d.]+)mm 不一致$/,'The coordinator coordinate $1 mm disagrees with the stage coordinate $2 mm'],
      [/^滑台状态已超时 ([\\d.]+)s$/,'Stage status timed out $1 s ago'],
      [/^摄像头心跳超时 ([\\d.]+)s$/,'Camera heartbeat timed out $1 s ago'],
      [/^摄像头未就绪：(.+)$/,'Camera not ready: $1'],
      [/^摄像头实际分辨率为 (\\d+)×(\\d+)，要求 1280×720$/,'Camera actual resolution is $1×$2; 1280×720 is required'],
      [/^摄像头捕获\\/解码实测 ([\\d.]+) FPS，视觉操作要求至少 ([\\d.]+) FPS$/,'Camera capture/decode measured $1 FPS; visual operation requires at least $2 FPS'],
      [/^视觉分析分辨率为 (\\d+)×(\\d+)，要求 1280×720$/,'Vision analysis resolution is $1×$2; 1280×720 is required'],
      [/^水泵驱动未就绪: (.+)$/,'The pump driver is not ready: $1'],
      [/^拒绝网页命令 (.+): 控制会话无效或已超时。$/,'Web command $1 refused: the control session is invalid or has timed out.'],
      [/^滑台正在移动到(.+?)标定位置 X=([\\d.]+)mm（第(\\d+)\\/(\\d+)孔），请勿触碰设备。$/,'The stage is moving $1 to its calibration position X=$2 mm (slot $3/$4); do not touch the equipment.'],
      [/^已记录(.+?)针下位置 X=([\\d.]+)mm（相对名义孔位偏移 ([+\\-\\d.]+)mm，(\\d+)\\/(\\d+)孔完成）。$/,'Recorded the under-needle position of $1 at X=$2 mm (offset $3 mm from the nominal slot; $4/$5 slots done).'],
      [/^前两孔示教完成，滑台正在移动到(.+?)工作端 X=([\\d.]+)mm 进行第二次装瓶，请勿触碰设备。$/,'The first two slots are taught; the stage is moving to the $1 working end X=$2 mm for the second load; do not touch the equipment.'],
      [/^正在返回标定起始端 X=([\\d.]+)mm，请勿触碰设备。$/,'Returning to the calibration start end X=$1 mm; do not touch the equipment.'],
      [/^正在从(.+?)物理端向内安全移动到工作端 X=([\\d.]+)mm。$/,'Moving inward from the $1 physical end to the working end X=$2 mm.'],
      [/^点动完成，当前位置 X=([\\d.]+)mm；可继续微调、停止锁定，或确认针下位置。$/,'Jog complete; current position X=$1 mm. You may keep fine-tuning, stop to lock, or confirm the under-needle position.'],
      [/^已到(.+?)工作端 X=([\\d.]+)mm，开始单瓶滴定预检。$/,'Reached the $1 working end X=$2 mm; starting single-bottle titration pre-check.'],
      [/^物理端参考完成，已到(.+?)工作端X=([\\d.]+)mm；自动进入本端流程。$/,'Physical-end reference complete; reached the $1 working end X=$2 mm and entering this end\u2019s workflow automatically.'],
      [/^物理端参考和离端运动完成：已到(.+?)工作端X=([\\d.]+)mm，可开始新循环。$/,'Physical-end reference and back-off motion complete: reached the $1 working end X=$2 mm; a new cycle may begin.'],
      [/^物理端确认失败: (.+)$/,'Physical-end confirmation failed: $1'],
      [/^按示教标定定位到(.+?)：当前X0=([\\d.]+)mm → 目标X0=([\\d.]+)mm；到位后进入样品预检。$/,'Positioning by the teach calibration to $1: current X0=$2 mm → target X0=$3 mm; on arrival, entering sample pre-check.'],
      [/^按固定孔距定位到(.+?)：当前X0=([\\d.]+)mm → 目标X0=([\\d.]+)mm；到位后进入样品预检。$/,'Positioning by the fixed slot pitch to $1: current X0=$2 mm → target X0=$3 mm; on arrival, entering sample pre-check.'],
      [/^(.+?)已反应完成, 跳过滴定。$/,'$1 has already reacted; titration skipped.'],
      [/^(.+?)滴定结束, 静置 ([\\d.]+) 秒后复检终点。$/,'$1 titration finished; settling $2 s then rechecking the endpoint.'],
      [/^(.+?)滴定结束, 30秒后处理。$/,'$1 titration finished; processing after 30 s.'],
      [/^示教标定 (\\d\\/6)：托盘位于(.+?)。请装入 (.+?)，双手离开后确认“本端两瓶已装好”。随后将 (.+?) 依次移至针下示教。$/,'Teach calibration $1: the tray is at the $2. Load $3, then confirm \u201CBoth Bottles Loaded\u201D once hands are clear. The slots $4 will then be moved under the needle for teaching.'],
      [/^第(\\d+)\\/(\\d+)孔 (.+?) 人工示教：对照针头与瓶口点动，使瓶口中心对准针头正下方后确认“记住针下位置”。$/,'Slot $1/$2, $3 — manual teach: jog while comparing the needle and the bottle mouth until the mouth centre is directly under the needle, then confirm \u201CRemember the under-needle position\u201D.'],
      [/^管路预充运行中；松开即停，最长 ([\\d.]+) 秒。$/,'Line priming running; release to stop, up to $1 s.'],
      [/^管路冲洗运行中；松开即停，最长 ([\\d.]+) 秒。$/,'Line flushing running; release to stop, up to $1 s.'],
      [/^滴定流量出水运行中；松开即停，最长 ([\\d.]+) 秒。$/,'Titration-rate dispensing running; release to stop, up to $1 s.'],
      [/^滴定流量速度已设为占空比 ([\\d.]+)%，泵驱动将持久化保存；下次开泵生效。$/,'Titration flow set to $1% pump duty; the pump driver persists it and it takes effect at the next pump start.'],
      [/^正反转速度已设为占空比 ([\\d.]+)%，泵驱动将持久化保存；下次开泵生效。$/,'Forward\u002Freverse speed set to $1% pump duty; the pump driver persists it and it takes effect at the next pump start.'],
      [/^正转速度已设为占空比 ([\\d.]+)%，泵驱动将持久化保存；下次开泵生效。$/,'Forward speed set to $1% pump duty; the pump driver persists it and it takes effect at the next pump start.'],
      [/^泵正转送液运行中；松开即停，最长 ([\\d.]+) 秒。$/,'Pump forward dispensing; release to stop, up to $1 s.'],
      [/^泵反转回收运行中；松开即停，最长 ([\\d.]+) 秒。$/,'Pump reverse recovery; release to stop, up to $1 s.'],
      [/^针头示教点动 ([\\d.]+) mm；可停止，当前短脉冲完成后锁定。$/,'Needle teach jog $1 mm; you may stop — the stage locks after the current short pulse.'],
      [/^拒绝针头点动：将超出名义孔位±([\\d.]+)mm示教范围或物理端保护区。$/,'Needle jog refused: it would exceed the ±$1 mm teach range around the nominal slot or enter the physical-end guard zone.'],
      [/^(左端|右端): 请手动装上两只新瓶到本端装卸区孔位 (.+?)，双手离开后确认装瓶。随后向(左端|右端)扫描滴定该对。$/,'At the $1: manually load two fresh bottles into this end\u2019s load/unload slots $2; once hands are clear, confirm loading. It then sweeps toward the $3 to titrate the pair.'],
      [/^标定记录(\\d)号瓶坐标超出名义孔位±15mm示教范围$/,
       'Calibration record: bottle $1 coordinate exceeds the ±15 mm teach range around its nominal slot'],
      [/^滑台正在复位至(左端|右端)工作位 X=([\\d.]+)mm，请勿触碰设备。$/,
       'The stage is resetting to the $1 working position X=$2 mm; do not touch the equipment.'],
      [/^滑台已复位至(左端|右端)工作位 X=([\\d.]+)mm；参考保持有效。$/,
       'The stage has been reset to the $1 working position X=$2 mm; the reference remains valid.'],
      [/^滑台已位于(左端|右端)工作位 X=([\\d.]+)mm；参考保持有效。$/,
       'The stage is already at the $1 working position X=$2 mm; the reference remains valid.'],
      [/^示教标定 ([24])\\/6：托盘位于(左端|右端)。请装入 (\\d)号瓶、(\\d)号瓶，双手离开后确认[“"]本端两瓶已装好[”"]。随后将 .*? 依次移至针下示教。$/,
       'Teach calibration $1/6: the tray is at the $2. Load bottles $3 and $4, then confirm "Both Bottles Loaded" once hands are clear. The stage will then bring each slot under the needle for teaching.'],
      [/^示教标定 ([24])\\/6：托盘位于(左端|右端)。请装入 (\\d)号瓶、(\\d)号瓶，双手离开后确认[“"]本端两瓶已装好[”"]。$/,
       'Teach calibration $1/6: the tray is at the $2. Load bottles $3 and $4, then confirm "Both Bottles Loaded" once hands are clear.'],
      [/^第(\\d)\\/4孔 (\\d)号瓶 人工示教：对照针头与瓶口点动，使瓶口中心对准针头正下方后确认[“"]记住针下位置[”"]。$/,
       'Slot $1/4, bottle $2 teach: jog while comparing the needle and bottle mouth until the mouth centre is aligned under the needle, then confirm "Remember needle position".'],
      [/^第(\\d)\\/4孔 (\\d)号瓶：对照十字丝与瓶底圆心点动，使瓶底圆心对准此框后确认[“"]记住本孔针下位置[”"]。$/,
       'Slot $1/4, bottle $2: jog the bottle-bottom centre onto the crosshair, then confirm "Remember this slot\\u2019s needle position".'],
      [/^第(\\d)\\/4孔 (\\d)号瓶：对照针头与瓶口点动，使瓶口中心对准针头正下方后确认[“"]记住本孔针下位置[”"]。$/,
       'Slot $1/4, bottle $2: jog while comparing the needle and bottle mouth until the mouth centre is aligned under the needle, then confirm "Remember this slot\\u2019s needle position".'],
      [/^已确认(左端|右端)物理端 X=([\\d.]+) mm。坐标已锁定；标定与滴定按示教坐标定位。$/,
       '$1 physical end confirmed at X=$2 mm. Coordinates are locked. Calibration and titration use taught coordinates.'],
      [/^请将托盘接触(左端|右端)共同端面；确认后记录 X=([\\d.]+) mm 并锁定坐标基准。$/,
       'Contact the tray to the $1 common end face; confirmation records X=$2 mm and locks the coordinate datum.'],
      [/^自(左端|右端)当前进度恢复；参考保持有效。$/,
       'Resuming from the $1 current progress; the reference remains valid.'],
      [/^待机：已选择从(左端|右端)启动。须先确认同侧物理端以锁定坐标基准。$/,
       'Standby: start from the $1 is selected. Confirm the same-side physical end first to lock the coordinate datum.'],
      [/^流程进行中，启动端保持为(左端|右端)。跨端运动不要求重新确认参考。$/,
       'A run is in progress; the start end remains the $1. Cross-end motion does not require re-confirming the reference.'],
      [/^(左端|右端)：?[:：]?\\s*请手动装上两只新瓶到本端装卸区孔位 (\\d)号瓶、(\\d)号瓶，双手离开后确认装瓶。随后向(左端|右端)扫描滴定该对。$/,
       '$1: load two fresh bottles into this end\\u2019s slots (bottles $2 and $3), then confirm loading once hands are clear. The stage then sweeps toward the $4, titrating this pair.'],
      [/^(左端|右端)：?[:：]?\\s*请手动装上两只新瓶到本端装卸区 (\\d)号瓶、(\\d)号瓶，双手离开后确认装瓶。随后向对端扫描滴定该对。$/,
       '$1: load two fresh bottles into this end\\u2019s slots ($2 and $3), then confirm loading once hands are clear. The stage then sweeps toward the opposite end, titrating this pair.'],
      [/^(左端|右端)：?[:：]?\\s*请手动卸下本端装卸区孔位 (\\d)号瓶、(\\d)号瓶 的两只已完成瓶，双手离开后确认卸瓶。$/,
       '$1: unload the two finished bottles ($2 and $3) from this end\\u2019s loading slots, then confirm unloading once hands are clear.'],
      [/^(左端|右端)：?[:：]?\\s*请手动卸下本端装卸区 (\\d)号瓶、(\\d)号瓶（已完成滴定），双手离开后确认卸瓶。$/,
       '$1: unload bottles $2 and $3 (titration complete) from this end\\u2019s loading slots, then confirm unloading once hands are clear.'],
      [/^四孔示教标定完成并已保存启用：(.+)。四瓶保留于托盘，可于运行页开始顺序滴定。$/,
       'Four-slot teach calibration saved and enabled: $1. The four bottles remain on the tray; sequential titration may start on the run page.'],
      [/^【步骤 ([24])\\/6：(?:本端|对端)装瓶】托盘位于(左端|右端)。请装入 (\\d)号瓶、(\\d)号瓶，双手离开后确认[“"]本端两瓶已装好[”"]。$/,
       'Step $1/6 · Load at this end: the tray is at the $2. Load bottles $3 and $4, then confirm "Both Bottles Loaded" once hands are clear.'],
      [/^【步骤 ([35])\\/6：逐孔示教】第(\\d)\\/4孔 (\\d)号瓶：对照针头与瓶口点动，使瓶口中心对准针头正下方后确认[“"]记住本孔针下位置[”"]。$/,
       'Step $1/6 · Slot-by-slot teach: slot $2/4, bottle $3. Jog while comparing the needle and bottle mouth until the mouth centre is aligned under the needle, then confirm "Remember this slot\\u2019s needle position".'],
      [/^(\\d)号瓶已到针下，等待 ([\\d.]+)s 画面稳定后确认终点与滴定前基线。$/,
       'Bottle $1 is under the needle; waiting $2 s for the image to settle before confirming endpoint status and the pre-titration baseline.'],
      [/^(\\d)号瓶预检见到底色已呈碘色，按已到终点跳过滴定。$/,
       'Bottle $1 pre-check found iodine colour already present; skipping titration as already at endpoint.'],
      [/^(\\d)号瓶静置结束，正在复检终点颜色；仍为淡黄则进入下一瓶，回褪则补滴。$/,
       'Bottle $1 settle complete; rechecking endpoint colour. Persistent pale yellow → next bottle; fade → top-up titration.'],
      [/^(\\d)号瓶静置复检确认已到终点，进入下一瓶。$/,
       'Bottle $1 settle recheck confirmed the endpoint; advancing to the next bottle.'],
      [/^(\\d)号瓶已达本瓶最大补滴次数 ([\\d.]+)，仍未确认终点，进入下一瓶。$/,
       'Bottle $1 reached the maximum top-up count $2 without a confirmed endpoint; advancing to the next bottle.'],
      [/^(\\d)号瓶静置复检未到终点，开始第 ([\\d.]+) 次补滴。$/,
       'Bottle $1 settle recheck did not confirm the endpoint; starting top-up titration #$2.'],
      [/^(\\d)号瓶滴定结束, 静置 ([\\d.]+) 秒后复检终点。$/,
       'Bottle $1 titration finished; settling $2 s then rechecking the endpoint.'],
      [/^手动滴定结束, ([\\d.]+)秒后解锁。$/,
       'Manual titration finished; unlocking after $1 s.'],
      [/^静置时间已设为 ([\\d.]+) 秒。$/,
       'Settle time set to $1 s.'],
      [/^拒绝设置静置时间: 须在 ([\\d.]+) 到 ([\\d.]+) 秒之间$/,
       'Settle time refused: must be between $1 and $2 s'],
      [/^故障：(.+)。泵与滑台已停止并锁定。请人工将托盘移到左\\/右物理端并重新确认参考以恢复。$/,
       'Fault: $1. Stop commands sent; the run is locked. Confirm the equipment has stopped before inspection, then re-establish the physical-end reference.'],
      [/^(左端|右端): 仅于端部装卸区装入 (.+?)；完成后向(左端|右端)扫描滴定 (.+?)。$/,
       'At the $1: load $2 at the end load/unload zone; then sweep toward the $3, titrating $4.'],
      [/^(左端|右端): 仅于端部卸下装卸区孔位 (.+?)（已完成滴定）。$/,
       'At the $1: unload $2 (titration complete) at the end load/unload zone.'],
      [/^禁止装瓶: (.+)$/,
       'Loading refused: $1'],
      [/^禁止卸瓶: (.+)$/,
       'Unloading refused: $1'],
      [/^装卸动作超过 ([\\d.]+)s 未完成$/,
       'Load/unload action exceeded $1 s without completing'],
      [/^输入终点静置秒数（([\\d.]+)–([\\d.]+)）$/,
       'Enter endpoint settle seconds ($1–$2)'],
      [/^静置时间须在 ([\\d.]+) 到 ([\\d.]+) 秒之间$/,
       'Settle time must be between $1 and $2 s'],
      [/^按(示教标定|固定孔距)定位到(\\d)号瓶：当前X0=([\\d.]+)mm → 目标X0=([\\d.]+)mm；到位后进入样品预检。$/,
       'Positioning to bottle $2 by $1: current X0=$3 mm → target X0=$4 mm; inspection starts on arrival.'],
      [/^人工卸瓶确认完成，请继续装入本端装卸区 (\\d)号瓶、(\\d)号瓶 两只新瓶。$/,
       'Unload confirmed. Load two fresh bottles into slots $1 and $2 at this end.'],
      [/^(左端|右端)装瓶确认完成，开始向(左端|右端)扫描滴定 (\\d)号瓶、(\\d)号瓶。$/,
       '$1 load confirmed; sweeping toward the $2, titrating bottles $3 and $4.'],
      [/^针头示教点动 ([+\\-][\\d.]+) mm；可停止，当前短脉冲完成后锁定。$/,
       'Needle teach jog $1 mm; stop is available, and the stage locks after the current short pulse.'],
      [/^管路(预充|冲洗)运行中；松开即停，最长 (\\d+) 秒。$/,
       'Line $1 in progress; release to stop. Maximum $2 s.'],
      [/^标定进行中 · .+ · 等待(左端|右端)装瓶确认 · 已示教 (\\d)\\/(\\d)$/,
       'Calibration in progress · awaiting $1 load confirmation · taught $2/$3'],
      [/^标定进行中 · .+ · 第(\\d)\\/(\\d)孔（(\\d)号瓶） · 已示教 (\\d)\\/(\\d)$/,
       'Calibration in progress · slot $1/$2 (bottle $3) · taught $4/$5'],
      [/^视觉故障：(.+)$/,
       'Vision fault: $1'],
      [/^(终点颜色已确认|终点未确认) · (基线就绪|基线未就绪) · 深色像素 (\\d+)$/,
       '$1 · $2 · dark pixels $3'],
      [/^(左端|右端)起 · 示教顺序 (.+) · 已示教 (\\d)\\/(\\d) 孔 · 当前目标 X=([\\d.]+) mm$/,
       'From the $1 · teach order $2 · taught $3/$4 slots · current target X=$5 mm'],
      [/^(左端|右端)起 · 示教顺序 (.+) · 已示教 (\\d)\\/(\\d) 孔$/,
       'From the $1 · teach order $2 · taught $3/$4 slots'],
      [/^X=([\\d.]+) mm · 示教$/,
       'X=$1 mm · taught'],
      [/^X=([\\d.]+) mm · 名义$/,
       'X=$1 mm · nominal'],
      [/^自动流程锁定 · (\\d+)项待处理$/,
       'Run blocked · Pending checks: $1'],
      [/^泵不可用 · (.+)$/,
       'Pump unavailable · $1'],
      [/^预充运行中 · 会话 (.+) · 松开即停$/,
       'Priming · session $1 · release to stop'],
      [/^冲洗运行中 · 会话 (.+) · 松开即停$/,
       'Flushing · session $1 · release to stop'],
      [/^标定锁定 · (\\d+)项待处理$/,
       'Calibration blocked · Pending checks: $1'],
      [/^(\\d)号瓶 · 第(\\d)\\/(\\d)孔$/,
       'Bottle $1 · slot $2/$3'],
      [/^(\\d)号瓶 名义 X=([\\d.]+) mm · 当前 X=([\\d.]+) mm · 短脉冲运动中 \\| 已记录：(.+)$/,
       'Bottle $1 · nominal X=$2 mm · current X=$3 mm · short-pulse motion | recorded: $4'],
      [/^(\\d)号瓶 名义 X=([\\d.]+) mm · 当前 X=([\\d.]+) mm · 短脉冲运动中$/,
       'Bottle $1 · nominal X=$2 mm · current X=$3 mm · short-pulse motion'],
      [/^(\\d)号瓶 名义 X=([\\d.]+) mm · 当前 X=([\\d.]+) mm · 等待人工点动到针头正下方 \\| 已记录：(.+)$/,
       'Bottle $1 · nominal X=$2 mm · current X=$3 mm · awaiting manual jog under the needle | recorded: $4'],
      [/^(\\d)号瓶 名义 X=([\\d.]+) mm · 当前 X=([\\d.]+) mm · 等待人工点动到针头正下方$/,
       'Bottle $1 · nominal X=$2 mm · current X=$3 mm · awaiting manual jog under the needle'],
      [/^参考侧 (.+)$/,
       'Reference side $1'],
      [/^驱动 X (.+)$/,
       'Driver X $1'],
      [/^协调器 X (.+)$/,
       'Coordinator X $1'],
      [/^参考代次 (.+)$/,
       'Reference generation $1'],
      [/^滑台状态 (.+)$/,
       'Stage status $1'],
      [/^格式 (.+)$/,
       'Format $1'],
      [/^捕获 (.+)$/,
       'Capture $1'],
      [/^分析 (.+)$/,
       'Analysis $1'],
      [/^心跳 (.+)$/,
       'Heartbeat $1'],
      [/^请确认(左侧|右侧)共同端面 X=(0|240)。$/,
       'Confirm reliable contact with the $1 common end face X=$2.'],
      [/^记录(.+)瓶口中心已对准针头正下方，滑台已停止且无人接触设备。$/,
       'Confirm that the $1 bottle-mouth centre is aligned under the needle, the stage is stopped, and no personnel are in contact with the equipment.'],
      [/^记录(\\d)号瓶针下位置（第(\\d)\\/(\\d)孔）$/,
       'Record bottle $1 under-needle position (slot $2/$3)'],
      [/^请确认(\\d)号瓶瓶口中心已对准针头正下方，滑台已停止且无人接触设备。$/,
       'Confirm that bottle $1 mouth centre is aligned under the needle, the stage is stopped, and no personnel are in contact with the equipment.'],
      [/^请确认(\\d)号瓶瓶底圆心已对准针头正下方，滑台已停止且无人接触设备。$/,
       'Confirm that bottle $1 bottom centre is aligned under the needle, the stage is stopped, and no personnel are in contact with the equipment.'],
      [/^【步骤 ([24])\\/6：(?:本端|对端)装瓶】托盘已停在(最左端|最右端)，请在本端装卸区装入 (\\d)号瓶、(\\d)号瓶。确认双手离开区域后，点击下方【本端两瓶已装好】。$/,
       'Step $1/6 · Load at this end: the tray is parked at the $2, place bottles $3 and $4 in this end\\u2019s loading slots. Once both hands are clear, click "Both Bottles Loaded" below.'],
      [/^【步骤 4\\/6：对端装瓶】前两孔已记录，滑台正在移动到对端工作位进行第二次装瓶，请勿触碰设备。$/,
       'Step 4/6 · Load at far end: the first two slots are recorded; the stage is moving to the far working end for the second load. Do not touch the equipment.'],
      [/^【步骤 ([35])\\/6：逐孔示教】滑台正在把 (\\d)号瓶 移动到针下（第(\\d)\\/4孔），请勿触碰设备。$/,
       'Step $1/6 · Slot-by-slot teach: the stage is moving bottle $2 under the needle (slot $3/4). Do not touch the equipment.'],
      [/^【步骤 ([35])\\/6：逐孔示教】第(\\d)\\/4孔 (\\d)号瓶：对照针头与瓶口，使用点动使瓶口中心准确位于针头正下方，然后点击下方【记住本孔针下位置】。$/,
       'Step $1/6 · Slot-by-slot teach: slot $2/4, bottle $3. Compare needle and mouth, jog until the bottle mouth sits exactly under the needle, then click "Remember this slot\\u2019s needle position" below.'],
      [/^【步骤 6\\/6：返回起点】四孔已全部记录，滑台正在返回起点；到达后立即保存并启用，四瓶保留在托盘上。$/,
       'Step 6/6 · Returning to start: all four slots are recorded; the stage is returning to the start end. On arrival the record is saved and enabled, and the four bottles stay on the tray.'],
      [/^示教标定 ([24])\\/6：托盘已在(最左端|最右端)，请在本端装卸区装入 (\\d)号瓶、(\\d)号瓶，双手离开后点击[“"]本端两瓶已装好[”"]。(?:确认后滑台将依次把 .*?移到针下由您对准记录。)?$/,
       'Teach calibration $1/6: the tray is at the $2. Load bottles $3 and $4 into this end\\u2019s loading slots, then click "Both Bottles Loaded" once hands are clear; the stage will bring each slot under the needle for you to align and record.'],
      [/^第(\\d)\\/4孔 (\\d)号瓶 人工示教：对照针头与瓶口，使用左右点动把瓶口中心精确移到针头正下方；普通停止仅停止后续短脉冲并保留参考，确认无误后点击[“"]记住针下位置[”"]。$/,
       'Slot $1/4 · bottle $2 manual teach: compare needle and bottle mouth, jog left/right until the mouth centre sits exactly under the needle; a normal stop only cancels further pulses and keeps the reference. When satisfied click "Remember needle position".'],
      [/^已记录(\\d)号瓶针下位置 X=([\\d.]+)mm（相对名义孔位偏移 ([+\\-][\\d.]+)mm，(\\d)\\/4孔完成）。$/,
       'Recorded bottle $1 needle position X=$2 mm (offset $3 mm from nominal, $4/4 slots done).'],
      [/^滑台正在移动到(\\d)号瓶标定位置 X=([\\d.]+)mm（第(\\d)\\/4孔），请勿触碰设备。$/,
       'Stage moving to bottle $1 teach position X=$2 mm (slot $3/4). Do not touch the equipment.'],
      [/^前两孔示教完成，滑台正在移动到(左端|右端)工作端 X=([\\d.]+)mm 进行第二次装瓶，请勿触碰设备。$/,
       'First pair taught; the stage is moving to the $1 working end X=$2 mm for the second load. Do not touch the equipment.'],
      [/^四孔示教标定完成并已保存启用：(.+)。四只瓶保留在托盘上，返回运行页点击[“"]开始流程[”"]即可直接顺序滴定。$/,
       'Four-slot teach calibration saved and enabled: $1. All four bottles stay on the tray; back on the run page, click "Start" to titrate them in order right away.'],
      [/^(左端|右端)：?[:：]?\\s*请手动装上两只新瓶到本端装卸区孔位 (\\d)号瓶、(\\d)号瓶，双手离开后点击下方确认按钮；确认后将向(左端|右端|对端)扫描滴定这两瓶。$/,
       '$1: manually load two fresh bottles into this end\\u2019s slots (bottles $2 and $3), then click the confirm button once hands are clear; after confirmation the stage sweeps toward the $4 titrating this pair.'],
      [/^(左端|右端)：?[:：]?\\s*请手动卸下本端装卸区(?:孔位)? ?(\\d)号瓶、(\\d)号瓶(?:（已完成滴定）|\\s*的两只已完成瓶)，双手离开后点击下方确认按钮。$/,
       '$1: manually remove the two finished bottles ($2 and $3) from this end\\u2019s loading slots, then click the confirm button once hands are clear.'],
      [/^人工卸瓶确认完成, 请继续装上本端装卸区 (\\d)号瓶、(\\d)号瓶 两只新瓶。$/,
       'Unload confirmed. Now load two fresh bottles into slots $1 and $2 at this end.'],
      [/^(左端|右端)装瓶确认完成, 开始向(左端|右端)扫描滴定 (\\d)号瓶、(\\d)号瓶。$/,
       '$1 load confirmed; sweeping toward the $2 titrating bottles $3 and $4.'],
      [/^继续本次流程：从(左端|右端)当前进度恢复，物理端参考保持有效。$/,
       'Resuming this run from the $1 current progress; the physical-end reference stays valid.'],
      [/^流程进行中，启动端保持为(左端|右端)。滑台移动到对端不会要求重新确认物理端参考。$/,
       'A run is in progress; the start end stays $1. Moving the stage to the other end does not require re-confirming the physical-end reference.'],
      [/^已暂停本次流程，泵已停止，物理端参考仍然有效。滑台移动到对端不会要求重新确认物理端。点击[“"]继续本次流程[”"]从当前工作端继续；软件全停才会使参考失效。$/,
       'Run paused; the pump is off and the physical-end reference stays valid. Moving to the other end does not require re-confirming the reference. Click Resume this run to continue from the current working end; only Software Stop invalidates the reference.'],
      [/^已暂停本次流程，泵已停止，物理端参考仍然有效。点击[“"]继续本次流程[”"]从当前工作端继续；软件全停才会使参考失效。$/,
       'Run paused; the pump is off and the physical-end reference stays valid. Click Resume this run to continue from the current working end; only Software Stop invalidates the reference.'],
      [/^标定后四瓶已就位：从(左端|右端)开始首轮全瓶扫描滴定，顺序 (.+)。$/,
       'All four bottles are in place from calibration: starting the first full sweep from the $1, order $2.'],
      [/^按(示教标定|固定孔距)定位到(\\d)号瓶: 当前X0=([\\d.]+)mm → 目标X0=([\\d.]+)mm；到位后直接进入样品预检。$/,
       'Positioning to bottle $2 by $1: current X0=$3 mm → target X0=$4 mm; inspection starts on arrival.'],
      [/^(\\d)号瓶已到针下, 等待 ([\\d.]+)s 让画面稳定后确认终点颜色状态和滴定前基线。瓶子为透明，是否有样品由装瓶确认保证。$/,
       'Bottle $1 is under the needle; waiting $2 s for the image to settle before checking endpoint colour and the pre-titration baseline. Bottles are transparent — presence is guaranteed by the load confirmation.'],
      [/^(\\d)号瓶未达到终点颜色且基线就绪, 开始自动滴定。$/,
       'Bottle $1 has not reached the endpoint colour and the baseline is ready; starting automatic titration.'],
      [/^(\\d)号瓶滴定结束, 静置 ([\\d.]+) 秒后复检终点。$/,
       'Bottle $1 titration finished; settling $2 s then rechecking the endpoint.'],
      [/^(\\d)号瓶滴定结束, 30秒后处理。$/,
       'Bottle $1 titration finished; post-processing in 30 s.'],
      [/^本轮扫描滴定完成，滑台移动到(左端|右端)工作端 X=([\\d.]+)mm；到达后在该端交接 (\\d)号瓶、(\\d)号瓶。$/,
       'This sweep is complete; the stage is moving to the $1 working end X=$2 mm. On arrival, hand over bottles $3 and $4 at that end.'],
      // Task 2: the abort/hold spine prompt (image-105) was backend-composed prose
      // absent from the markup, so en-mode only translated stray fragments. Match
      // the whole sentence; the side marker is mapped after the fact.
      [/^已中止并保持锁定[；;]\\s*滑?台?参考已失效[；;]\\s*请将托盘移到标记的\\s*(左|右)?\\s*物理端并重新确认。?$/,
       'Aborted and held locked; the stage reference is invalid. Move the tray to the marked $1 physical end and re-confirm.'],
      [/^已中止锁定[，,]\\s*参考失效。?$/,
       'Aborted and locked; the reference is invalid.']
    ];
    PATTERNS=PATTERNS.concat(PATTERNS.filter(function(p){return p[0].source.indexOf('协调器')>=0;}).map(function(p){return [new RegExp(actuatorTerms(p[0].source)),actuatorTerms(p[1])];}));
    function applyPatterns(src){
      var key=src.trim();
      for(var i=0;i<PATTERNS.length;i++){
        var p=PATTERNS[i],match=key.match(p[0]);
        if(match){
          // Captures can contain a complete Chinese status or fault message.
          // Translate each capture before inserting it into the English sentence.
          var out=p[1].replace(new RegExp(esc('$')+'([0-9]+)','g'),function(token,n){
            return Number(n)<match.length?convFrom(match[Number(n)]||''):token;
          });
          out=out.replace(/^左-end/,'Left-end').replace(/^右-end/,'Right-end');
          out=out.replace(/最左端/g,'far left end').replace(/最右端/g,'far right end');
          out=out.replace(/左端/g,'left end').replace(/右端/g,'right end');
          out=out.replace(/(\\d)号瓶/g,'bottle $1');
          out=out.replace(/终点颜色已确认/g,'Endpoint colour confirmed').replace(/终点未确认/g,'Endpoint not confirmed');
          out=out.replace(/基线就绪/g,'Baseline ready').replace(/基线未就绪/g,'Baseline not ready');
          out=out.replace(/示教标定/g,'teach calibration').replace(/固定孔距/g,'fixed pitch');
          out=out.replace(/预充/g,'prime').replace(/冲洗/g,'flush');
          out=out.replace(/左/g,'left').replace(/右/g,'right').replace(/marked\\s+physical/,'marked physical');
          return out;
        }
      }
      return null;
    }
    var CJK=/[一-鿿]/;
    function sweepEn(s){
      if(!s)return s;
      var reviewed=EXACT[String(s).trim()];if(reviewed&&reviewed.en)return reviewed.en;
      var p=applyPatterns(s);
      if(p!=null)return p;
      var out=s.replace(EN.re,function(k){var v=EN.map[k];return v==null?k:v;});
      out=out.replace(/(\\d)号瓶/g,'bottle $1');
      out=out.replace(/深色像素\\s*(\\d+)/g,'dark pixels $1');
      return out;
    }
    function convFrom(src){
      // Keep the current wording consistent with prompts from older controllers.
      src=String(src==null?'':src)
        .replace(/对照针头与瓶口点动，使瓶口中心对准针头正下方后确认“记住(?:本孔)?针下位置”。/g,'点动滑台，使瓶底圆心对准十字丝，核对瓶口位于针头正下方后记录本孔位置。');
      var key=String(src==null?'':src).trim();if(!key)return src;
      if(EXACT[key]&&EXACT[key][lang])return src.replace(key,EXACT[key][lang]);
      if(lang!=='en'){
        return src.replace(ZH.re,function(k){var v=ZH.map[k];return v==null?k:v;});
      }
      // Safety confirms join body + note with blank lines. PATTERNS are whole-string
      // matches, so the combined text misses; BIG then only hits the note and the
      // leftover CJK guard used to revert the whole message to Chinese. Translate
      // each line. Use fromCharCode so the bundle never embeds a raw line break
      // inside quotes or comments.
      var NL=String.fromCharCode(10), CR=String.fromCharCode(13);
      if(String(src).indexOf(NL)>=0||String(src).indexOf(CR)>=0){
        return String(src).split(NL).map(function(row){
          return row.split(CR).map(function(line){return convFrom(line);}).join(CR);
        }).join(NL);
      }
      var out=sweepEn(src);
      if(CJK.test(out)){
        var segs=key.split(/([·|])/),joined='',i,seg;
        if(segs.length>1){
          for(i=0;i<segs.length;i++){
            seg=segs[i];
            if(seg==='·'){joined+=' · ';continue;}
            if(seg==='|'){joined+=' | ';continue;}
            joined+=sweepEn(seg.trim());
          }
          if(!CJK.test(joined))return src.replace(key,joined);
          out=joined;
        }
      }
      if(out!==src&&CJK.test(out)&&key.length>=12)return src;
      return out;
    }
    // Expose the converter so initRosPill's setWitness override can translate the
    // connection-status reason at write time. renderHealth rewrites that pill with the
    // raw Chinese string on every render frame — far faster than the periodic i18n
    // pass — so the reason must be translated inline or en-mode keeps flashing Chinese.
    try{window.__i18nConv=convFrom;}catch(_){}
    try{
      var _ft=CanvasRenderingContext2D.prototype.fillText;
      if(_ft&&!_ft.__i18n){
        var _wft=function(t,x,y,m){
          var s=convFrom(String(t==null?'':t));
          return m==null?_ft.call(this,s,x,y):_ft.call(this,s,x,y,m);
        };
        _wft.__i18n=true;
        CanvasRenderingContext2D.prototype.fillText=_wft;
      }
    }catch(_){}
    // The setter patches below are retained only as a harmless no-op scaffold: text
    // setters cannot be reliably intercepted in this iframe, and translating at write
    // time would poison the pristine-original capture in walkNode (it would store an
    // already-translated value and break lossless round-tripping). So tx is identity
    // and the periodic walkNode pass is the single source of truth for translation.
    function tx(v){return v;}
    function patch(proto,prop){
      try{
        var d=Object.getOwnPropertyDescriptor(proto,prop);
        if(!d||!d.set||d.__i18n)return;
        var setter=d.set;
        Object.defineProperty(proto,prop,{configurable:true,enumerable:d.enumerable,
          get:d.get,set:function(v){setter.call(this,tx(v));},__i18n:true});
      }catch(_){}
    }
    patch(Node.prototype,'textContent');
    patch(Node.prototype,'nodeValue');
    if(window.CharacterData)patch(CharacterData.prototype,'data');
    if(window.HTMLElement)patch(HTMLElement.prototype,'innerText');
    // The console re-renders whole panels via innerHTML on almost every state
    // tick, far faster than any periodic re-walk can chase, so we MUST translate
    // at innerHTML write time too or dynamic content stays Chinese in en-mode.
    // Our alternation regex only matches dictionary CJK keys (never tag names or
    // ASCII attributes), so markup is preserved. (The scrambled-panel corruption
    // seen earlier was NOT from this patch: it was a whole-match token upstream
    // being re-expanded into a stray body-close tag by refinedHtml.replace,
    // now fixed.)
    if(window.Element)patch(Element.prototype,'innerHTML');
    (function(){
      if(!window.Element||!Element.prototype.insertAdjacentHTML)return;
      var orig=Element.prototype.insertAdjacentHTML;
      if(orig.__i18n)return;
      var wrapped=function(pos,html){return orig.call(this,pos,tx(html));};
      wrapped.__i18n=true;
      try{Element.prototype.insertAdjacentHTML=wrapped;}catch(_){}
    })();
    // Reject text nodes living inside SCRIPT/STYLE/NOSCRIPT so we never rewrite
    // source code (which produced corruption like CALIBRATION_位置_SUITABLE).
    var SKIP={SCRIPT:1,STYLE:1,NOSCRIPT:1};
    // Opt-out for nodes whose text is a fixed machine token rather than prose.
    // Without it a literal like "OFF" gets reverse-mapped to 关闭 by EN2ZH.
    function skipNode(p){
      if(!p)return true;
      if(SKIP[p.nodeName])return true;
      return p.nodeType===1&&p.hasAttribute('data-i18n-skip');
    }
    // Restoring zh from en cannot rely on a reverse dictionary (it would need to be
    // exhaustive and would corrupt English tokens that happen to match). Instead we
    // remember each text node's ORIGINAL Chinese the first time we see it, translate
    // to English on demand, and simply restore the stored original when switching
    // back to zh. Keep the last rendered value as well: health witnesses update
    // existing Text nodes, so an application write must replace the saved source.
    var ORIG=(typeof WeakMap!=='undefined')?new WeakMap():null;
    var ATTR_ORIG=(typeof WeakMap!=='undefined')?new WeakMap():null;
    function txAttr(node,name){
      if(!node||node.nodeType!==1||!node.hasAttribute(name))return;
      var cur=node.getAttribute(name)||'',bag,src,o;
      bag=ATTR_ORIG&&ATTR_ORIG.get(node)||{};
      var saved=bag[name];
      if(!saved||cur!==saved.last)saved={source:cur,last:cur};
      src=saved.source;
      o=convFrom(src);
      if(cur!==o)node.setAttribute(name,o);
      saved.last=o;bag[name]=saved;
      if(ATTR_ORIG)ATTR_ORIG.set(node,bag);
    }
    function walkAttrs(root){
      if(!root||root.nodeType!==1)return;
      var nodes=[root],list,i,n;
      try{list=root.querySelectorAll('[title],[aria-label],[placeholder],[alt]');}catch(_){list=[];}
      for(i=0;i<list.length;i++)nodes.push(list[i]);
      for(i=0;i<nodes.length;i++){
        n=nodes[i];
        if(!n||n.nodeType!==1||skipNode(n))continue;
        txAttr(n,'title');
        txAttr(n,'aria-label');
        txAttr(n,'placeholder');
        txAttr(n,'alt');
      }
    }
    // Translate a single text node from its pristine original (captured once in ORIG).
    function txNode(t){
      var cur=t.nodeValue||'',src,o;
      var saved=ORIG&&ORIG.get(t);
      if(!saved||cur!==saved.last)saved={source:cur,last:cur};
      src=saved.source;
      o=convFrom(src);
      if(t.nodeValue!==o)t.nodeValue=o;
      saved.last=o;if(ORIG)ORIG.set(t,saved);
    }
    function walkNode(root){
      if(root.nodeType===3){ // a bare text node handed straight from a mutation record
        var p=root.parentNode;if(!skipNode(p))txNode(root);return;
      }
      var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
        var p=n.parentNode;return skipNode(p)?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT;
      }}),t;
      while((t=w.nextNode())){txNode(t);}
      walkAttrs(root.nodeType===1?root:(root.parentNode||document.body));
    }
    function placeholder(){var ip=document.getElementById('controller-host');if(ip){var ph=lang==='en'?'Controller IP / hostname':'控制器 IP / 主机名';if(ip.getAttribute('placeholder')!==ph)ip.setAttribute('placeholder',ph);}}
    // Toggle a body class so language-dependent CSS ::after content strings
    // (e.g. the "参考已锁定" speed-grid badge) follow the active language.
    function syncLangClass(){
      var en=lang==='en';
      document.body.classList.toggle('lang-en',en);
      document.documentElement.lang=en?'en':'zh-CN';
      document.title=en?'IVTS Optical Titration Console':'IVTS 光学滴定控制台';
      try{
        var host=window.frameElement;
        if(host){
          host.setAttribute('title',document.title);
          host.ownerDocument.title=document.title;
          host.ownerDocument.documentElement.lang=document.documentElement.lang;
        }
      }catch(_){}
    }
    // One pass over the static markup already present at load (those nodes were
    // never written through the patched setters). From here on every dynamic
    // write is translated inline by the setters above.
    function full(){try{walkNode(document.body);placeholder();syncLangClass();}catch(_){}}
    full();
    // Anti-flicker. The app drives several of its own requestAnimationFrame render
    // loops that rewrite text every frame. If we translate on OUR rAF, our pass always
    // lands one frame AFTER the app's write, so every single frame paints native text
    // for one frame -> continuous flicker. The only way to beat it is to translate in
    // the MutationObserver callback itself, which fires as a MICROTASK immediately
    // after the app's write and BEFORE the browser paints that frame. So we correct the
    // exact nodes the app just touched, synchronously, and the native text never paints.
    //
    // We keep it cheap (only the mutated nodes, never a full-body re-walk here) so the
    // synchronous work per frame is tiny. The feedback loop -- our own writes being
    // observed forever -- is broken by disconnect() around the writes plus txNode only
    // writing when the value actually differs. A slow interval is a safety net.
    var mo=null;
    var watchOptions={subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['title','aria-label','placeholder','alt']};
    function retranslate(){
      if(mo){try{mo.disconnect();}catch(_){}}
      full();
      if(mo){try{mo.observe(document.body,watchOptions);}catch(_){}}
    }
    function applyMutations(recs){
      if(mo){try{mo.disconnect();}catch(_){}}
      try{
        for(var i=0;i<recs.length;i++){
          var r=recs[i];
          if(r.type==='characterData'){walkNode(r.target);}
          else if(r.type==='attributes'){if(!skipNode(r.target))txAttr(r.target,r.attributeName);}
          else if(r.type==='childList'){
            for(var j=0;j<r.addedNodes.length;j++){walkNode(r.addedNodes[j]);}
          }
        }
        placeholder();
      }catch(_){}
      if(mo){try{mo.observe(document.body,watchOptions);}catch(_){}}
    }
    if(typeof MutationObserver!=='undefined'){
      mo=new MutationObserver(applyMutations);
      try{mo.observe(document.body,watchOptions);}catch(_){}
    }
    setInterval(retranslate,500);
    var mark=document.querySelector('.brand .mark');
    if(mark){
      mark.style.cursor='pointer';
      mark.setAttribute('role','button');
      mark.setAttribute('title','切换语言');
      mark.setAttribute('aria-label','切换语言');
      // On toggle, re-walk the whole DOM converting the currently displayed text
      // toward the new lang (convFrom is two-way), then future writes follow.
      mark.addEventListener('click',function(){lang=(lang==='en')?'zh':'en';try{sessionStorage.setItem('ivts-lang',lang);}catch(_){}retranslate();try{if(typeof renderHealth==='function')renderHealth();}catch(_){}try{if(typeof drawOverlay==='function')drawOverlay();}catch(_){}});
    }
  }
  // The stock connect() has no establishment timeout -- it only reacts to the
  // rosbridge WebSocket's own error/close, which on an unreachable controller can
  // take the browser's default socket timeout (tens of seconds to minutes), so the
  // button just sits at "连接中…" with no feedback. Wrap connect() so that entering
  // CONNECTING arms an 8s watchdog: if we are still CONNECTING when it fires, tear
  // the half-open socket down (its close handler runs the normal disconnect cleanup)
  // and surface a clear timeout message. Success/error clears the timer via re-entry
  // and the phase check, so a real connection is never interrupted.
  function initConnectWatchdog(){
    if(typeof connect!=='function')return;
    var TIMEOUT=8000,timer=null;
    function clear(){if(timer){clearTimeout(timer);timer=null;}}
    function phase(){try{return connectionPhase;}catch(_){return undefined;}}
    var orig=connect;
    window.connect=function(){
      clear();
      var r;try{r=orig.apply(this,arguments);}catch(e){throw e;}
      if(phase()==='CONNECTING'){
        timer=setTimeout(function(){
          timer=null;
          if(phase()!=='CONNECTING')return;
          // Invalidate the pending attempt's own error/close handlers (they bail on a
          // generation mismatch or ros!==current) so the socket's late close cannot
          // overwrite our timeout message with the generic "unexpected drop" one.
          try{if(typeof rosGeneration!=='undefined')rosGeneration++;}catch(_){}
          try{if(typeof ros!=='undefined'&&ros){var old=ros;ros=null;old.close();}}catch(_){}
          // Surface the failure exactly the way the console surfaces every other
          // disconnect -- as inline disconnectOutcome text in the connection-status
          // pill via normalizeDisconnectedState -- NOT as an alert() popup, which this
          // app never uses for link state.
          try{
            if(typeof normalizeDisconnectedState==='function'){
              normalizeDisconnectedState('连接超时：未能连接到控制器（'+(TIMEOUT/1000)+'秒），请检查地址与网络后重试。');
            }
          }catch(_){}
          // normalizeDisconnectedState only refreshes the button row; the witness pill
          // (setWitness) is painted by the main render, so push a render to show the
          // reason text in the ROS pill.
          try{if(typeof requestRender==='function')requestRender();}catch(_){}
          try{if(typeof renderHealth==='function')renderHealth();}catch(_){}
        },TIMEOUT);
      }
      return r;
    };
  }
  // Restructure the ROS connection-status pill into three isolated regions:
  //   dot + <b class="ros-label">ROS</b> + <span class="ros-view"><span class="ros-track">…</span></span>
  // The ROS label is fixed on the LEFT; the reason lives inside a clipping viewport on
  // the RIGHT. The marquee translates .ros-track, and .ros-view's overflow:hidden keeps
  // the moving text from ever bleeding left over the ROS label. setWitness is overridden
  // to route only the (translated) reason into the track and keep the dot/tone intact.
  function initRosPill(){
    var pill=document.getElementById('connection-status');if(!pill)return;
    function build(){
      var old=pill.querySelector('.dot');
      var tone=old?old.className:'dot';
      pill.innerHTML='';
      var d=document.createElement('span');d.className=tone||'dot';
      var lab=document.createElement('b');lab.className='ros-label';lab.textContent='ROS';
      var view=document.createElement('span');view.className='ros-view';
      var track=document.createElement('span');track.className='ros-track';
      view.appendChild(track);
      pill.appendChild(d);pill.appendChild(lab);pill.appendChild(view);
    }
    build();
    if(!document.getElementById('ros-pill-style')){
      var st=document.createElement('style');st.id='ros-pill-style';
      st.textContent='#connection-status{gap:6px}';
      document.head.appendChild(st);
    }
    // Marquee only when the track overflows its viewport; the ROS label never moves.
    // Reading scrollWidth/clientWidth forces a synchronous reflow so we can decide now.
    function fitReason(){
      var view=pill.querySelector('.ros-view'),track=pill.querySelector('.ros-track');
      if(!view||!track)return;
      var over=track.scrollWidth-view.clientWidth;
      if(over>2){track.style.setProperty('--cs-shift',(-over-6)+'px');pill.classList.add('cs-scroll');}
      else{pill.classList.remove('cs-scroll');track.style.removeProperty('--cs-shift');}
    }
    if(typeof setWitness==='function'){
      var orig=setWitness;
      window.setWitness=function(id,label,tone){
        if(id==='connection-status'){
          var node=document.getElementById('connection-status');if(!node)return;
          if(!node.querySelector('.ros-track'))build();
          var d=node.querySelector('.dot');if(d)d.className='dot '+(tone||'');
          var track=node.querySelector('.ros-track');
          if(track){
            // Strip a leading "ROS" with string ops (NOT a regex): a regex literal's \s
            // collapses to s inside the HOLD_SCRIPT template literal, so /^ROS\s+/ became
            // /^ROSs+/ and never matched "ROS CONNECTED"/"ROS OFF", leaking a duplicate ROS.
            var txt=String(label==null?'':label);
            var up=txt.toUpperCase();
            if(up.indexOf('ROS')===0){
              txt=txt.slice(3);
              while(txt.charAt(0)===' '||txt.charAt(0)==='\t')txt=txt.slice(1);
            }
            // Translate the reason inline: renderHealth rewrites this pill with the raw
            // Chinese string every render frame, faster than the periodic i18n pass, so
            // without this the reason flashes Chinese in en-mode.
            if(typeof window.__i18nConv==='function'){try{txt=window.__i18nConv(txt);}catch(_){}}
            if(track.textContent!==txt)track.textContent=txt;
            node.title=txt;
            fitReason();
          }
          return;
        }
        return orig.apply(this,arguments);
      };
    }
  }
  /* =====================================================================
     DEBUG / SIMULATION MODE
     The console talks to the backend through exactly one seam: ROSLIB.
     Everything else (state machine rendering, gating, prompts, calibration
     UI) is driven purely by what arrives on /coordinator/status and friends.
     So instead of stubbing dozens of UI functions we swap window.ROSLIB for
     an in-page fake and run a small coordinator simulator behind it -- the
     app code path stays byte-identical to production, which is what makes
     this a trustworthy rehearsal rather than a separate mock UI.

     NOTE: this whole file section lives inside a template literal, so every
     backslash must be doubled and every dollar sign escaped.
     ===================================================================== */
  var DBG={on:false,realROSLIB:null,realStartVideo:null,subs:{},timer:null,videoTimer:null,videoRaf:null,t0:0};

  // Console handle: the stock script keeps coord/videoTransport as lexical
  // bindings, so this is the only way to inspect or script the simulation
  // from devtools.
  try{
    window.__ivtsDebug={
      isOn:function(){return DBG.on;},
      state:function(){return SIM?(SIM.cal?SIM.cal.state:SIM.state):null;},
      sim:function(){return SIM;},
      set:function(on){setDebugMode(!!on);}
    };
  }catch(_){}

  function dbgPub(name,data){
    var list=DBG.subs[name];if(!list)return;
    for(var i=0;i<list.length;i++){try{list[i]({data:data});}catch(_){}}
  }

  // ---- the simulated coordinator ---------------------------------------
  var SIM=null;
  var simSequence=0;
  function simToken(kind){return kind+'-'+Date.now().toString(36)+'-'+(++simSequence).toString(36);}
  function makeSim(){
    return {
      state:'REFERENCE_REQUIRED',
      sysActive:false,
      refSide:null,
      x0:120,
      x0From:120,
      x0To:120,
      moveStart:0,
      moveMs:0,
      busy:false,
      operationEpoch:0,
      calibrated:false,  // true once a four-slot teach record was "saved"
      taughtMap:null,    // slot -> taught X map captured at completion
      loaded:[false,false,false,false],   // per-slot bottles on tray
      reacted:[false,false,false,false],  // per-slot already titrated
      colors:[0,0,0,0], // liquid reaction progress belongs to each physical bottle
      cal:null,          // null when no calibration is running
      queue:[],          // pending run-cycle steps
      currentStep:null,  // step currently on stage; restored on pause so resume does not skip it
      until:0,           // timestamp the current timed step ends
      awaitAck:false,
      hold:false,
      paused:false,
      startSide:'RIGHT', // operator-chosen start end; never overwritten by the sweep
      side:'RIGHT',      // current working end during a run
      slot:null,
      pumpRunning:false,
      titrationDuty:24,  // persisted titration duty rehearsed in SIM
      maintenanceDuty:100, // persisted forward/reverse duty rehearsed in SIM
      settleSeconds:120,
      pump:null,         // active maintenance session (prime / flush)
      colorProgress:0,
      lastError:'',
      prompt:''
    };
  }

  function simSlotX(slot){return 216-64*Number(slot);}
  function simEndX(side){return side==='RIGHT'?216:24;}
  function simDisplayX(){
    if(!SIM)return 0;
    if(!SIM.moveMs)return SIM.x0;
    var u=(Date.now()-SIM.moveStart)/SIM.moveMs;
    if(u>=1){SIM.x0=SIM.x0To;SIM.moveMs=0;SIM.moveStart=0;return SIM.x0;}
    if(u<0)u=0;
    u=u*u*(3-2*u);
    SIM.x0=SIM.x0From+(SIM.x0To-SIM.x0From)*u;
    return SIM.x0;
  }
  function simSnapX(x){
    x=Number(x);if(!SIM||!isFinite(x))return;
    SIM.x0=x;SIM.x0From=x;SIM.x0To=x;SIM.moveStart=0;SIM.moveMs=0;
  }
  function simStopMotion(){
    if(!SIM)return;
    // Freeze at the current interpolated coordinate, never at the former target.
    simSnapX(simDisplayX());
  }
  function simMoveTo(x,ms){
    x=Number(x);if(!SIM||!isFinite(x))return;
    var from=simDisplayX();
    var duration=Number(ms);
    if(!isFinite(duration)||duration<=0||Math.abs(x-from)<0.000001){simSnapX(x);return;}
    // x0 is the actual tray position; x0To alone contains the pending destination.
    SIM.x0From=from;SIM.x0To=x;SIM.x0=from;
    SIM.moveStart=Date.now();SIM.moveMs=duration;
  }
  function simMoving(){if(!SIM||!SIM.moveMs)return false;simDisplayX();return !!SIM.moveMs;}

  function dbgAllowed(){
    var s=SIM,a=[];
    if(!s.sysActive)return a;
    a.push('ABORT');
    if(s.cal){
      a.push('EXIT_ALIGNMENT_CALIBRATION');
      if(s.cal.state==='CAL_WAIT_LOAD')a.push('CALIBRATION_ACK_LOADED');
      if(s.cal.state==='CAL_NEEDLE_TEACH'){a.push('CALIBRATION_TEACH_JOG');a.push('CALIBRATION_TEACH_START');a.push('CALIBRATION_TEACH_KEEPALIVE');a.push('CALIBRATION_TEACH_STOP');a.push('CALIBRATION_TEACH_CONFIRM');}
      if(s.cal.state==='CAL_NEEDLE_TEACH_MOVING'){a.push('CALIBRATION_TEACH_STOP');a.push('CALIBRATION_TEACH_KEEPALIVE');}
      return a;
    }
    // These names must match the strings the stock UI passes to allowed():
    // CONFIRM_LEFT_REFERENCE / CONFIRM_RIGHT_REFERENCE, not CONFIRM_REFERENCE.
    if(s.state==='REFERENCE_REQUIRED'||s.state==='IDLE'){a.push('CONFIRM_LEFT_REFERENCE');a.push('CONFIRM_RIGHT_REFERENCE');}
    // Maintenance does not require a reference, but cannot overlap an active run.
    if(!s.paused&&!s.busy&&!simMoving()&&!s.pumpRunning&&!s.pump&&['IDLE','REFERENCE_REQUIRED','STOPPED_LOCKED'].indexOf(s.state)>=0){
      a.push('START_PUMP_FORWARD');a.push('START_PUMP_TITRATE_TEST');a.push('MANUAL_PUMP');
    }
    a.push('PUMP_MAINTENANCE_KEEPALIVE');a.push('STOP_PUMP_MAINTENANCE');
    if(s.paused){
      if(s.calibrated&&s.refSide)a.push('START_CYCLE');
      return a;
    }
    if(['LOAD_PAIR','UNLOAD_PAIR','POSITION_SAMPLE','INSPECT_SAMPLE','TITRATING','POST_WAIT','MOVE_TO_END','MANUAL_INSPECT','MANUAL_TITRATING','MANUAL_POST_WAIT','PAUSING'].indexOf(s.state)>=0){
      a.push('PAUSE_CYCLE');a.push('STOP_TITRATION');
    }
    if(s.state==='IDLE'){
      a.push('START_ALIGNMENT_CALIBRATION');a.push('MANUAL_STAGE');
      a.push('SET_START_SIDE');
      if(s.calibrated&&s.refSide)a.push('START_CYCLE');
      if(s.refSide&&!s.busy&&!s.paused)a.push('RESET_STAGE');
    }
    if(s.awaitAck)a.push('MANUAL_ACK');
    return a;
  }

  function dbgBlockers(){
    var s=SIM,b={};
    function block(action,code,message){b[action]=[{code:code,message:message}];}
    // Blocker codes mirror the real coordinator so the clickable blocker
    // shortcuts (SYSTEM_OFF / REFERENCE_INVALID / ALIGNMENT_INVALID) work in
    // rehearsal exactly like in production.
    if(!s.sysActive){
      block('START_CYCLE','SYSTEM_OFF','执行器未启用 · 须先启用执行器');
      block('START_ALIGNMENT_CALIBRATION','SYSTEM_OFF','执行器未启用 · 须先启用执行器');
      block('START_PUMP_FORWARD','SYSTEM_OFF','执行器未启用 · 须先启用执行器');
      block('START_PUMP_TITRATE_TEST','SYSTEM_OFF','执行器未启用 · 须先启用执行器');
      return b;
    }
    // Pump maintenance (prime/flush) is a manual, vision-free jog and does NOT
    // depend on a confirmed physical reference — so it is never blocked on it.
    var live=['LOAD_PAIR','UNLOAD_PAIR','POSITION_SAMPLE','INSPECT_SAMPLE','TITRATING','POST_WAIT','MOVE_TO_END','MANUAL_INSPECT','MANUAL_TITRATING','MANUAL_POST_WAIT','PAUSING'].indexOf(s.state)>=0;
    if(!s.refSide){
      if(!live&&!s.paused){
        block('START_CYCLE','REFERENCE_INVALID','尚未确认物理端参考');
      }
      block('START_ALIGNMENT_CALIBRATION','REFERENCE_INVALID','尚未确认物理端参考');
    }else if(s.refSide && s.startSide && s.refSide!==s.startSide && !s.paused && s.state==='IDLE' && !live){
      block('START_CYCLE','REFERENCE_SIDE_MISMATCH','已确认'+s.refSide+'端，但当前选择'+s.startSide+'端');
    }else if(!s.calibrated&&!s.cal&&!live&&!s.paused){
      block('START_CYCLE','ALIGNMENT_INVALID','必须先完成四孔示教标定');
    }
    return b;
  }

  function dbgStatus(){
    var s=SIM;
    var payload={
      schema:1,
      state:s.cal?s.cal.state:s.state,
      system_active:s.sysActive,
      allowed_actions:dbgAllowed(),
      action_blockers:dbgBlockers(),
      selected_start_side:s.startSide||s.side,
      current_side:s.side,
      cycle_running:!s.cal&&!s.paused&&['LOAD_PAIR','UNLOAD_PAIR','POSITION_SAMPLE','INSPECT_SAMPLE','TITRATING','POST_WAIT','MOVE_TO_END','MANUAL_INSPECT','MANUAL_TITRATING','MANUAL_POST_WAIT','PAUSING'].indexOf(s.state)>=0,
      cycle_paused:!!s.paused,
      active_slot:s.cal?s.cal.slot():s.slot,
      pending_manual_ack:s.awaitAck,
      last_error:s.lastError,
      disconnect_ack:s.disconnectAck||null,
      reference_exit_purpose:s.exitPurpose||'',
      alignment:{
        calibrated:s.calibrated,
        source:s.calibrated?'file':'nominal_pitch',
        record_id:s.calibrated?s.recordId:'NOMINAL_FIXED_PITCH',
        slot_taught_x0_mm:s.calibrated?(s.taughtMap||{}):{},
        teach_max_offset_mm:15,
        blocking_reason:''
      },
      loaded_slots:s.loaded.slice(),
      reacted_slots:s.reacted.slice(),
      stage:{
        reference_side:s.refSide||'',
        reference_valid:!!s.refSide,
        direction_calibrated:true,
        mock:true,
        estimated_x0_mm:simDisplayX(),
        coordinator_x0_mm:simDisplayX(),
        reference_epoch:s.refSide?1:0,
        busy:s.busy||simMoving(),
        locked:!s.busy&&!simMoving()&&!!s.refSide
      },
      camera:{
        admission_ready:true,
        actual_fourcc:'MJPG',actual_width:1280,actual_height:720,
        analysis_width:1280,analysis_height:720,
        capture_decoded_fps:29.7,measured_fps:29.7,analysis_publish_fps:14.8,
        heartbeat_age_s:0.3
      },
      pump:{ready:true,feedback_running:s.pumpRunning||!!(s.pump&&s.pump.active),titration_duty_percent:s.titrationDuty,maintenance_duty_percent:s.maintenanceDuty},
      post_wait:{
        total_s:s.settleSeconds||120,
        remaining_s:(s.state==='POST_WAIT'||s.state==='MANUAL_POST_WAIT')&&s.until?Math.max(0,(s.until-Date.now())/1000):null,
        active:s.state==='POST_WAIT'||s.state==='MANUAL_POST_WAIT'
      },
      pump_maintenance:s.pump&&s.pump.active
        ?{active:true,mode:s.pump.mode,session_id:s.pump.session}
        :{active:false,mode:'',session_id:''},
      manual_visual:{active:false},
      calibration:s.cal?s.cal.pub():{active:false}
    };
    dbgPub('/coordinator/status',JSON.stringify(payload));
  }

  function dbgPrompt(text){
    if(SIM.prompt===text)return;
    SIM.prompt=text;
    dbgPub('/coordinator/prompt',text);
  }

  // ---- calibration sub-machine ------------------------------------------
  function simBottleName(slot){return (Number(slot)+1)+'号瓶';}
  function makeCal(side){
    // Mirrors coordinator: teach order equals the run sweeps. LEFT start:
    // load 3/4 at origin 0 -> teach slot1(152)/slot0(216) -> load 1/2 at 240 ->
    // teach slot2(88)/slot3(24) -> return toward origin. RIGHT start is mirrored.
    var first=side==='RIGHT'?[2,3]:[1,0];
    var second=side==='RIGHT'?[1,0]:[2,3];
    var cal={
      state:'CAL_WAIT_LOAD',
      side:side,
      sequence:first.concat(second),
      cursor:0,
      taught:{},
      phase:'LOAD_FIRST',
      loadSide:side,
      originX:simDisplayX(),
      sessionId:simToken('cal'),
      loadAck:simToken('load'),
      loadsDone:[],
      exitPending:false,
      until:0
    };
    cal.slot=function(){return cal.sequence[Math.min(cal.cursor,cal.sequence.length-1)];};
    cal.nominal=function(){return 216.0-64.0*cal.slot();};
    cal.loadSlots=function(){return cal.loadSide==='RIGHT'?[2,3]:[0,1];};
    cal.pub=function(){
      var taughtOut={};for(var key in cal.taught)if(Object.prototype.hasOwnProperty.call(cal.taught,key))taughtOut[key]=cal.taught[key];
      return {
        active:true,
        session_id:cal.sessionId,
        state:cal.state,
        phase:cal.phase,
        slot_idx:cal.slot(),
        slot_sequence:cal.sequence,
        slot_cursor:cal.cursor,
        slots_total:cal.sequence.length,
        slots_done:Object.keys(cal.taught).length,
        taught_x0_mm:taughtOut,
        reference_side:cal.side,
        load_side:cal.loadSide,
        load_slots:cal.loadSlots(),
        load_ack:cal.loadAck,
        loads_done:cal.loadsDone.slice(),
        target_x0_mm:cal.nominal(),
        exit_pending:cal.exitPending,
        origin_x0_mm:cal.originX,
        net_executed_mm:SIM?simDisplayX()-cal.originX:0,
        teach_moving:cal.state==='CAL_NEEDLE_TEACH_MOVING',
        coordinate_frame:'operator_front_v1',teach_hold_id:cal.hold&&cal.hold.id,teach_limit_event:cal.limitEvent||null
      };
    };
    return cal;
  }

  function calStep(cal,state,ms){cal.state=state;cal.until=ms?Date.now()+ms:0;}

  function dbgCalTick(){
    var cal=SIM.cal;if(!cal)return;
    if(cal.hold){
      var h=cal.hold,now=Date.now(),dt=Math.min(0.2,Math.max(0,(now-h.last)/1000));h.last=now;
      if(now>=h.expires||now>=h.maximum){cal.hold=null;simStopMotion();calStep(cal,'CAL_NEEDLE_TEACH',0);return;}
      var low=Math.max(2,cal.nominal()-15),high=Math.min(238,cal.nominal()+15),target=simDisplayX()+h.direction*h.speed*dt;
      simSnapX(Math.max(low,Math.min(high,target)));
      if(target<=low||target>=high){
        cal.limitEvent={id:simToken('limit'),message:'已到达本孔'+(h.direction<0?'左':'右')+'侧允许移动边界，滑台已停止。本孔示教范围为 X='+low.toFixed(1)+'–'+high.toFixed(1)+' mm；可向另一侧调整。'};
        cal.hold=null;calStep(cal,'CAL_NEEDLE_TEACH',0);
      }
      return;
    }
    if(cal.state==='CAL_WAIT_LOAD'){
      var labels=cal.loadSlots().slice().sort(function(a,b){return b-a;}).map(simBottleName).join('、');
      dbgPrompt('示教标定 '+(cal.phase==='LOAD_FIRST'?'2/6':'4/6')+'：托盘位于'+(cal.loadSide==='RIGHT'?'右端':'左端')+'。请装入 '+labels+'，双手离开后确认“本端两瓶已装好”。');
      return;
    }
    if(cal.until&&Date.now()<cal.until)return;
    if(cal.state==='CAL_MOVE_NOMINAL'){
      simSnapX(cal.nominal());
      calStep(cal,'CAL_NEEDLE_TEACH',0);
      dbgPrompt('第'+(cal.cursor+1)+'/4孔 '+simBottleName(cal.slot())+'：点动滑台，使瓶底圆心对准十字丝，核对瓶口位于针头正下方后记录本孔位置。');
      return;
    }
    if(cal.state==='CAL_NEEDLE_TEACH_MOVING'){calStep(cal,'CAL_NEEDLE_TEACH',0);return;}
    if(cal.state==='CAL_MOVE_HANDOFF'){
      cal.loadSide=cal.side==='RIGHT'?'LEFT':'RIGHT';
      simSnapX(cal.loadSide==='RIGHT'?216.0:24.0);
      cal.phase='LOAD_SECOND';
      cal.loadAck=simToken('load');
      calStep(cal,'CAL_WAIT_LOAD',0);
      return;
    }
    if(cal.state==='CAL_RETURN_HOME'){
      simSnapX(cal.originX);
      var saved=!cal.exitPending&&Object.keys(cal.taught).length>=4;
      if(saved){SIM.taughtMap=cal.taught;SIM.calibrated=true;SIM.recordId=simToken('record');}
      SIM.cal=null;SIM.state='IDLE';SIM.until=0;SIM.busy=false;
      dbgPrompt(saved?'四孔示教标定完成并已保存启用。四瓶保留于托盘，可于运行页开始顺序滴定。':'已退出示教标定，本次结果未保存；托盘上已装入的瓶保持原位。');
      return;
    }
  }

  // ---- run-cycle script --------------------------------------------------
  function sweepSteps(side){
    // After loading at this side the stage sweeps to the other end titrating
    // the freshly loaded pair: LEFT loads 2/1号 -> slots [1,0] (152/216 mm);
    // RIGHT loads 4/3号 -> slots [2,3] (88/24 mm).
    var slots=side==='RIGHT'?[2,3]:[1,0];
    var steps=[];
    slots.forEach(function(slot){
      steps.push({s:'POSITION_SAMPLE',ms:1000,side:side,slot:slot});
      steps.push({s:'INSPECT_SAMPLE',ms:1400,side:side,slot:slot});
      steps.push({s:'TITRATING',ms:5000,side:side,slot:slot,pump:true});
      steps.push({s:'POST_WAIT',ms:SIM.settleSeconds*1000,side:side,slot:slot});
    });
    return steps;
  }
  function handoffSteps(side){
    // ack carries the exact token the stock UI feeds to ackLabel(): the button
    // caption ("确认左端已卸下 1号、2号瓶") is derived from it.
    var transfer=side==='RIGHT'?[2,3]:[0,1];
    var steps=[];
    if(transfer.some(function(slot){return SIM.loaded[slot];})){
      steps.push({s:'UNLOAD_PAIR',ack:'unload_'+side,side:side,transfer:transfer});
    }
    steps.push({s:'LOAD_PAIR',ack:'load_'+side,side:side,transfer:transfer});
    return steps.concat(sweepSteps(side));
  }
  function buildCycle(startSide){
    var other=startSide==='LEFT'?'RIGHT':'LEFT';
    var seq=[];
    if(SIM.calibrated&&SIM.loaded.every(Boolean)&&!SIM.reacted.some(Boolean)){
      // First pass right after calibration: all four bottles are already on
      // the tray, so titrate them in position order sweeping to the far end
      // (LEFT start: 4号(24)->3号(88)->2号(152)->1号(216); RIGHT mirrored).
      var order=startSide==='LEFT'?[3,2,1,0]:[0,1,2,3];
      order.forEach(function(slot){
        seq.push({s:'POSITION_SAMPLE',ms:900,side:startSide,slot:slot});
        seq.push({s:'INSPECT_SAMPLE',ms:1200,side:startSide,slot:slot});
        seq.push({s:'TITRATING',ms:4000,side:startSide,slot:slot,pump:true});
        seq.push({s:'POST_WAIT',ms:SIM.settleSeconds*1000,side:startSide,slot:slot});
      });
      seq.push({s:'MOVE_TO_END',ms:700,side:other});
    }else{
      seq=seq.concat(handoffSteps(startSide));
      seq.push({s:'MOVE_TO_END',ms:1200,side:other});
    }
    seq=seq.concat(handoffSteps(other));
    seq.push({s:'MOVE_TO_END',ms:1200,side:startSide});
    seq=seq.concat(handoffSteps(startSide));
    return seq;
  }

  var CYCLE_PROMPT={
    POSITION_SAMPLE:'按该孔示教坐标绝对定位。',
    INSPECT_SAMPLE:'终点预检：固定针下观察区确认未达终点并采集基线。',
    TITRATING:'滴定进行中：泵运行并持续监测终点。',
    POST_WAIT:'已达终点。终点后静置，再复检。',
    MOVE_TO_END:'本轮扫描完成，正在移至另一工作端交接。'
  };

  function dbgEnterStep(){
    var s=SIM;
    if(s.paused)return;
    if(!s.queue.length){
      s.state='IDLE';s.awaitAck=false;s.hold=false;s.pumpRunning=false;s.currentStep=null;s.until=0;s.busy=false;
      dbgPrompt('演练循环已完成一周，参考保持有效。实机将持续循环，直至暂停或软件全停。');
      return;
    }
    var step=s.queue.shift();
    s.currentStep=step;
    s.state=step.s;
    s.side=step.side||s.side;
    if(step.slot!=null)s.slot=step.slot;
    s.awaitAck=step.ack||false;
    s.hold=!!step.hold;
    s.pumpRunning=!!step.pump;
    s.busy=step.s==='POSITION_SAMPLE'||step.s==='MOVE_TO_END';
    s.colorProgress=step.slot!=null?(s.colors[step.slot]||0):0;
    s.until=step.ms?Date.now()+step.ms:0;
    if(step.s==='POSITION_SAMPLE'&&step.slot!=null){
      var taught=s.taughtMap&&s.taughtMap[String(step.slot)];
      simMoveTo(typeof taught==='number'&&isFinite(taught)?taught:simSlotX(step.slot),step.ms||900);
    }
    if(step.s==='MOVE_TO_END')simMoveTo(simEndX(step.side),step.ms||800);
    if(step.s==='POST_WAIT'&&step.slot!=null){s.reacted[Number(step.slot)]=true;s.colors[step.slot]=1;s.colorProgress=1;}
    if(step.ack){
      var sideName=step.side==='RIGHT'?'右端':'左端';
      var labels=(step.transfer||[]).slice().sort(function(a,b){return b-a;}).map(simBottleName).join('、')||'两瓶';
      dbgPrompt(step.s==='UNLOAD_PAIR'
        ?sideName+'：请手动卸下本端装卸区 '+labels+'（已完成滴定），双手离开后确认卸瓶。'
        :sideName+'：请手动装上两只新瓶到本端装卸区 '+labels+'，双手离开后确认装瓶。随后向对端扫描滴定该对。');
      return;
    }
    dbgPrompt(CYCLE_PROMPT[step.s]||step.s);
  }

  function dbgCycleTick(){
    var s=SIM;
    if(s.cal||!s.sysActive||s.paused||s.awaitAck||s.hold||!s.currentStep||!s.until)return;
    if(s.state==='TITRATING'){
      var span=Math.max(1,(s.currentStep&&s.currentStep.ms)||5000);
      var from=s.currentStep.progressFrom||0;
      s.colorProgress=from+(1-from)*Math.max(0,Math.min(1,1-(s.until-Date.now())/span));
      if(s.slot!=null)s.colors[s.slot]=s.colorProgress;
    }
    if(Date.now()>=s.until)dbgEnterStep();
  }

  // Dead-man handling for the maintenance pump: no keepalive for ~900 ms (the
  // operator let go, the window lost focus, the link died) or the per-mode time
  // cap reached, and the session drops.
  function dbgPumpTick(){
    var p=SIM.pump;if(!p||!p.active)return;
    var now=Date.now();
    if(now>p.maxUntil){SIM.pump=null;dbgPrompt('已达到本次维护泵送的最长时间，泵已自动停止。');return;}
    if(now>p.until){SIM.pump=null;dbgPrompt('保持信号中断，泵已立即停止。');}
  }

  // ---- command intake ----------------------------------------------------
  function dbgCommand(name,raw){
    var msg={};try{msg=JSON.parse(raw)||{};}catch(_){return;}
    var s=SIM,action=msg.action||'';
    if(!s)return;
    if(name==='/web/system_request'){
      s.sysActive=(action==='ENABLE');
      if(!s.sysActive){s.operationEpoch++;simStopMotion();s.until=0;s.cal=null;s.queue=[];s.currentStep=null;s.awaitAck=false;s.hold=false;s.pumpRunning=false;s.pump=null;s.busy=false;s.paused=false;s.state=s.refSide?'IDLE':'REFERENCE_REQUIRED';}
      dbgPrompt(s.sysActive?'执行器已明确启用。请确认物理端参考后开始流程。':'执行器已关闭，所有动作已停止。');
      dbgStatus();return;
    }
    if(name!=='/web/command')return;

    if(action==='DISCONNECT'){
      s.operationEpoch++;simStopMotion();s.until=0;s.sysActive=false;
      s.cal=null;s.queue=[];s.currentStep=null;s.awaitAck=false;s.hold=false;s.pumpRunning=false;s.pump=null;s.busy=false;s.paused=false;
      s.disconnectAck={request_id:msg.request_id,session:msg.session,stopped:true};
      s.state='REFERENCE_REQUIRED';s.refSide=null;
      dbgStatus();return;
    }

    if(action==='ABORT'){
      // The persisted teach record and the bottles on the tray survive an
      // abort; only the stage reference is invalidated (mirrors the backend).
      s.operationEpoch++;simStopMotion();s.until=0;
      s.cal=null;s.queue=[];s.currentStep=null;s.awaitAck=false;s.hold=false;s.pumpRunning=false;s.pump=null;s.busy=false;s.paused=false;
      s.refSide=null;s.state='STOPPED_LOCKED';s.exitPurpose='';
      dbgPrompt('软件全停完成，参考已撤销。须重新确认物理端后方可继续。');
      setTimeout(function(){if(DBG.on&&SIM===s&&s.state==='STOPPED_LOCKED'){s.state='REFERENCE_REQUIRED';dbgStatus();}},1500);
      dbgStatus();return;
    }
    if(action==='STOP_TITRATION'){
      // Stop titration: end the run, keep reference + teach record + bottles.
      if(s.cal){dbgPrompt('示教标定进行中不适用停止滴定；请退出标定，或使用标定工作区的软件全停。');dbgStatus();return;}
      var wasRunning=s.queue.length>0||s.currentStep!==null||s.pumpRunning||s.paused||s.awaitAck;
      s.operationEpoch++;simStopMotion();s.until=0;
      s.queue=[];s.currentStep=null;s.awaitAck=false;s.hold=false;s.pumpRunning=false;s.pump=null;s.busy=false;s.paused=false;
      if(s.state!=='REFERENCE_REQUIRED'&&s.state!=='STOPPED_LOCKED')s.state='IDLE';
      dbgPrompt(wasRunning
        ?'滴定已停止：泵已关闭，本次流程已结束；参考与示教记录保持有效。可直接开始新流程，或将滑台复位至左端/右端工作位。'
        :'当前没有正在运行的滴定流程；泵保持关闭，参考保持有效。');
      dbgStatus();return;
    }
    if(action==='RESET_STAGE'){
      var rSide=(msg.side==='RIGHT')?'RIGHT':'LEFT';
      var rX=rSide==='RIGHT'?216:24;
      if(s.state!=='IDLE'||s.busy||s.paused){dbgPrompt('拒绝复位滑台：仅在空闲状态下允许复位。');dbgStatus();return;}
      if(!s.refSide){dbgPrompt('拒绝复位滑台：须先启用执行器并确认物理端参考。');dbgStatus();return;}
      if(Math.abs(simDisplayX()-rX)<0.05){dbgPrompt('滑台已位于'+(rSide==='RIGHT'?'右端':'左端')+'工作位 X='+rX.toFixed(1)+'mm；参考保持有效。');dbgStatus();return;}
      var resetEpoch=++s.operationEpoch;
      s.busy=true;s.state='STAGE_RESET';
      dbgPrompt('滑台正在复位至'+(rSide==='RIGHT'?'右端':'左端')+'工作位 X='+rX.toFixed(1)+'mm，请勿触碰设备。');
      dbgStatus();
      simMoveTo(rX,900);
      setTimeout(function(){
        if(!DBG.on||SIM!==s||s.operationEpoch!==resetEpoch||s.state!=='STAGE_RESET')return;
        simSnapX(rX);s.busy=false;s.state='IDLE';
        dbgPrompt('滑台已复位至'+(rSide==='RIGHT'?'右端':'左端')+'工作位 X='+rX.toFixed(1)+'mm；参考保持有效。');
        dbgStatus();
      },900);
      return;
    }
    if(action==='CONFIRM_REFERENCE'){
      if(!s.sysActive||s.cal||s.paused||!['REFERENCE_REQUIRED','STOPPED_LOCKED','IDLE'].includes(s.state))return;
      var referenceEpoch=++s.operationEpoch;
      s.state='CONFIRMING_REFERENCE';s.busy=true;
      var side=msg.side==='RIGHT'?'RIGHT':'LEFT';
      dbgPrompt('正在确认物理端参考…');
      setTimeout(function(){
        if(!DBG.on||SIM!==s||s.operationEpoch!==referenceEpoch||s.state!=='CONFIRMING_REFERENCE')return;
        s.refSide=side;simSnapX(side==='RIGHT'?240:0);s.startSide=side;s.side=side;s.busy=false;s.state='IDLE';
        dbgPrompt('物理端已确认，坐标已锁定。标定与滴定按示教坐标定位。');
        dbgStatus();
      },900);
      dbgStatus();return;
    }
    if(action==='SET_START_SIDE'){
      if(s.paused||s.cal||s.busy||simMoving()||(s.state!=='IDLE'&&s.state!=='REFERENCE_REQUIRED'&&s.state!=='STOPPED_LOCKED')){
        dbgPrompt('流程进行中，启动端保持为'+(s.startSide==='RIGHT'?'右端':'左端')+'。跨端运动不要求重新确认参考。');
        dbgStatus();return;
      }
      s.startSide=msg.side==='RIGHT'?'RIGHT':'LEFT';
      dbgStatus();return;
    }
    if(action==='PAUSE_CYCLE'){
      if(s.cal){dbgPrompt('标定进行中不可暂停完整流程。请退出标定，或使用软件全停。');dbgStatus();return;}
      if(s.paused){dbgPrompt('流程已暂停，参考保持有效。可自当前工作端恢复。');dbgStatus();return;}
      if(s.state==='IDLE'||s.state==='REFERENCE_REQUIRED'||s.state==='STOPPED_LOCKED'){dbgPrompt('当前没有正在运行的滴定流程。');dbgStatus();return;}
      if(s.currentStep){
        var resumed=Object.assign({},s.currentStep);
        if(s.until){resumed.ms=Math.max(1,s.until-Date.now());resumed.progressFrom=s.colorProgress;}
        s.queue.unshift(resumed);
      }
      s.operationEpoch++;simStopMotion();s.until=0;s.currentStep=null;
      s.paused=true;s.pumpRunning=false;s.busy=false;s.hold=false;s.awaitAck=false;
      s.state='IDLE';
      dbgPrompt('流程已暂停。泵已停止，参考保持有效。可自当前工作端恢复；软件全停将撤销参考。');
      dbgStatus();return;
    }
    if(action==='START_ALIGNMENT_CALIBRATION'){
      if(!s.refSide){dbgPrompt('拒绝启动：尚未确认物理端参考。');dbgStatus();return;}
      if(!s.sysActive||s.cal||s.state!=='IDLE'||s.paused||s.busy||simMoving())return;
      // The real coordinator enters CAL_WAIT_LOAD at the loading end; the
      // stage only starts stepping through the slots after the load ack.
      s.operationEpoch++;s.busy=false;s.exitPurpose='';s.until=0;s.queue=[];s.currentStep=null;s.slot=null;
      s.cal=makeCal(s.refSide);
      dbgStatus();return;
    }
    if(action==='START_CYCLE'){
      if(!s.refSide){dbgPrompt('拒绝启动：尚未确认物理端参考。');dbgStatus();return;}
      if(!s.calibrated){dbgPrompt('拒绝启动：必须先完成四孔示教标定。');dbgStatus();return;}
      if(s.paused){
        s.paused=false;s.hold=false;
        dbgPrompt('自'+(s.side==='RIGHT'?'右端':'左端')+'当前进度恢复；参考保持有效。');
        dbgEnterStep();dbgStatus();return;
      }
      if(s.startSide&&s.refSide&&s.startSide!==s.refSide){
        dbgPrompt('拒绝启动：已确认'+s.refSide+'端，但当前选择'+s.startSide+'端。');dbgStatus();return;
      }
      s.queue=buildCycle(s.startSide||s.side);dbgEnterStep();dbgStatus();return;
    }
    if(action==='MANUAL_ACK'){
      if(s.awaitAck){
        var token=String(s.awaitAck);
        var transferSlots=token.indexOf('LEFT')>=0?[0,1]:[2,3];
        if(token.indexOf('unload_')===0)transferSlots.forEach(function(slot){s.loaded[slot]=false;s.reacted[slot]=false;s.colors[slot]=0;});
        else if(token.indexOf('load_')===0)transferSlots.forEach(function(slot){s.loaded[slot]=true;s.reacted[slot]=false;s.colors[slot]=0;});
        s.awaitAck=false;dbgEnterStep();
      }
      dbgStatus();return;
    }
    if(action==='SET_TITRATION_DUTY'){
      var dutyValue=Math.round(Number(msg&&msg.duty_percent));
      if(isFinite(dutyValue)&&dutyValue>=1&&dutyValue<=100){
        s.titrationDuty=dutyValue;
        dbgPrompt('滴定流量速度已设为占空比 '+dutyValue+'%，泵驱动将持久化保存；下次开泵生效。');
      }else{
        dbgPrompt('拒绝设置滴定流量速度: 占空比必须在 1% 到 100% 之间');
      }
      dbgStatus();return;
    }
    if(action==='SET_POST_TITRATE_S'){
      var settleValue=Math.round(Number(msg&&msg.seconds));
      if(isFinite(settleValue)&&settleValue>=10&&settleValue<=600){
        s.settleSeconds=settleValue;
        dbgPrompt('静置时间已设为 '+settleValue+' 秒。');
      }else{
        dbgPrompt('拒绝设置静置时间: 须在 10 到 600 秒之间');
      }
      dbgStatus();return;
    }
    if(action==='SET_MAINTENANCE_DUTY'){
      var mDutySpeed=Math.round(Number(msg&&msg.duty_percent));
      if(isFinite(mDutySpeed)&&mDutySpeed>=1&&mDutySpeed<=100){
        s.maintenanceDuty=mDutySpeed;
        dbgPrompt('正转速度已设为占空比 '+mDutySpeed+'%，泵驱动将持久化保存；下次开泵生效。');
      }else{
        dbgPrompt('拒绝设置正转速度: 占空比必须在 1% 到 100% 之间');
      }
      dbgStatus();return;
    }
    // -- pump maintenance (prime / flush) -----------------------------------
    // These arrive from the hold buttons, which only publish after the operator
    // has cleared the safety dialog and pressed a second time. The session is
    // kept alive by a 300 ms keepalive; releasing the button stops the
    // keepalive, and dbgTick drops the session ~900 ms later, exactly the way
    // the real coordinator's dead-man handling behaves.
    if(action==='START_PUMP_FORWARD'||action==='START_PUMP_TITRATE_TEST'){
      var mode=action==='START_PUMP_FORWARD'?'FORWARD':'TITRATE_TEST';
      var now=Date.now();
      s.pump={active:true,mode:mode,session:'sim-'+now.toString(36),
              until:now+900,maxUntil:now+30000};
      dbgPrompt(mode==='FORWARD'?'泵正转送液运行中 · 松开按钮立即停止。':'滴定流量出水运行中 · 松开按钮立即停止。');
      dbgStatus();return;
    }
    if(action==='PUMP_MAINTENANCE_KEEPALIVE'){
      if(s.pump&&s.pump.active)s.pump.until=Date.now()+900;
      return;
    }
    if(action==='STOP_PUMP_MAINTENANCE'){
      if(s.pump&&s.pump.active){s.pump=null;dbgPrompt('泵维护已停止，管路已断电。');}
      dbgStatus();return;
    }
    // -- calibration commands
    if(!s.cal){dbgStatus();return;}
    if(action==='CALIBRATION_ACK_LOADED'){
      var calA=s.cal;
      if(calA.state!=='CAL_WAIT_LOAD'||!calA.loadAck||msg.calibration_session_id!==calA.sessionId||msg.ack_token!==calA.loadAck)return;
      calA.loadAck=null;calA.loadsDone.push(calA.loadSide);
      calA.loadSlots().forEach(function(slot){s.loaded[slot]=true;s.reacted[slot]=false;s.colors[slot]=0;});
      calA.phase=calA.phase==='LOAD_FIRST'?'TEACH_FIRST':'TEACH_SECOND';
      calStep(calA,'CAL_MOVE_NOMINAL',900);
      simMoveTo(calA.nominal(),900);
      dbgPrompt('装瓶确认完成，滑台正在把 '+simBottleName(calA.slot())+' 移动到针下，请勿触碰设备。');
      dbgStatus();return;
    }
    if(action==='CALIBRATION_TEACH_START'){
      if(s.cal.state!=='CAL_NEEDLE_TEACH'||msg.calibration_session_id!==s.cal.sessionId||s.cal.hold)return;
      var speed=Number(msg.speed_mm_s),dir=Number(msg.direction),now=Date.now();
      if(!isFinite(speed)||speed<0.5||speed>5||[-1,1].indexOf(dir)<0||!msg.hold_id)return;
      s.cal.hold={id:msg.hold_id,direction:dir,speed:speed,last:now,expires:now+1000,maximum:now+60000};s.cal.limitEvent=null;
      calStep(s.cal,'CAL_NEEDLE_TEACH_MOVING',0);dbgStatus();return;
    }
    if(action==='CALIBRATION_TEACH_KEEPALIVE'){
      var hold=s.cal.hold,speed=Number(msg.speed_mm_s);
      if(hold&&hold.id===msg.hold_id&&msg.calibration_session_id===s.cal.sessionId&&isFinite(speed)&&speed>=0.5&&speed<=5&&Date.now()<hold.expires){hold.expires=Date.now()+1000;hold.speed=speed;}
      return;
    }
    if(action==='CALIBRATION_TEACH_JOG'){
      if(s.cal.state!=='CAL_NEEDLE_TEACH'||simMoving())return;
      var dir=Number(msg.direction||msg.delta_mm||1)>=0?1:-1;
      var step=Number(msg.step_mm||0.25);
      // Mirror the coordinator teach envelope: nominal±10mm, clamped 2mm off
      // the mechanical ends. End slots (24/216) may be corrected outward.
      var nomJ=s.cal.nominal(),projJ=simDisplayX()+dir*step;
      if(Math.abs(projJ-nomJ)>10||projJ<2||projJ>238){
        dbgPrompt('拒绝针头点动：将超出名义孔位±15mm示教范围或物理端保护区。');
        dbgStatus();return;
      }
      simMoveTo(projJ,450);calStep(s.cal,'CAL_NEEDLE_TEACH_MOVING',450);dbgStatus();return;
    }
    if(action==='CALIBRATION_TEACH_STOP'){
      if(['CAL_NEEDLE_TEACH','CAL_NEEDLE_TEACH_MOVING'].indexOf(s.cal.state)<0)return;
      if(msg.hold_id&&s.cal.hold&&msg.hold_id!==s.cal.hold.id)return;
      s.cal.hold=null;simStopMotion();calStep(s.cal,'CAL_NEEDLE_TEACH',0);dbgStatus();return;
    }
    if(action==='CALIBRATION_TEACH_CONFIRM'){
      var calC=s.cal;
      if(calC.state!=='CAL_NEEDLE_TEACH'||simMoving())return;
      calC.taught[String(calC.slot())]=Number(simDisplayX().toFixed(3));
      calC.cursor+=1;
      if(calC.cursor===2){calC.phase='MOVE_HANDOFF';calC.loadSide=calC.side==='RIGHT'?'LEFT':'RIGHT';calStep(calC,'CAL_MOVE_HANDOFF',1000);simMoveTo(calC.side==='RIGHT'?24.0:216.0,1000);dbgPrompt('前两孔已记录，滑台正在移动到对端工作位进行第二次装瓶，请勿触碰设备。');}
      else if(calC.cursor>=calC.sequence.length){calStep(calC,'CAL_RETURN_HOME',1000);simMoveTo(calC.originX,1000);dbgPrompt('四个孔位针下位置全部记录完成，正在返回起点；到达后立即保存并启用。');}
      else{calStep(calC,'CAL_MOVE_NOMINAL',900);simMoveTo(calC.nominal(),900);dbgPrompt('已记录本孔针下位置，滑台正在移动到下一孔，请勿触碰设备。');}
      dbgStatus();return;
    }
    if(action==='EXIT_ALIGNMENT_CALIBRATION'){
      s.cal.exitPending=true;
      if(s.cal.state!=='CAL_RETURN_HOME'){calStep(s.cal,'CAL_RETURN_HOME',1000);simMoveTo(s.cal.originX,1000);}
      dbgPrompt('退出已请求，正在返回起点；托盘上已装入的瓶保持原位，本次结果不保存。');
      dbgStatus();return;
    }
    dbgStatus();
  }

  // Top-down camera, rotated so the stage's single X axis runs horizontally.
  // All four fixed-pitch pockets stay in view over 0..240 mm. The needle stays
  // at the same source pixel as drawTeachAim; teaching never rearranges pockets.
  var SIM_AIM_OX=-90,SIM_AIM_OY=128,SIM_PX_PER_MM=2.25,SIM_VIAL_R=54;
  function simAim(){return {x:640+SIM_AIM_OX,y:360+SIM_AIM_OY};}
  function simSlotPoint(slot,x0){
    var aim=simAim();
    return {x:aim.x+(x0-simSlotX(slot))*SIM_PX_PER_MM,y:aim.y};
  }
  function simReactionRect(){
    var aim=simAim(),half=Math.floor((SIM_VIAL_R-12)*0.55);
    return {x1:aim.x-half,y1:aim.y-half,x2:aim.x+half,y2:aim.y+half};
  }
  function simIodineFill(t){
    var u=Math.max(0,Math.min(1,t));
    return {
      r:Math.round(214-134*u),
      g:Math.round(198-158*u),
      b:Math.round(118-90*u),
      a:0.18+0.62*u
    };
  }
  function dbgDrawFrame(cvs){
    var w=1280,h=720;
    if(cvs.width!==w)cvs.width=w;
    if(cvs.height!==h)cvs.height=h;
    var g=cvs.getContext('2d');if(!g)return;
    var t=(Date.now()-DBG.t0)/1000,aim=simAim();
    var x0=SIM?simDisplayX():120;
    var moving=simMoving();
    var titrating=!!(SIM&&(SIM.state==='TITRATING'||SIM.state==='MANUAL_TITRATING'));
    var en=document.body.classList.contains('lang-en'),points=[];
    for(var slot=0;slot<4;slot++){
      var point=simSlotPoint(slot,x0);
      points.push({slot:slot,x:point.x,y:point.y,loaded:!!(SIM&&SIM.loaded[slot])});
    }
    // Read-only render telemetry lets tests inspect actual pixels' coordinates,
    // independently of status messages delivered on the simulator's slower tick.
    cvs.dataset.stageX=x0.toFixed(4);
    cvs.dataset.moving=String(moving);
    cvs.dataset.slotCenters=JSON.stringify(points);
    function rounded(x,y,rw,rh,r){
      g.beginPath();
      if(g.roundRect)g.roundRect(x,y,rw,rh,r);else g.rect(x,y,rw,rh);
    }
    function disc(x,y,r,fill,stroke,line){
      g.beginPath();g.arc(x,y,r,0,Math.PI*2);
      if(fill){g.fillStyle=fill;g.fill();}
      if(stroke){g.strokeStyle=stroke;g.lineWidth=line||1;g.stroke();}
    }
    function screw(x,y){
      disc(x,y,6,'#142126','#718388',1);
      g.strokeStyle='#91a1a3';g.lineWidth=1.4;
      g.beginPath();g.moveTo(x-2.5,y-2.5);g.lineTo(x+2.5,y+2.5);g.stroke();
    }
    g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;
    g.clearRect(0,0,w,h);
    var bench=g.createRadialGradient(620,420,90,620,420,760);
    bench.addColorStop(0,'#233238');bench.addColorStop(0.58,'#152126');bench.addColorStop(1,'#0b1318');
    g.fillStyle=bench;g.fillRect(0,0,w,h);
    // Fixed machine bed and two parallel guides. They do not follow the carrier.
    g.save();g.shadowColor='rgba(0,0,0,.4)';g.shadowBlur=24;g.shadowOffsetY=12;
    rounded(32,356,1188,262,22);g.fillStyle='#0b1419';g.fill();g.restore();
    rounded(32,356,1188,262,22);g.strokeStyle='#3d5158';g.lineWidth=1;g.stroke();
    for(var rail=0;rail<2;rail++){
      var ry=rail===0?384:580;
      var steel=g.createLinearGradient(0,ry,0,ry+20);
      steel.addColorStop(0,'#50646b');steel.addColorStop(.22,'#b4c1c3');
      steel.addColorStop(.48,'#63787f');steel.addColorStop(1,'#22353d');
      rounded(66,ry,1120,20,6);g.fillStyle=steel;g.fill();
      g.fillStyle='rgba(218,234,235,.33)';g.fillRect(79,ry+4,1094,1);
    }
    for(var end=0;end<2;end++){
      var ex=end===0?38:1182;
      rounded(ex,374,32,230,6);g.fillStyle='#283b43';g.fill();
      screw(ex+16,390);screw(ex+16,588);
    }
    g.font='16px "Cascadia Mono", "Microsoft YaHei UI", monospace';
    g.fillStyle='#9aacad';g.textAlign='left';
    g.fillText(en?'LEFT LOAD  ·  1 / 2':'左端装卸  ·  1 / 2 号瓶',48,340);
    g.textAlign='right';
    g.fillText(en?'RIGHT LOAD  ·  3 / 4':'右端装卸  ·  3 / 4 号瓶',1204,340);
    // The carrier and every pocket share exactly one translation. Their pitch
    // stays 64 mm before, during and after manual teaching.
    var trayLeft=points[0].x-74,trayWidth=points[3].x-points[0].x+148;
    g.save();g.shadowColor='rgba(0,0,0,.48)';g.shadowBlur=18;g.shadowOffsetY=12;
    rounded(trayLeft,aim.y-80,trayWidth,164,16);
    var alloy=g.createLinearGradient(0,aim.y-80,0,aim.y+84);
    alloy.addColorStop(0,'#76878a');alloy.addColorStop(.08,'#4e6369');
    alloy.addColorStop(.55,'#324850');alloy.addColorStop(1,'#243a43');
    g.fillStyle=alloy;g.fill();g.restore();
    rounded(trayLeft,aim.y-80,trayWidth,164,16);g.strokeStyle='#9aacae';g.lineWidth=1.3;g.stroke();
    g.fillStyle='rgba(197,219,219,.2)';g.fillRect(trayLeft+20,aim.y-75,trayWidth-40,1);
    screw(trayLeft+16,aim.y-63);screw(trayLeft+trayWidth-16,aim.y-63);
    screw(trayLeft+16,aim.y+67);screw(trayLeft+trayWidth-16,aim.y+67);
    for(slot=0;slot<4;slot++){
      var p=points[slot],r=SIM_VIAL_R;
      var seat=g.createLinearGradient(p.x-r,p.y-r,p.x+r,p.y+r);
      seat.addColorStop(0,'#a0b1b3');seat.addColorStop(.45,'#394c52');seat.addColorStop(1,'#16272e');
      disc(p.x,p.y,r+8,seat,'#14262e',2);
      var recess=g.createRadialGradient(p.x-10,p.y-12,8,p.x,p.y,r);
      recess.addColorStop(0,'#172b32');recess.addColorStop(.75,'#0a181e');recess.addColorStop(1,'#02090d');
      disc(p.x,p.y,r,recess,'#92aaaf',1);
      if(p.loaded){
        var progress=SIM&&SIM.reacted[slot]?1:SIM&&SIM.colors?Number(SIM.colors[slot])||0:0;
        var col=simIodineFill(progress);
        var glass=g.createRadialGradient(p.x-18,p.y-20,5,p.x,p.y,r);
        glass.addColorStop(0,'rgba(217,239,236,.36)');
        glass.addColorStop(.76,'rgba(138,180,188,.16)');glass.addColorStop(1,'rgba(217,243,245,.5)');
        disc(p.x,p.y,r-1,glass,'rgba(225,242,239,.9)',2);
        disc(p.x,p.y,r-10,'rgba('+col.r+','+col.g+','+col.b+','+col.a+')','rgba(245,233,181,.28)',1);
        // Static meniscus and rim highlights give the glass depth without fake drift.
        g.strokeStyle='rgba(232,250,249,.68)';g.lineWidth=3;
        g.beginPath();g.arc(p.x,p.y,r-4,3.55,4.75);g.stroke();
        g.strokeStyle='rgba(203,232,234,.32)';g.lineWidth=1.3;
        g.beginPath();g.arc(p.x,p.y,r-12,.2,1.6);g.stroke();
        g.fillStyle='rgba(249,255,249,.34)';
        g.beginPath();g.ellipse(p.x-23,p.y-21,5,14,-.65,0,Math.PI*2);g.fill();
      }else{
        disc(p.x,p.y,r-13,null,'rgba(114,144,155,.17)',1);
        g.strokeStyle='rgba(145,171,179,.3)';g.lineWidth=2;
        g.beginPath();g.moveTo(p.x-7,p.y);g.lineTo(p.x+7,p.y);g.moveTo(p.x,p.y-7);g.lineTo(p.x,p.y+7);g.stroke();
      }
      g.font='16px "Cascadia Mono", "Microsoft YaHei UI", monospace';
      g.fillStyle=p.loaded?'#d8e5e3':'#91a6ad';g.textAlign='center';
      g.fillText((en?'BOTTLE '+(slot+1):(slot+1)+'号瓶')+(p.loaded?'':' · '+(en?'EMPTY':'待装')),p.x,aim.y+72);
    }
    // Fixed needle assembly is drawn last, above the moving glassware. Its tip,
    // the liquid sampling rectangle and the external teach reticle share one aim.
    g.save();g.shadowColor='rgba(0,0,0,.45)';g.shadowBlur=16;g.shadowOffsetX=9;g.shadowOffsetY=9;
    rounded(aim.x-55,200,110,92,12);g.fillStyle='#14242c';g.fill();g.restore();
    rounded(aim.x-55,200,110,92,12);g.strokeStyle='#597079';g.lineWidth=1.5;g.stroke();
    screw(aim.x-39,217);screw(aim.x+39,217);screw(aim.x-39,275);screw(aim.x+39,275);
    var collar=g.createLinearGradient(aim.x-17,0,aim.x+17,0);
    collar.addColorStop(0,'#344c57');collar.addColorStop(.4,'#c5d1d1');collar.addColorStop(.6,'#6a828a');collar.addColorStop(1,'#1c333e');
    rounded(aim.x-17,248,34,102,8);g.fillStyle=collar;g.fill();
    g.fillStyle='#263d48';g.fillRect(aim.x-21,296,42,10);
    g.strokeStyle='#7898a3';g.lineWidth=5;
    g.beginPath();g.moveTo(aim.x,350);g.lineTo(aim.x,aim.y-4);g.stroke();
    g.strokeStyle='#d3e4e4';g.lineWidth=1.5;
    g.beginPath();g.moveTo(aim.x-1,350);g.lineTo(aim.x-1,aim.y-4);g.stroke();
    disc(aim.x,aim.y,3.2,'#d2e4e4','#1a3038',1);
    g.font='16px "Cascadia Mono", "Microsoft YaHei UI", monospace';g.textAlign='left';g.fillStyle='#a4b9bc';
    g.fillText(en?'FIXED NEEDLE':'固定针头',aim.x+80,245);
    g.strokeStyle='#557079';g.lineWidth=1;g.beginPath();g.moveTo(aim.x+63,248);g.lineTo(aim.x+42,248);g.stroke();
    if(titrating&&SIM.pumpRunning){
      g.fillStyle='rgba(223,184,78,.85)';
      for(var d=0;d<3;d++){
        var drop=((t*1.8+d/3)%1);
        g.beginPath();g.ellipse(aim.x,aim.y-44+drop*41,2.4,3.5,0,0,Math.PI*2);g.fill();
      }
    }
    g.textAlign='left';
  }

  function dbgRemoveSimCanvas(){
    if(DBG.videoRaf){cancelAnimationFrame(DBG.videoRaf);DBG.videoRaf=null;}
    clearInterval(DBG.videoTimer);DBG.videoTimer=null;
    var old=document.getElementById('debug-sim-canvas');
    if(old&&old.parentNode)old.parentNode.removeChild(old);
  }

  function dbgVideoLoop(){
    DBG.videoRaf=null;
    if(!DBG.on)return;
    var cvs=document.getElementById('debug-sim-canvas');
    if(cvs){try{dbgDrawFrame(cvs);}catch(_){}}
    DBG.videoRaf=requestAnimationFrame(dbgVideoLoop);
  }

  function dbgStartVideo(){
    if(!DBG.on||!SIM)return;
    var img=document.getElementById('video-stream');
    var vp=document.getElementById('viewport');
    if(!vp)return;
    var cvs=document.getElementById('debug-sim-canvas');
    if(!cvs){
      cvs=document.createElement('canvas');
      cvs.id='debug-sim-canvas';
      cvs.width=1280;cvs.height=720;
      cvs.setAttribute('aria-hidden','true');
      vp.insertBefore(cvs,img||vp.firstChild);
    }
    if(img){
      try{cvs.style.objectFit=getComputedStyle(img).objectFit||'contain';}catch(_){}
    }
    DBG.t0=DBG.t0||Date.now();
    // A heartbeat can request video repeatedly. Keep a single uninterrupted
    // animation loop, and mark this actual synthetic source live for watchdogs.
    if(typeof videoTransport!=='undefined'){
      videoTransport.state='LIVE';videoTransport.loadedAt=Date.now();
      videoTransport.lastError='';videoTransport.retryCount=0;
    }
    if(!DBG.videoRaf)DBG.videoRaf=requestAnimationFrame(dbgVideoLoop);
    installVideoStatusOverride();
  }

  // Keep the transport's live label explicitly marked as a simulation.
  function installVideoStatusOverride(){
    if(DBG.realSetVideoStatus)return;
    DBG.realSetVideoStatus=window.setVideoStatus;
    window.setVideoStatus=function(label,tone){
      if(DBG.on)return DBG.realSetVideoStatus('MJPEG LIVE · SIM','');
      return DBG.realSetVideoStatus.apply(this,arguments);
    };
  }

  // ---- ROSLIB replacement -------------------------------------------------
  function installMockRoslib(){
    function Ros(){var self=this;this.__h={};DBG.subs={};setTimeout(function(){self.__emit('connection');},180);}
    Ros.prototype.on=function(ev,cb){(this.__h[ev]=this.__h[ev]||[]).push(cb);};
    Ros.prototype.off=function(){};
    Ros.prototype.__emit=function(ev,arg){var l=this.__h[ev]||[];for(var i=0;i<l.length;i++){try{l[i](arg);}catch(_){}}};
    Ros.prototype.close=function(){var self=this;setTimeout(function(){self.__emit('close');},0);};
    function Topic(o){this.name=o.name;this.messageType=o.messageType;}
    Topic.prototype.subscribe=function(cb){(DBG.subs[this.name]=DBG.subs[this.name]||[]).push(cb);};
    Topic.prototype.unsubscribe=function(){delete DBG.subs[this.name];};
    Topic.prototype.advertise=function(){};
    Topic.prototype.unadvertise=function(){};
    Topic.prototype.publish=function(m){try{dbgCommand(this.name,m&&m.data);}catch(_){}};
    function Message(o){for(var k in o)if(Object.prototype.hasOwnProperty.call(o,k))this[k]=o[k];}
    window.ROSLIB={Ros:Ros,Topic:Topic,Message:Message};
  }

  function dbgTick(){
    if(!DBG.on||!SIM)return;
    dbgCalTick();
    dbgCycleTick();
    dbgPumpTick();
    dbgStatus();
    installVideoStatusOverride();
    // heartbeats -- the console gates the video and the CAMERA/VISION pills on these
    dbgPub('/camera/heartbeat',JSON.stringify({ready:true,pipeline_id:'uvc-mjpg-720p30-analysis-720p-v2',fps:29.7,measured_fps:29.7,capture_decoded_fps:29.7,actual_fourcc:'MJPG',actual_width:1280,actual_height:720}));
    dbgPub('/camera/status',JSON.stringify({state:'STREAMING',ready:true,actual_width:1280,actual_height:720}));
    dbgPub('/vision/heartbeat','callback_fps=14.8 processing_ms=6.3 ready=1');
    // ROI is the same 1280x720 aim geometry as drawTeachAim / image_processor.
    var aim=simAim(),rr=200,rx1=aim.x-rr,ry1=aim.y-rr,rx2=aim.x+rr,ry2=aim.y+rr;
    var reaction=simReactionRect();
    dbgPub('/vision/observation',
      'schema=1 width=1280 height=720 state='+(SIM.cal?SIM.cal.state:SIM.state)+
      ' acquisition_id=fixed_roi track_id=-1 verified=1 settled=1 '+
      'roi_x1='+rx1+' roi_y1='+ry1+' roi_x2='+rx2+' roi_y2='+ry2+' '+
      'reaction_x1='+reaction.x1+' reaction_y1='+reaction.y1+' reaction_x2='+reaction.x2+' reaction_y2='+reaction.y2+' '+
      'sample='+(SIM.colorProgress>0.35?'1':'0')+' complete='+(SIM.colorProgress>0.9?'1':'0')+
      ' baseline_ready=1 sample_fraction='+(0.05+0.3*SIM.colorProgress).toFixed(4)+
      ' complete_pixels='+Math.round(9000*SIM.colorProgress));
    dbgPub('/vision/status','SIM fixed-roi endpoint watch');
  }

  function syncDebugChip(on){
    var btn=document.getElementById('btn-debug-mode');if(!btn)return;
    btn.classList.toggle('on',!!on);
    btn.setAttribute('aria-pressed',String(!!on));
    var state=btn.querySelector('.dbg-state');
    // ON/OFF is ASCII on purpose: the i18n pass leaves it untouched, so the
    // read-out stays identical in both languages.
    if(state)state.textContent=on?'ON':'OFF';
  }

  function setDebugMode(on){
    var btn=document.getElementById('btn-debug-mode');
    if(on===DBG.on)return;
    if(on&&typeof connectionPhase!=='undefined'&&connectionPhase!=='DISCONNECTED'){
      alert('请先断开控制器，再开启调试模式');
      return;
    }
    syncDebugChip(on);
    if(on){
      DBG.on=true;SIM=makeSim();DBG.t0=Date.now();
      document.body.classList.add('debug-on');
      DBG.realROSLIB=window.ROSLIB;
      DBG.realStartVideo=window.startVideo;
      installMockRoslib();
      // Our synthetic feed replaces the MJPEG transport entirely.
      window.startVideo=function(){dbgStartVideo();};
      var ip=document.getElementById('controller-host');
      if(ip&&!ip.value.trim())ip.value='simulator.local';
      try{window.connect();}catch(_){}
      clearInterval(DBG.timer);DBG.timer=setInterval(dbgTick,200);
      setTimeout(function(){if(DBG.on)dbgStartVideo();},600);
      dbgPrompt('调试模式已开启：以下全部数据均为本机模拟，未连接任何真实硬件。');
    }else{
      DBG.on=false;
      clearInterval(DBG.timer);DBG.timer=null;
      dbgRemoveSimCanvas();
      document.body.classList.remove('debug-on');
      try{window.closeRos&&window.closeRos();}catch(_){}
      try{
        var img=document.getElementById('video-stream');
        if(img){img.removeAttribute('src');}
        window.setVideoStatus('实时画面等待连接','warn');
      }catch(_){}
      // Restore unconditionally: if roslib failed to load, the real value is
      // undefined and leaving our mock in place would silently fake a link.
      window.ROSLIB=DBG.realROSLIB;
      if(DBG.realStartVideo)window.startVideo=DBG.realStartVideo;
      if(DBG.realSetVideoStatus){window.setVideoStatus=DBG.realSetVideoStatus;DBG.realSetVideoStatus=null;}
      DBG.subs={};SIM=null;
      try{window.requestRender();}catch(_){}
    }
  }

  function initDebugMode(){
    var tabs=document.querySelector('.workspace-tabs');if(!tabs)return;
    if(document.getElementById('btn-debug-mode'))return;
    var btn=document.createElement('button');
    btn.id='btn-debug-mode';btn.type='button';
    btn.title='调试模式：不连接控制器，用本机模拟数据演练全流程';
    btn.innerHTML='<span class="dbg-label">调试</span>'+
      '<span class="dbg-switch" aria-hidden="true"><span class="dbg-knob"></span>'+
      '<span class="dbg-state" data-i18n-skip>OFF</span></span>';
    btn.setAttribute('aria-pressed','false');
    btn.onclick=function(){setDebugMode(!DBG.on);};
    tabs.appendChild(btn);
  }

  // Tie the two physical-end confirm buttons to the chosen end (see CSS). Clicking
  // one marks the card so the other becomes unselectable; the operator commits to
  // one physical end. The class lives on the card, which the stock render never
  // rewrites, so the selection survives every status tick.
  function initRefSelect(){
    var card=document.querySelector('#startup-readiness .ready-step.ready-action[data-ready="reference"]');
    var sl=document.getElementById('side-left'),sr=document.getElementById('side-right');
    if(!card||!sl||!sr)return;
    // Drive the reference confirm buttons off the chosen start side: whichever end
    // is selected as the start end shows its confirm button; the other is hidden.
    function sync(){
      var right=sr.checked;
      card.classList.toggle('ref-pick-right',right);
      card.classList.toggle('ref-pick-left',!right);
    }
    if(!card.__ivtsRefSel){
      card.__ivtsRefSel=true;
      sl.addEventListener('change',sync);
      sr.addEventListener('change',sync);
    }
    sync();
  }
  // Video-rail chips and command-deck labels both set the start-side radios.
  // Respect the underlying radio's disabled state for pointer and keyboard use.
  function initEndpointPick(){
    var left=document.getElementById('guide-left');
    var right=document.getElementById('guide-right');
    var sl=document.getElementById('side-left');
    var sr=document.getElementById('side-right');
    if(!sl||!sr)return;
    if(sl.__ivtsEndPick)return;
    sl.__ivtsEndPick=true;
    function pick(side){
      var reason=typeof startSideBlockReason==='function'?startSideBlockReason():'';
      var radio=side==='RIGHT'?sr:sl;
      if(reason){window.alert(reason);return;}
      if(!radio||radio.disabled)return;
      radio.checked=true;
      try{radio.dispatchEvent(new Event('change',{bubbles:true}));}catch(_){}
    }
    function bindChip(node,side){
      if(!node)return;
      node.setAttribute('role','button');
      node.setAttribute('tabindex','0');
      node.addEventListener('click',function(ev){ev.preventDefault();ev.stopPropagation();pick(side);});
      node.addEventListener('keydown',function(ev){
        if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();pick(side);}
      });
    }
    bindChip(left,'LEFT');
    bindChip(right,'RIGHT');
    function bindLabel(radio,side){
      var lab=document.querySelector('label[for="'+radio.id+'"]');
      if(!lab)return;
      lab.addEventListener('click',function(ev){
        if(radio.disabled){ev.preventDefault();pick(side);}
      });
    }
    bindLabel(sl,'LEFT');
    bindLabel(sr,'RIGHT');
  }
  // The four-slot teach record is persisted and auto-loaded on coordinator
  // startup, i.e. valid but not yet operator-confirmed. Each reconnect clears
  // that confirmation. The prompt is asked when the operator ENTERS the
  // calibration workspace (not at connect): reuse the record, or re-teach.
  function initCalReuseNotice(){
    if(window.__ivtsCalReuse)return;
    window.__ivtsCalReuse=true;
    var prompting=false;
    var lastPromptKey='';
    function fmtWhen(iso){
      if(!iso)return'';
      var d=new Date(iso);
      if(isNaN(d.getTime()))return String(iso);
      function p(n){return(n<10?'0':'')+n;}
      return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes());
    }
    function disconnected(){
      var c=window.ivtsCoord;
      return !c||c.state==='DISCONNECTED';
    }
    setInterval(function(){
      if(document.body.classList.contains('debug-on'))return;
      if(disconnected()){lastPromptKey='';prompting=false;return;}
      if(typeof window.ivtsCalSessionAccepted==='function'&&window.ivtsCalSessionAccepted())return;
      var ws=document.getElementById('workspace-calibration');
      if(!ws||ws.hidden)return;
      var c=window.ivtsCoord;
      if(!c||!c.alignment)return;
      if(c.calibration&&c.calibration.active)return;
      var a=c.alignment;
      if(a.source!=='file'||!a.calibrated)return;
      var key=String(a.record_id||a.created_at_utc||'file');
      var generation=rosGeneration;
      if(prompting||lastPromptKey===key)return;
      prompting=true;
      lastPromptKey=key;
      var taught=a.slot_taught_x0_mm||{};
      var parts=[];
      [3,2,1,0].forEach(function(slot){
        var v=taught[String(slot)];
        if(typeof v==='number'&&isFinite(v))parts.push((slot+1)+'号瓶 X='+v.toFixed(2)+'mm');
      });
      var lines=['检测到已保存并通过校验的四孔示教标定记录，尚未在本次会话中确认。'];
      var when=fmtWhen(a.created_at_utc);
      if(when)lines.push('记录时间：'+when);
      if(parts.length)lines.push('示教坐标：'+parts.join(' · '));
      lines.push('');
      lines.push('可沿用该记录直接开始滴定流程；若托盘、瓶架或针头位置已变动，应重新执行四孔示教标定。');
      dialog({
        confirm:true,kicker:'METROLOGY',title:'标定记录确认',
        message:lines.join(String.fromCharCode(10)),
        confirmText:'沿用既有标定并返回运行页',cancelText:'重新标定'
      }).then(function(reuse){
        prompting=false;
        var latest=window.ivtsCoord&&window.ivtsCoord.alignment;
        if(generation!==rosGeneration||!latest||key!==String(latest.record_id||latest.created_at_utc||'file')||!controlReady())return;
        if(reuse){
          if(typeof window.ivtsAcceptCalRecord==='function')window.ivtsAcceptCalRecord();
          try{window.setWorkspace('operations');}catch(_){}
        }
      });
    },600);
  }
  // Stop Titration -> once the coordinator settles and RESET_STAGE becomes
  // available, offer the stage-reset chooser (left / right working position /
  // keep current). Requires a FRESH status after the click so a stale snapshot
  // can never trigger hardware motion offers.
  function initStopFlow(){
    if(window.__ivtsStopFlow)return;
    window.__ivtsStopFlow=true;
    var offering=false;
    function offerReset(statusBefore){
      if(offering)return;
      offering=true;
      var generation=rosGeneration;
      var deadline=Date.now()+5000;
      var referenceEpoch=statusBefore.stage&&statusBefore.stage.reference_epoch;
      var timer=setInterval(function(){
        if(Date.now()>deadline||generation!==rosGeneration){clearInterval(timer);offering=false;return;}
        var c=window.ivtsCoord;
        if(!c||c===statusBefore)return;
        if(!controlReady()||!c.system_active||!c.stage||!c.stage.reference_valid||c.stage.reference_epoch!==referenceEpoch||(c.calibration&&c.calibration.active)||['REFERENCE_REQUIRED','CONFIRMING_REFERENCE','STOPPED_LOCKED','ERROR','SYSTEM_OFF'].indexOf(c.state)>=0){clearInterval(timer);offering=false;return;}
        if(c.cycle_running){clearInterval(timer);offering=false;return;}
        var acts=c.allowed_actions||[];
        if(c.state!=='IDLE'||acts.indexOf('RESET_STAGE')<0)return;
        clearInterval(timer);offering=false;
        dialog({
          kicker:'STAGE',title:'滑台复位',actionLayout:'stage-ends',
          message:'滴定已停止，参考保持有效。可将滑台复位至左端或右端工作位（示教轨迹的初始位置），或保持当前位置。',
          choices:[
            {label:'复位到左端',value:'LEFT'},
            {label:'复位到右端',value:'RIGHT'},
            {label:'保持当前位置',value:null,kind:'primary'}
          ]
        }).then(function(side){
          if(generation===rosGeneration&&controlReady()&&(side==='LEFT'||side==='RIGHT')){try{window.resetStage(side);}catch(_){}}
        });
      },500);
    }
    var orig=window.stopTitration;
    if(typeof orig==='function'&&!orig.__ivtsWrapped){
      var wrapped=function(){
        var before=window.ivtsCoord;
        var wasRun=before&&(before.cycle_running||before.cycle_paused||['TITRATING','MANUAL_TITRATING','INSPECT_SAMPLE','MANUAL_INSPECT','POST_WAIT','POST_SAMPLE_WAIT'].indexOf(before.state)>=0);
        var requested=orig();
        if(requested&&wasRun&&before.stage&&before.stage.reference_valid&&!(before.calibration&&before.calibration.active))offerReset(before);
      };
      wrapped.__ivtsWrapped=true;
      window.stopTitration=wrapped;
    }
  }
  function boot(){init('pump-forward-hold');init('pump-titrate-hold');syncAllStop();initRosPill();initReadinessCollapse();installDialogs();initCalViewport();initContractChips();initReadinessGate();initConnectWatchdog();initDebugMode();initRefSelect();initEndpointPick();initCalReuseNotice();initStopFlow();initI18n();}
  if(document.readyState!=='loading')boot();else document.addEventListener('DOMContentLoaded',boot);
})();
<\/script>
`;

const finalHtml = refinedHtml.includes('</body>')
  ? refinedHtml.replace('</body>', () => `${HOLD_SCRIPT}</body>`)
  : refinedHtml + HOLD_SCRIPT;

export default function App() {
  return (
    <iframe
      title="IVTS 光学滴定控制台"
      srcDoc={finalHtml}
      className="fixed inset-0 w-full h-full border-0"
    />
  );
}
