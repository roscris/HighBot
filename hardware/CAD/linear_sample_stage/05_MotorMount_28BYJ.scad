// ============================================================
// 直线样品滑台 - 零件 #5: 28BYJ倒装延长轴电机座 Motor Mount v14
// v14修正:
//   - 配合16号一体延长轴齿轮, 电机座装在15号侧板Y=64孔位
//   - 改为倒装/悬挂式: 竖直面在近端, 电机本体悬在+Y远端, 远离搅拌中心
//   - 保持shaft_z=25.6, 装到侧板Z=8后输出轴全局Z≈33.6; 配合修正后的20T齿轮节圆
// 打印: 侧放或面朝上打印; 建议50%填充
// ============================================================
$fn = 48;

foot_x = 65;                 // 底脚向+X加长, 让固定孔整体右移后仍有完整材料
foot_y = 36;                 // 加深底脚, 孔位离前面竖板更远, 方便上螺丝
foot_t = 4;

shaft_x = 25;                // 输出轴离立板左边保留25mm, 两个28BYJ耳孔都落在支撑面内
// 齿条位置计算:
//   tray_z=14, tray_t=2, rack_pad=4mm → 齿条齿根Z=20, 齿顶Z=22
//   修正后的20T齿轮节圆Ø25.46, 齿条有效节线约Z=20.9
//   shaft_z ≈ 20.9 + 12.73 = 33.6 (全局)
//   电机座底脚放在侧板上 全局Z=8, 所以 shaft_z相对 = 25.6
//   28BYJ圆壳中心相对输出轴偏约5.5mm, 绕轴转180°后圆壳在输出轴下方、线圈朝上
shaft_z = 25.6;              // 装到侧板(Z=8)后输出轴全局Z≈33.6
motor_shaft_offset_z = 5.5;

face_x = 65;
face_t = 3.2;                // 8.5mm短轴需穿过安装面, 面厚控制在约3.2mm
face_h = 51;                 // 输出轴26.3 + 偏心圆壳半径14.25 + 余量, 覆盖抬高后的28BYJ包络
face_y = 0;

// 28BYJ安装特征
ear_span = 35;               // 常见28BYJ-48两耳孔距约35mm
ear_hole_d = 2.6;            // M3自攻螺丝pilot孔, 让螺丝直接咬住打印件
shaft_clear_d = 13.0;        // 给16号Ø12电机端毂/Ø6延长杆留让位
front_boss_recess_d = 18.5;  // 电机前端圆形凸台只在电机侧浅让位
front_boss_recess_depth = 1.4;
base_hole_d = 3.4;

module motor_mount_28byj() {
    difference() {
        union() {
            // 底脚: 固定到15号侧边安装板Y=64孔位
            cube([foot_x, foot_y, foot_t]);

            // 竖直安装面: 位于近端(-Y), 电机本体/线束悬在+Y远端
            cube([face_x, face_t, face_h]);
        }

        // 底脚安装孔: M3穿过05号件, 拧入15号件pilot孔
        for (x=[25, 55])
            translate([x, 16, -1]) cylinder(d=base_hole_d, h=foot_t+3, $fn=16);

        // 不再掏空底脚下段, 保持底板为完整实心板, 避免底部缺一段影响锁螺丝强度

        // 输出轴/齿轮毂让位通孔: 小孔保留安装面强度
        translate([shaft_x, face_y-0.2, shaft_z])
            rotate([-90,0,0]) cylinder(d=shaft_clear_d, h=face_t+0.4, $fn=48);

        // 电机侧浅圆窝: 只给28BYJ前端凸台让位, 不贯穿整个安装面
        translate([shaft_x, face_t-front_boss_recess_depth, shaft_z])
            rotate([-90,0,0]) cylinder(d=front_boss_recess_d, h=front_boss_recess_depth+0.3, $fn=64);

        // 28BYJ两耳安装孔: 电机绕输出轴转180°后圆壳在轴下方
        for (dx=[-ear_span/2, ear_span/2])
            translate([shaft_x + dx, face_y-0.2, shaft_z - motor_shaft_offset_z])
                rotate([-90,0,0]) cylinder(d=ear_hole_d, h=face_t+0.4, $fn=16);
    }
}

motor_mount_28byj();

// 装配说明:
// - 竖直面前侧(-Y)为16号延长轴齿轮的齿轮/杆通道, 齿轮段留在齿条Y=41..49。
// - 28BYJ电机本体在竖直面后侧(+Y), 两个金属耳片用M3螺丝锁到竖直面; 电机随15号侧板Y=64孔位外移。
// - shaft_z=25.6: 底脚放在15号侧板(全局Z=8)后, 输出轴全局Z≈33.6, 配合修正后的齿轮节圆和齿条节线。
// - 28BYJ圆壳相对输出轴偏心约5.5mm, 绕轴转180°后圆壳在轴线下方、线圈朝上。
// - 中央只开Ø13延长杆让位孔, 不再开Ø29.5贯穿大孔, 保留安装面强度。
// - 两个28BYJ挂耳孔改为Ø2.6 M3自攻pilot孔, 不再使用Ø3.4通孔, 防止电机座松动。
