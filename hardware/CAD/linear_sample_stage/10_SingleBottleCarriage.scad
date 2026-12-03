// ============================================================
// 直线样品滑台 - 零件 #10: 单瓶窄滑台托座 Single Bottle Carriage v3
// v3修正:
//   - 宽度缩到82mm, 光轴中心全局Y=±32
//   - 试剂瓶参数 VOD=22.5,VH=74, 滴定无盖
//   - 外形92×82, 适配310打印盘
// 打印: 平放, 无支撑
// ============================================================
$fn = 48;

car_x = 92;
car_y = 82;
car_t = 5;                    // 滑台托座减薄: 原6mm -> 5mm

bottle_d = 22.5;
bottle_clear = 0.9;
seat_d = bottle_d + bottle_clear;
seat_depth = 3.0;
mag_window_d = 17;

// 装配时car_y0=-41, local 9/73 => global -32/+32
rail_slide_ys = [9, car_y - 9];
rail_clear_d = 9.7;           // Ø8光轴滑动孔加大1mm, 降低打印误差导致的滑动阻力
rail_boss_w = 12;
rail_boss_h_neg = 12;         // -Y导轨凸台: 全高12mm
rail_boss_h_pos = 12;         // +Y导轨凸台: 全高12mm, 与-Y光轴孔同高

rack_pad_w = 8;
rack_mount_d = 2.8;
rack_mount_xs = [24, car_x-24];

module single_bottle_carriage() {
    difference() {
        union() {
            cube([car_x, car_y, car_t]);
            // -Y导轨凸台
            translate([0, rail_slide_ys[0]-rail_boss_w/2, car_t]) cube([car_x, rail_boss_w, rail_boss_h_neg]);
            // +Y导轨凸台: 降低避开小齿轮
            translate([0, rail_slide_ys[1]-rail_boss_w/2, car_t]) cube([car_x, rail_boss_w, rail_boss_h_pos]);
            translate([0, car_y-rack_pad_w, car_t]) cube([car_x, rack_pad_w, 4]);

            translate([car_x/2, car_y/2, car_t])
                difference() {
                    cylinder(d=seat_d+6, h=seat_depth, $fn=64);
                    translate([0,0,-0.5]) cylinder(d=seat_d, h=seat_depth+1, $fn=64);
                }
        }

        translate([car_x/2, car_y/2, car_t-seat_depth])
            cylinder(d=seat_d, h=seat_depth+2, $fn=64);
        translate([car_x/2, car_y/2, -1])
            cylinder(d=mag_window_d, h=car_t+2, $fn=48);
        // -Y光轴滑动孔
        translate([-1, rail_slide_ys[0], car_t+rail_boss_h_neg/2]) rotate([0,90,0])
            cylinder(d=rail_clear_d, h=car_x+2, $fn=32);
        // +Y光轴滑动孔
        translate([-1, rail_slide_ys[1], car_t+rail_boss_h_pos/2]) rotate([0,90,0])
            cylinder(d=rail_clear_d, h=car_x+2, $fn=32);
        for (x = rack_mount_xs)
            translate([x, car_y-5, -1]) cylinder(d=rack_mount_d, h=car_t+8, $fn=16);
    }
}

single_bottle_carriage();

// 说明:
// - 装配时托座Y=-41, 瓶中心在全局Y=0。
// - 单瓶托座中心移动到X=226时, 瓶底窗口正对磁力搅拌中心。
