// ============================================================
// 直线样品滑台 - 零件 #12: 低矮底座拼接/防挠支撑脚 Base Support Foot v4
// 重要修正:
//   - 旧版中部“高导轨支撑柱”会与移动托盘/紫色滑台重叠, 已取消
//   - 本件不接触光轴, 只支撑底座、拼接缝和桌面间隙
//   - 高度低于托盘/光轴运动区域, 不会挡住滑台运动
// 打印: 平放, 建议40~50%填充; 根据底座平整度使用4~8个
// ============================================================
$fn = 32;

foot_x = 32;
foot_y = 18;
foot_z = 14;
mount_d = 3.4;
mount_span = 18;
relief_d = 7;                  // 底部减重/胶垫孔

module base_support_foot() {
    difference() {
        union() {
            cube([foot_x, foot_y, foot_z]);
            // 顶部浅定位凸台, 插入底板下方或贴合底板, 不进入光轴区域
            translate([3, 3, foot_z]) cube([foot_x-6, foot_y-6, 2]);
        }
        for (dx=[-mount_span/2, mount_span/2])
            translate([foot_x/2 + dx, foot_y/2, -1])
                cylinder(d=mount_d, h=foot_z+4, $fn=16);
        translate([foot_x/2, foot_y/2, -1])
            cylinder(d=relief_d, h=foot_z+4, $fn=24);
    }
}

base_support_foot();

// 说明:
// - 这是低矮底座支撑脚, 不是导轨支撑柱。
// - 它应装在底座下方或侧边拼接位置, 不允许伸到托盘/光轴运动包络内。
