// ============================================================
// 龙门架打印排版 B: 立柱 + 横梁
// G1 立柱×4, G2 X顶梁×2, G3 Y顶梁×2
// 打印床: 320×310×325mm
// ============================================================
$fn = 32;

// === 共享参数 ===
pw = 15;
pillar_h = 275;
beam_h = 15;
cut_h = pillar_h - beam_h;  // 260mm
gantry_x = 260;
gantry_y = 200;
inner_y = gantry_y - pw*2;  // 170mm


// ========== G1 立柱 ==========
module gantry_pillar() {
    difference() {
        cube([pw, pw, cut_h]);
        for (d = [pw/4, pw*3/4])
            translate([d, pw/2, -1])
                cylinder(d=2.5, h=12, $fn=16);
        for (dx = [3, 12])
            translate([dx, pw/2, cut_h-40])
                cylinder(d=2.5, h=41, $fn=16);
    }
}

// ========== G2 X方向顶梁 ==========
module x_beam() {
    difference() {
        cube([gantry_x, pw, beam_h]);
        for (end_x = [0, gantry_x - pw])
            for (dx = [3, 12])
                translate([end_x + dx, pw/2, -1])
                    cylinder(d=3.4, h=beam_h+2, $fn=16);
        for (end_x = [0, gantry_x - pw])
            translate([end_x + pw/2, -1, beam_h/2])
                rotate([-90, 0, 0])
                    cylinder(d=3.4, h=pw+2, $fn=16);
        for (bx = [30 : 50 : gantry_x - 20])
            translate([bx, pw/2, beam_h - 8])
                cylinder(d=2.5, h=9, $fn=16);
    }
}

// ========== G3 Y方向顶梁 ==========
module y_beam() {
    difference() {
        cube([pw, inner_y, beam_h]);
        translate([pw/2, -1, beam_h/2])
            rotate([-90, 0, 0])
                cylinder(d=2.5, h=41, $fn=16);
        translate([pw/2, inner_y-40, beam_h/2])
            rotate([-90, 0, 0])
                cylinder(d=2.5, h=41, $fn=16);
        for (by = [20 : 50 : inner_y - 10])
            translate([pw/2, by, beam_h - 8])
                cylinder(d=2.5, h=9, $fn=16);
    }
}


// ═══════════════════════════════════════════
// ★ 排版布局 B (打印床: 320×310×325mm)
//
// 布局 (俯视):
//   ┌──────────────────────────────────────┐ 310
//   │ [X梁1  260×15mm  横放]               │
//   │ [X梁2  260×15mm  横放]               │
//   │                                      │
//   │ [Y梁1  15×170]  [Y梁2  15×170]       │
//   │                                      │
//   │ [柱1] [柱2] [柱3] [柱4]  ← 竖立      │
//   │ 15×15  各间距10mm                    │
//   └──────────────────────────────────────┘
//                320mm
//
// Z高度: 立柱260mm < 325mm ✓
// X宽度: X横梁260mm < 320mm ✓
// Y深度: 25+10+170+10+15 = 230mm < 310mm ✓
// ═══════════════════════════════════════════

// G2 X横梁×2 (横放, 15mm面朝下)
translate([0, 0, 0])
    x_beam();
translate([0, 25, 0])
    x_beam();

// G3 Y横梁×2 (横放, 15mm面朝下)
translate([0, 55, 0])
    y_beam();
translate([25, 55, 0])
    y_beam();

// G1 立柱×4 (竖立打印, 15×15底面)
for (i = [0:3])
    translate([i * 25, 240, 0])
        gantry_pillar();


// === 打印参数建议 ===
// 层高: 0.2mm
// 填充: 50% (立柱和横梁需要结构强度)
// 材料: PLA
// 支撑: 无 (全部可直接打印)
// 预计用时: ~8-10小时 (主要是立柱高度260mm)
//
// 占用空间:
//   X: 260mm (X横梁)
//   Y: 255mm (横梁40 + 间距15 + Y梁170 + 间距15 + 立柱15)
//   Z: 260mm (立柱高度)
//   全部 < 320×310×325 ✓
