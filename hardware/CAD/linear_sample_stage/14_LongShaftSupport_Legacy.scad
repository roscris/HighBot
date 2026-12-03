// ============================================================
// 直线样品滑台 - 零件 #14: Ø6打印轴滑动支撑座 Drive Shaft Support v2
// 用途:
//   - 支撑16号一体延长轴齿轮的Ø6桥接杆, 缩短悬臂并减小根部摆动
//   - 安装到15号侧边电机安装板, 轴线全局X=226、Z≈33.6
//   - 保留两孔12mm孔距和M3通孔, 可继续使用M3自攻螺丝
//   - 支撑孔放在Y=62..68附近, 越过托盘限位耳Y=49..59
// 打印: 平放, 建议5道外壁、50%填充; Ø6孔打印后轻微铰磨
// ============================================================
$fn = 48;

base_x = 28;
base_y = 22;
base_t = 5;
post_w = 16;
post_t = 6;
shaft_d = 6.4;                 // Ø6打印轴滑动余量, 不夹紧旋转轴
shaft_z = 25.6;                // 装到15号板顶面Z=8后, 全局轴心Z≈33.6
post_h = shaft_z + 8;
mount_d = 3.4;                 // M3通孔; 螺丝拧入15号板Ø2.6 pilot孔

module drive_shaft_support() {
    difference() {
        union() {
            cube([base_x, base_y, base_t]);
            translate([base_x/2-post_w/2, base_y-post_t, 0])
                cube([post_w, post_t, post_h]);
            // 双侧三角筋, 支撑旋转轴径向载荷
            for (sx=[-1,1])
                translate([base_x/2 + sx*4, base_y-post_t-0.1, base_t])
                    polyhedron(
                        points=[[0,0,0],[sx*7,0,0],[0,0,20],[0,post_t,0],[sx*7,post_t,0],[0,post_t,20]],
                        faces=[[0,1,2],[3,5,4],[0,3,4,1],[0,2,5,3],[1,4,5,2]]);
        }

        // 与旧14号相同的12mm孔距, 使用M3螺丝
        for (x=[8, base_x-8])
            translate([x, base_y/2, -1])
                cylinder(d=mount_d, h=base_t+2, $fn=16);

        // Ø6桥接杆滑动孔, 沿Y方向; 无夹紧缝, 避免夹死旋转轴
        translate([base_x/2, base_y-post_t-1, shaft_z])
            rotate([-90,0,0]) cylinder(d=shaft_d, h=post_t+2, $fn=48);
    }
}

drive_shaft_support();

// 装配说明:
// - 支撑座全局原点建议X=212,Y=46,Z=8, 轴孔中心为X=226,Y≈65,Z≈33.6。
// - 两个底孔全局X=220/232,Y=57; 15号板对应开Ø2.6 M3自攻pilot孔。
// - 孔内可涂少量PTFE干性润滑剂; 先轻微打磨16号Ø6轴, 确保自由旋转且无明显摆动。
