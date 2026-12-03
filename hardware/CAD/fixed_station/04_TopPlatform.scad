// ============================================================
// 龙门架 - G4: 顶板 (Top Platform)
// 260×200×4mm, 覆盖整个XY横梁框架
// 集成围栏 (20mm高, 横梁内侧)
// 自攻螺丝直接从顶板拧入横梁顶面
// ★ 围栏上无任何开孔, 围栏连接处也无开孔
// ============================================================
$fn = 32;

plat_w = 260;  plat_d = 200;  plat_t = 4;
pw = 15;  // 横梁/立柱宽
rail_h = 20; rail_t = 3;  // 围栏

// 设备参数
titrate_x = plat_w/2;   titrate_y = plat_d/2;
// 摄像头 PCB 30×25 (镜头居中), 销柱+顶面卡扣式支架
cam_pcb_x = 30; cam_pcb_y = 25;
cam_lens_d = 8;
// 支架底板尺寸 = PCB + 2×1.8壁 + 2×0.3容差
cam_base_w = cam_pcb_x + 4.2;    // 34.2mm (X方向)
cam_base_d = cam_pcb_y + 4.2;    // 29.2mm (Y方向)
// 摄像头支架中心 (相对滴定中心 X+50, 避免与针管座重叠)
cam_cx = titrate_x + 50;
cam_cy = titrate_y;

// 泵
pump_head_len = 24;  pump_head_w = 24;
pump_motor_len = 14.5;
pump_total_len = pump_head_len + pump_motor_len;

pump_bx = pw + 5; pump_by = pw + 5;
// ★ 泵固定座新尺寸 (宽度-5mm: wall_y=1.25)
pb_wall_x = 2.5; pb_wall_y = 1.25; pb_tol = 0.5;
pb_ox = pump_total_len + pb_tol + pb_wall_x*2;  // ~44mm
pb_oy = 24 + pb_tol + pb_wall_y*2;               // ★ ~27mm (实测泵宽24mm)

module top_platform() {
    difference() {
        union() {
            cube([plat_w, plat_d, plat_t]);
            // 集成围栏 (★ 无任何开孔, 实心围栏)
            translate([pw, pw, plat_t])
                cube([plat_w - pw*2, rail_t, rail_h]);
            translate([pw, plat_d - pw - rail_t, plat_t])
                cube([plat_w - pw*2, rail_t, rail_h]);
            translate([pw, pw, plat_t])
                cube([rail_t, plat_d - pw*2, rail_h]);
            translate([plat_w - pw - rail_t, pw, plat_t])
                cube([rail_t, plat_d - pw*2, rail_h]);
        }

        // ★ 中心滴定孔 Ø15 (只贯穿顶板4mm, 不穿透围栏!)
        translate([titrate_x, titrate_y, -1])
            cylinder(d=15, h=plat_t + 2, $fn=24);

        // ★ 摄像头改为吊装在顶板下方 → 顶板不再需要镜头孔
        //   (避免顶板、针管等结构遮挡视野，镜头朝下直视瓶口)

        // ★ 泵固定座M3通孔×4 (Ø3.4, 螺丝从顶板下方穿过→拧入泵座底面Ø2.5自攻孔)
        for (dx = [pump_bx+8, pump_bx+pb_ox-8])
            for (dy = [pump_by+6, pump_by+pb_oy-6])
                translate([dx, dy, -1])
                    cylinder(d=3.4, h=plat_t+2, $fn=16);

        // ★ 针管固定座M3通孔×2 (Ø3.4, ±12mm 在Ø15外侧)
        //   螺丝从顶板下方穿过 → 拧入针管座底面Ø2.5自攻孔
        for (dx = [-12, 12])
            translate([titrate_x + dx, titrate_y, -1])
                cylinder(d=3.4, h=plat_t+2, $fn=16);

        // ★ 摄像头叉臂连接板M3通孔×2 (Ø3.4, 螺丝穿过→拧入叉臂Ø2.5)
        //   叉臂在装配时旋转+90°, 叉臂局部X±10 → 实际Y±10; 摄像头本地+Y朝全局-X滴定中心
        for (dy = [-10, 10])
            translate([cam_cx, cam_cy + dy, -1])
                cylinder(d=3.4, h=plat_t+2, $fn=16);

        // ★ ULN2003驱动板M3自攻孔×2 (Ø2.5, 两孔均在板子左侧)
        //   实测板28×25mm, X距插针侧5mm, Y距上下侧边2mm
        //   孔位: 左下(5,2), 左上(5,23)
        uln_bx = pump_bx + pb_ox + 10;   // 泵座右侧+10mm间距
        uln_by = pump_by;
        translate([uln_bx + 5, uln_by + 2, -1])
            cylinder(d=2.5, h=plat_t+2, $fn=16);
        translate([uln_bx + 5, uln_by + 23, -1])
            cylinder(d=2.5, h=plat_t+2, $fn=16);

        // ★ 立柱固定M3通孔 (Ø3.4, 4个立柱角各2个, 螺丝从顶板穿过→拧入立柱顶面Ø2.5)
        // 立柱顶面自攻孔位置: X=3, X=12 (立柱局部坐标), Y=pw/2
        for (corner_x = [0, plat_w - pw])         // 左/右立柱
            for (corner_y = [0, plat_d - pw])     // 前/后立柱
                for (dx = [3, 12])                // 对齐立柱顶面Ø2.5孔
                    translate([corner_x + dx, corner_y + pw/2, -1])
                        cylinder(d=3.4, h=plat_t+2, $fn=16);

        // ★ 横梁固定自攻孔 (Ø2.5, 顶板从上方拧入横梁顶面)
        // X横梁 (避开立柱角区域)
        for (by = [pw/2, plat_d - pw/2])
            for (bx = [30 : 50 : plat_w - 20])
                translate([bx, by, -1])
                    cylinder(d=2.5, h=plat_t+2, $fn=16);
        // Y横梁 (避开立柱区域)
        for (bx = [pw/2, plat_w - pw/2])
            for (by = [pw + 20 : 50 : plat_d - pw - 10])
                translate([bx, by, -1])
                    cylinder(d=2.5, h=plat_t+2, $fn=16);

        // ★ 围栏已与顶板一体化(union), 围栏上无开孔, 连接处也无开孔
    }
}

top_platform();

// === 说明 ===
// 260×200×4mm (含集成围栏20mm高)
// ⚠️ 超打印行程, 建议亚克力激光切割或分段拼接
// ★ 集成围栏在横梁内侧, 壁厚3mm, 高20mm, 无任何开孔
// 开孔汇总:
//   - ★ 立柱连接Ø3.4通孔 ×8 (4角各2个, 螺丝穿过→拧入立柱顶面Ø2.5)
//   - 中心滴定孔 Ø15
//   - 泵固定座Ø3.4通孔 ×4
//   - 针管固定座Ø3.4通孔 ×2
//   - 摄像头支架Ø3.4通孔 ×2 (单臂连接板, ±10mm)
//   - ★ ULN2003驱动板Ø2.5自攻孔 ×2 (均在左侧, 与实物孔位一致)
//   - 横梁固定Ø2.5自攻孔 ~20个
// ★ 围栏完全实心, 无任何开孔或连接孔
