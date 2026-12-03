// ============================================================
// 直线样品滑台 - 零件 #15: 侧边中间驱动电机安装板 Side Drive Plate v8
// v8修正:
//   - 滴定中心与主动轴统一为全局X=226, 使两端工作位置相对齿条严格对称
//   - 保持本板与01号底座连接孔不变, 继续使用M3自攻螺丝
// 用途:
//   - 承托05号倒装28BYJ电机座
//   - 16号一体延长轴齿轮从齿条啮合线延伸到电机短轴
// 打印: 平放, 无支撑; 外形130×92mm
// ============================================================
$fn = 32;

plate_x = 130;
plate_y = 92;
plate_t = 4;

base_join_y = 9.5;
join_xs = [16, 94];

// 本板全局原点X=155; 05号局部轴心X=25, 所以电机座原点local X=46
motor_mount_x = 86;                  // 两底脚孔中心的中点; 孔位local X=71/101
motor_mount_y = 64;
motor_hole_xs = [motor_mount_x-15, motor_mount_x+15];

module side_drive_plate() {
    difference() {
        cube([plate_x, plate_y, plate_t]);

        // 底座连接孔: Ø3.4通孔, M3×10从上穿过
        for (x=join_xs)
            translate([x, base_join_y, -1]) cylinder(d=3.4, h=plate_t+2, $fn=16);

        // 05号电机座安装pilot孔: M3自攻
        for (x=motor_hole_xs)
            translate([x, motor_mount_y, -1]) cylinder(d=2.6, h=plate_t+2, $fn=16);
    }
}

side_drive_plate();

// 装配说明:
// - 本板全局原点保持X=155,Y=36.5,Z=4, 与01号底座连接孔不变。
// - 05号孔local X=71/101,Y=64, 使输出轴落在全局X=226。
// - 主动轴X=226时, 对托盘工作位置X=14和X=206的齿条近端距离均为20mm。
// - 02号v9齿条两端各延长14mm后, 物理挡块位置(tray_x0=-10/230)啮合窗口内恢复3~4齿;
//   本板孔位、主动轴X=226与软件0/240坐标均不变。
