// ============================================================
// 龙门架打印排版 A: 顶板 + 小零件
// G4 顶板×1, G5 摄像头支架×1, G6 针管固定座×1, G7 泵固定座×1
// 打印床: 320×310mm
// ★ 顶板已集成围栏 (union), 不需要单独打印围栏
// ============================================================
$fn = 32;

// === 共享参数 ===
pw = 15;
gantry_x = 260; gantry_y = 200;
plat_w = gantry_x; plat_d = gantry_y;
platform_t = 4;
rail_h = 20; rail_t = 3;

// 摄像头 (★ v3: 叉形铰链+滑盖, 与05_摄像头支架同步)
cam_pcb_x = 30; cam_pcb_y = 25; cam_pcb_t = 1.5;
cam_lens_d = 8;
cam_corner_r = 1.5;
cam_lens_hole_d = 1.6;
cam_lens_hole_off = 9;
wall_cam = 1.8; tol_cam = 0.3;
lid_t_p = 1.5;  lid_gap_p = 5.5;
rail_depth_p = 1.2; rail_h_p = lid_t_p + 0.4;

tray_w_p  = cam_pcb_x + wall_cam*2 + tol_cam*2;
tray_d_p  = cam_pcb_y + wall_cam*2 + tol_cam*2;
tray_base_p = 2;
tray_wh_p = cam_pcb_t + lid_gap_p + lid_t_p + 0.4 + 1.0;
tab_t_p = 3;  tab_w_p = 20;  tab_h_p = 16;
tab_cz_p = tray_base_p + tray_wh_p / 2;

fork_gap_p = tray_w_p + tab_t_p*2 + 1;
fork_wall_p = 3; fork_w_p = fork_gap_p + fork_wall_p*2;
plate_d_p = 30; plate_h_p = 3;
arm_h_p = 25; arm_d_p = 24; pivot_up_p = 9;
arc_r_p = 8; lock_angles_p = [0, 15, 30, 45, 60];

// 针管
luer_body_d = 10; luer_flange_d = 16; luer_flange_h = 3;
luer_barb_d = 5; needle_hub_d = 5;

// 泵
pump_head_len = 24; pump_head_w = 24; pump_head_h = 30;  // ★ 实测泵高度 30mm
pump_motor_d = 12; pump_motor_len = 14.5;
pump_total_len = pump_head_len + pump_motor_len;

// 顶板内部坐标
titrate_x = plat_w / 2;
titrate_y = plat_d / 2;
cam_cx = titrate_x + 50;
cam_cy = titrate_y;

// 泵固定座位置 (与装配预览一致)
pb_wall = 2.5; pb_tol = 0.5;
pb_ox = pump_total_len + pb_tol + pb_wall*2;
pb_oy = 24 + pb_tol + 1.25*2;   // ★ 实测泵宽24mm, ~27mm
pump_bx = pw + 5;
pump_by = pw + 5;


// ========== G4 顶板 (含集成围栏) ==========
module top_platform() {
    difference() {
        union() {
            cube([plat_w, plat_d, platform_t]);
            // 集成围栏 (横梁内侧, 高rail_h)
            translate([pw, pw, platform_t])
                cube([plat_w - pw*2, rail_t, rail_h]);
            translate([pw, plat_d - pw - rail_t, platform_t])
                cube([plat_w - pw*2, rail_t, rail_h]);
            translate([pw, pw, platform_t])
                cube([rail_t, plat_d - pw*2, rail_h]);
            translate([plat_w - pw - rail_t, pw, platform_t])
                cube([rail_t, plat_d - pw*2, rail_h]);
        }

        // 中心滴定孔 Ø15 (只贯穿顶板, 不穿围栏)
        translate([titrate_x, titrate_y, -1])
            cylinder(d=15, h=platform_t + 2, $fn=24);

        // 泵固定座M3通孔×4 (Ø3.4, 螺丝从下方穿过→拧入泵座Ø2.5自攻孔)
        for (dx = [pump_bx + 8, pump_bx + pb_ox - 8])
            for (dy = [pump_by + 6, pump_by + pb_oy - 6])
                translate([dx, dy, -1])
                    cylinder(d=3.4, h=platform_t+2, $fn=16);

        // 针管固定座M3通孔×2
        for (dx = [-12, 12])
            translate([titrate_x + dx, titrate_y, -1])
                cylinder(d=3.4, h=platform_t+2, $fn=16);

        // ★ 摄像头叉臂连接板M3通孔×2 (Ø3.4, Y±10, 旋转-90°后)
        for (dy = [-10, 10])
            translate([cam_cx, cam_cy + dy, -1])
                cylinder(d=3.4, h=platform_t+2, $fn=16);

        // ★ ULN2003驱动板M3自攻孔×2 (Ø2.5)
        uln_bx = pump_bx + pb_ox + 10;
        uln_by = pump_by;
        translate([uln_bx + 5, uln_by + 2, -1])
            cylinder(d=2.5, h=platform_t+2, $fn=16);
        translate([uln_bx + 5, uln_by + 23, -1])
            cylinder(d=2.5, h=platform_t+2, $fn=16);

        // ★ 立柱固定M3通孔 (Ø3.4, 4角各2个)
        for (corner_x = [0, plat_w - pw])
            for (corner_y = [0, plat_d - pw])
                for (dx = [3, 12])
                    translate([corner_x + dx, corner_y + pw/2, -1])
                        cylinder(d=3.4, h=platform_t+2, $fn=16);

        // 横梁固定自攻孔
        for (by = [pw/2, plat_d - pw/2])
            for (bx = [30 : 50 : plat_w - 20])
                translate([bx, by, -1])
                    cylinder(d=2.5, h=platform_t+2, $fn=16);
        for (bx = [pw/2, plat_w - pw/2])
            for (by = [pw + 20 : 50 : plat_d - pw - 10])
                translate([bx, by, -1])
                    cylinder(d=2.5, h=platform_t+2, $fn=16);

        // ★ 围栏无开孔, 连接处也无开孔
    }
}

// ========== G5a 摄像头叉臂 (连接板朝下打印) ==========
module cam_fork_print() {
    difference() {
        union() {
            translate([-fork_w_p/2, -plate_d_p/2, 0])
                cube([fork_w_p, plate_d_p, plate_h_p]);
            translate([-fork_w_p/2, -arm_d_p/2, -arm_h_p])
                cube([fork_wall_p, arm_d_p, arm_h_p]);
            translate([fork_w_p/2 - fork_wall_p, -arm_d_p/2, -arm_h_p])
                cube([fork_wall_p, arm_d_p, arm_h_p]);
        }
        for (dx = [-10, 10])
            translate([dx, 0, -0.1])
                cylinder(d=2.5, h=plate_h_p+0.2, $fn=16);
        for (sx = [-1, 1])
            translate([sx * (fork_w_p/2 - fork_wall_p/2), 0, -arm_h_p + pivot_up_p])
                rotate([0, 90, 0])
                    cylinder(d=2.5, h=fork_wall_p + 2, center=true, $fn=16);
        translate([fork_w_p/2 - fork_wall_p/2, 0, -arm_h_p + pivot_up_p])
            rotate([0, 90, 0])
                for (a = lock_angles_p)
                    translate([arc_r_p * sin(a), arc_r_p * cos(a), 0])
                        cylinder(d=3.4, h=fork_wall_p + 2, center=true, $fn=16);
    }
}

// ========== G5b 摄像头托架 (底板朝下, 4面墙+导轨+线缆缺口) ==========
module cam_tray_print() {
    slot_w = cam_pcb_x + tol_cam*2;
    slot_d = cam_pcb_y + tol_cam*2;
    peg_r = cam_corner_r - 0.15;
    pin_d = cam_lens_hole_d - 0.2;
    rail_z = tray_base_p + cam_pcb_t + lid_gap_p;
    cable_w = 8;
    cable_off_x = cam_pcb_x/2 - 9.6;
    difference() {
        union() {
            translate([-tray_w_p/2, -tray_d_p/2, 0]) cube([tray_w_p, tray_d_p, tray_base_p]);
            translate([-tray_w_p/2, -tray_d_p/2, 0]) cube([tray_w_p, wall_cam, tray_base_p+tray_wh_p]);
            translate([-tray_w_p/2, -tray_d_p/2, 0]) cube([wall_cam, tray_d_p, tray_base_p+tray_wh_p]);
            translate([tray_w_p/2-wall_cam, -tray_d_p/2, 0]) cube([wall_cam, tray_d_p, tray_base_p+tray_wh_p]);
            translate([-tray_w_p/2, tray_d_p/2-wall_cam, 0]) cube([tray_w_p, wall_cam, tray_base_p+tray_wh_p]);
            translate([-tray_w_p/2-tab_t_p, -tab_w_p/2, 0]) cube([tab_t_p, tab_w_p, tab_h_p]);
            translate([tray_w_p/2, -tab_w_p/2, 0]) cube([tab_t_p, tab_w_p, tab_h_p]);
        }
        translate([-(cam_lens_d+3)/2, -(cam_lens_d+3)/2, -0.1]) cube([cam_lens_d+3, cam_lens_d+3, tray_base_p+0.2]);
        translate([-slot_w/2, -slot_d/2, tray_base_p]) cube([slot_w, slot_d, cam_pcb_t+lid_gap_p+0.1]);
        translate([cable_off_x-cable_w/2, -tray_d_p/2-0.1, tray_base_p]) cube([cable_w, wall_cam+0.2, cam_pcb_t+lid_gap_p+0.1]);
        translate([-tray_w_p/2+wall_cam-rail_depth_p, -tray_d_p/2-0.1, rail_z]) cube([rail_depth_p+0.1, tray_d_p-wall_cam+0.1, rail_h_p]);
        translate([tray_w_p/2-wall_cam-0.1, -tray_d_p/2-0.1, rail_z]) cube([rail_depth_p+0.1, tray_d_p-wall_cam+0.1, rail_h_p]);
        translate([-slot_w/2, -tray_d_p/2-0.1, rail_z]) cube([slot_w, wall_cam+0.2, rail_h_p]);
        translate([-4.4/2, tray_d_p/2-wall_cam-0.1, rail_z]) cube([4.4, 0.9+0.1, rail_h_p]);
        for (sx=[-1,1]) translate([sx*(tray_w_p/2+tab_t_p/2), 0, tab_cz_p]) rotate([0,90,0]) cylinder(d=3.4, h=tab_t_p+1, center=true, $fn=16);
        translate([tray_w_p/2+tab_t_p/2, 0, tab_cz_p]) rotate([0,90,0])
            for (a=[0,15,30,45]) translate([arc_r_p*sin(a), arc_r_p*cos(a), 0]) cylinder(d=2.5, h=tab_t_p+1, center=true, $fn=12);
        translate([tray_w_p/2+tab_t_p+0.1, 0, tab_cz_p]) rotate([0,-90,0])
            translate([arc_r_p*sin(60), arc_r_p*cos(60), 0]) cylinder(d=2.5, h=tab_t_p-1.0+0.1, $fn=12);
    }
    for (dx=[-slot_w/2+tol_cam+3, slot_w/2-tol_cam-3])
        translate([dx, slot_d/2-tol_cam, tray_base_p])
            intersection() { cylinder(r=peg_r, h=cam_pcb_t, $fn=16); translate([-peg_r,-peg_r,0]) cube([peg_r*2, peg_r, cam_pcb_t]); }
    for (sx=[-cam_lens_hole_off, cam_lens_hole_off])
        translate([sx, 0, tray_base_p]) cylinder(d=pin_d, h=cam_pcb_t, $fn=12);
}

// ========== G5c 摄像头滑盖 (全实心, 平放打印) ==========
module cam_lid_print() {
    slot_w = cam_pcb_x + tol_cam*2;
    lid_rail_w = rail_depth_p - 0.2;
    lid_total_w = slot_w + lid_rail_w*2;
    lid_d = cam_pcb_y + tol_cam*2 - 0.5;
    translate([-lid_total_w/2, -lid_d/2, 0]) cube([lid_total_w, lid_d, lid_t_p]);
    translate([-4, -lid_d/2-5, 0]) cube([8, 5, lid_t_p]);
    translate([-2, lid_d/2, 0]) cube([4, 0.6, lid_t_p]);
}

// ========== G6 针管固定座 ==========
module needle_holder() {
    hw = 30; hd = 20; hh = 25; bot_t = 3;
    flange_seat_z = hh - luer_flange_h - 1;
    difference() {
        translate([-hw/2, -hd/2, 0]) cube([hw, hd, hh]);
        translate([0, 0, bot_t])
            cylinder(d=luer_body_d + 1.4, h=hh - bot_t + 1, $fn=32);  // ★ 扩大1mm
        translate([0, 0, flange_seat_z])
            cylinder(d=16 + 0.6, h=luer_flange_h + 2, $fn=32);
        translate([0, 0, hh - 0.1])
            cylinder(d=luer_barb_d + 1, h=3, $fn=24);
        translate([0, 0, -1])
            cylinder(d=needle_hub_d + 1, h=bot_t + 1.5, $fn=24);
        for (dx = [-12, 12])
            translate([dx, 0, -1])
                cylinder(d=2.5, h=10, $fn=16);
    }
}

// ========== G7 泵固定座 (★ 泵宽24mm, 垫高11mm, 总高39.5mm) ==========
module pump_bracket() {
    wall_x = 2.5; wall_y = 1.25; tol = 0.5;
    ix = pump_total_len + tol;
    iy = 24 + tol;               // ★ 实测泵宽24mm
    ox = ix + wall_x*2; oy = iy + wall_y*2;  // ~27mm
    h = pump_head_h + wall_x + 7;  // 30+2.5+7=39.5mm
    motor_pad_h = 11;            // ★ 3原+8增=11mm
    motor_pad_len = pump_motor_len + tol;
    difference() {
        cube([ox, oy, h]);
        translate([wall_x, wall_y, wall_x]) cube([ix, iy, h]);
        translate([-1, oy/2 - pump_motor_d/2 - 1, wall_x])
            cube([wall_x + 2, pump_motor_d + 2, h]);
        for (dx = [8, ox-8])
            for (dy = [6, oy-6])
                translate([dx, dy, -1])
                    cylinder(d=2.5, h=wall_x + 2, $fn=16);
    }
    translate([wall_x, wall_y, wall_x])
        cube([motor_pad_len, iy, motor_pad_h]);
}


// ═══════════════════════════════════════════
// ★ 排版布局 A (打印床: 320×310mm)
//
// 布局 (俯视):
//   ┌──────────────────────────────────────┐ 310
//   │                                      │
//   │  ┌── 顶板 260×200mm ──────────┐      │
//   │  │  (含集成围栏, 底板朝下)     │      │
//   │  │                            │      │
//   │  └────────────────────────────┘      │
//   │                                      │
//   │  [叉臂]  [托架]  [滑盖] [针管] [泵]  │
//   └──────────────────────────────────────┘
//                320mm
// ═══════════════════════════════════════════

// G4 顶板 (底板朝下, 围栏朝上)
translate([0, 0, 0])
    top_platform();

// G5a 叉臂 (连接板贴床, 叉臂朝上, 需支撑)
translate([fork_w_p/2 + 5, plat_d + 20 + plate_d_p/2, plate_h_p])
    rotate([180, 0, 0])
        cam_fork_print();

// G5b 托架 (底板朝下, 凸耳悬空需支撑)
translate([fork_w_p + 20 + tray_w_p/2 + tab_t_p, plat_d + 20 + tray_d_p/2, 0])
    cam_tray_print();

// G5c 滑盖 (平放, 无需支撑)
translate([fork_w_p + tray_w_p + 2*tab_t_p + 40, plat_d + 20, 0])
    cam_lid_print();

// G6 针管固定座 (底面朝下)
translate([fork_w_p + tray_w_p + 2*tab_t_p + 85, plat_d + 25, 0])
    needle_holder();

// G7 泵固定座 (底面朝下)
translate([fork_w_p + tray_w_p + 2*tab_t_p + 130, plat_d + 15, 0])
    pump_bracket();


// === 打印参数建议 ===
// 层高: 0.2mm
// 填充: 30%
// 材料: PLA
// 支撑: 叉臂(叉壁悬空)和托架(凸耳悬空)需要支撑
// 预计用时: ~5-6小时
// 占用: 260×(200+50)=260×250mm < 320×310 ✓

