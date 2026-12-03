// ============================================================
// 直线样品滑台 - 零件 #7: 85-1磁力搅拌器定位框 Stirrer Locator v3
// v3修正:
//   - 按用户要求将搅拌台旋转90°: 面板短边沿X=150, 长边沿Y=210
//   - 滑台底座保持窄宽度, 搅拌器在Y方向从底座两侧外伸
//   - 本件只做桌面/底座下方平面定位, 不夹在瓶底和搅拌器之间
// 打印: 平放; 可整体打印, 也可只打印四个角块
// ============================================================
$fn = 32;

panel_x = 150;                 // 旋转90°后: 短边沿X
panel_y = 210;                 // 长边沿Y
clearance = 1.5;
wall = 7;
frame_h = 8;
mount_d = 2.6;                  // M3×10自攻pilot孔, 01底座Ø3.4通孔穿过
mount_r = 42;                  // 与01底座安装孔一致
corner_len = 38;

module corner_block(sx, sy) {
    translate([sx*(panel_x/2 + clearance/2), sy*(panel_y/2 + clearance/2), 0])
        mirror([sx<0?1:0, 0, 0])
        mirror([0, sy<0?1:0, 0])
            union() {
                translate([0, 0, 0]) cube([wall, corner_len, frame_h]);
                translate([0, 0, 0]) cube([corner_len, wall, frame_h]);
            }
}

module stirrer_locator() {
    difference() {
        union() {
            for (sx=[-1,1])
                for (sy=[-1,1])
                    corner_block(sx, sy);

            for (a=[45,135,225,315])
                translate([mount_r*cos(a), mount_r*sin(a), 0])
                    cylinder(d=12, h=frame_h, $fn=32);
        }
        for (a=[45,135,225,315])
            translate([mount_r*cos(a), mount_r*sin(a), -1])
                cylinder(d=mount_d, h=frame_h+2, $fn=16);
    }
}

stirrer_locator();

// 说明:
// - 装在桌面或01底座下方, 让搅拌器中心对准全局X=226,Y=0。
// - 搅拌器会在Y方向超出窄底座, 这是有意设计: 滑台本体保持窄, 只保证瓶底中心对准磁场。
