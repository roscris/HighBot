// ============================================================
// 直线样品滑台 - 零件 #4: 28BYJ驱动小齿轮 Pinion v3 LEGACY
// v3说明: 当前装配改用16号一体延长轴齿轮以外移电机；本短齿轮只保留给近端直驱旧方案。
// 用途:
//   - 直接安装在28BYJ-48短输出轴上, 不再串联主动辊/联轴杆
//   - 总厚度≤8.5mm, 适配用户实测8.5mm传动轴长度
// 打印: 平放, 100%或高填充
// ============================================================
$fn = 48;

gear_teeth = 14;
root_d = 16.8;              // 齿顶外径比旧版小1mm, 给齿条/支架留更多装配余量
tooth_h = 2.0;
gear_t = 6.5;               // 齿条宽度8mm - 1.5mm = 6.5mm, 齿轮略窄于齿条
hub_d = 12;
hub_t = 7.5;                // 齿轮体6.5mm已够D轴插入, 额外1mm给顶丝区域
// 参考传送带01主动辊的28BYJ扁位孔参数
motor_shaft_d = 5;   // 28BYJ-48常见5mm扁位输出轴
shaft_flat = 3;      // 扁位宽度; 若实物偏紧, 打印后少量修整
tol = 0.18;          // D轴孔打印公差, 尽量紧配
set_screw_d = 2.2;  // 可选M2自攻顶丝pilot

module gear_tooth(a) {
    rotate([0,0,a])
        translate([root_d/2 - 0.2, -1.0, 0])
            cube([tooth_h + 1.2, 2.0, gear_t]);
}

module pinion_gear() {
    difference() {
        union() {
            cylinder(d=root_d, h=gear_t, $fn=64);
            for (i=[0:gear_teeth-1])
                gear_tooth(i*360/gear_teeth);
            translate([0,0,gear_t]) cylinder(d=hub_d, h=hub_t-gear_t, $fn=48);
        }
        // 28BYJ-48扁位D形轴孔; 与传送带01主动辊保持同一建模方式
        difference() {
            translate([0,0,-1]) cylinder(d=motor_shaft_d + tol, h=hub_t+2, $fn=32);
            translate([shaft_flat/2, -motor_shaft_d, -2]) cube([motor_shaft_d, motor_shaft_d*2, hub_t+4]);
        }
        // 顶丝pilot孔
        translate([0,0,gear_t + 0.5])
            rotate([90,0,0]) cylinder(d=set_screw_d, h=hub_d+4, center=true, $fn=16);
    }
}

pinion_gear();

// 说明:
// - 适配8.5mm短输出轴: 只装这一只小齿轮, 不再在轴上串联主动辊/联轴器。
// - 顶丝孔可用M2自攻或热熔螺母加强
