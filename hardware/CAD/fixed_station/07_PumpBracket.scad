// ============================================================
// 龙门架 - G7: 泵固定座 (Pump Bracket)
// 匹配CJLP19水平放置:
//   电机在左(X小端), 泵头在右
// ★ 管嘴朝上 (顶面出水)
//   电线从电机侧面上下引出
// ★ 电机底部有凸起 → 底板电机侧内垫高11mm (3原+8增)
// ★ 泵从上方直接放入, 壁比泵高7mm自然包裹
// ★ 底面M3自攻孔×4 (螺丝从顶板下方Ø3.4通孔穿过→拧入泵座Ø2.5)
// ★ 实测泵高30mm, 宽24mm, 固定座总高39.5mm
// 需要1个
// ============================================================
$fn = 24;

pump_head_len  = 24;
pump_head_w    = 24;    // ★ 实测泵宽度 24mm (原29.5修正)
pump_head_h    = 30;    // ★ 实测泵高度 30mm
pump_motor_d   = 12;    pump_motor_len = 14.5;
pump_total_len = pump_head_len + pump_motor_len; // 38.5mm
pump_port_d    = 3.5;   pump_port_gap = 8;

wall_x = 2.5;  // X方向壁厚
wall_y = 1.25;  // Y方向壁厚
tol = 0.5;
ix = pump_total_len + tol;  // ~39mm
iy = pump_head_w + tol;     // ~24.5mm
ox = ix + wall_x*2;         // ~44mm
oy = iy + wall_y*2;         // ~27mm
h = pump_head_h + wall_x + 7;  // ★ 30 + 2.5 + 7 = 39.5mm

// 电机底部凸起垫高 (★ 加高8mm: 3原+8=11mm)
motor_pad_h = 11;   // ★ 从3mm增加到11mm
motor_pad_len = pump_motor_len + tol;  // 覆盖电机区域

module pump_bracket() {
    difference() {
        cube([ox, oy, h]);

        // 泵体槽 (从顶部放入, 无遮挡)
        translate([wall_x, wall_y, wall_x])
            cube([ix, iy, h]);

        // ★ 电机让位缺口 (X小端侧壁开口, 电机+电线伸出)
        translate([-1, oy/2 - pump_motor_d/2 - 1, wall_x])
            cube([wall_x + 2, pump_motor_d + 2, h]);

        // ★ 底面M3自攻孔×4 (Ø2.5)
        for (dx = [8, ox-8])
            for (dy = [6, oy-6])
                translate([dx, dy, -1])
                    cylinder(d=2.5, h=wall_x + 2, $fn=16);
    }

    // ★ 电机底部垫高台 (11mm高, 补偿电机底部凸起)
    translate([wall_x, wall_y, wall_x])
        cube([motor_pad_len, iy, motor_pad_h]);
}

pump_bracket();

// === 说明 ===
// ~44×27×39.5mm
// 泵从上方直接放入: 开口无遮挡
// 壁比泵高7mm, 自然包裹泵体防止位移
// ★ 电机底部凸起 → 内底垫高11mm (原3mm+增8mm)
// ★ 底面M3自攻孔×4 (Ø2.5)
//   螺丝路径: 从顶板下方Ø3.4通孔穿过 → 拧入泵座底面Ø2.5自攻孔
// 需要1个
