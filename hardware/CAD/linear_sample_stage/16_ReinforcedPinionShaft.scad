// ============================================================
// 直线样品滑台 - 零件 #16: 一体延长轴齿轮 Extended Drive Gear v6
// 用途:
//   - 20齿齿轮与4mm节距齿条啮合, Ø6桥接杆把28BYJ推到+Y外侧
//   - 修正旧版将节圆误作根圆造成的顶齿干涉
//   - 齿轮端用短锥肩过渡到Ø6; 电机端用45°锥肩过渡到Ø12毂
//   - 加长锥形过渡降低粗细交界的应力集中和断裂风险
// 打印: 轴线竖直, 齿轮朝下; 建议5道以上外壁、50%填充、PETG/韧性PLA
// ============================================================
$fn = 64;

circular_pitch = 4.0;
gear_teeth = 20;
module_m = circular_pitch / PI;
pitch_d = module_m * gear_teeth;       // ≈25.46
root_d = pitch_d - 2.5 * module_m;      // ≈22.28, 不再把节圆当根圆
outer_d = pitch_d + 2 * module_m;       // ≈28.01
gear_t = 6.5;
tooth_tangential_w = 2.0;

bridge_d = 6.0;
bridge_len = 25.5;
gear_shoulder_len = 1.5;                // 必须在托盘耳片Y=49前收至Ø6
motor_transition_len = 3.0;             // 45°自支撑锥面: Ø6平滑增至Ø12
motor_hub_d = 12.0;
motor_hub_len = 12.0;
total_len = gear_t + bridge_len + motor_hub_len;

motor_shaft_d = 5;
shaft_flat = 3;
tol = 0.18;
d_socket_depth = 8.2;
socket_chamfer_h = 0.8;

module rack_gear_tooth(a) {
    // 梯形近似齿: 根部位于root_d, 齿顶位于outer_d, 比旧矩形齿减少顶齿冲击
    tooth_h = (outer_d-root_d)/2;
    rotate([0,0,a])
        translate([root_d/2-0.15, -tooth_tangential_w/2, 0])
            linear_extrude(height=gear_t)
                polygon(points=[
                    [0,0],
                    [0,tooth_tangential_w],
                    [tooth_h,tooth_tangential_w*0.68],
                    [tooth_h,tooth_tangential_w*0.32]
                ]);
}

module extended_drive_gear() {
    difference() {
        union() {
            cylinder(d=root_d, h=gear_t, $fn=64);
            for (i=[0:gear_teeth-1])
                rack_gear_tooth(i*360/gear_teeth);

            // 齿轮背面短锥肩: 从根圆平滑收至Ø6, 避免Ø22→Ø6直角断面
            translate([0,0,gear_t])
                cylinder(d1=root_d, d2=bridge_d, h=gear_shoulder_len, $fn=64);
            translate([0,0,gear_t])
                cylinder(d=bridge_d, h=bridge_len, $fn=48);

            // 电机端锥肩位于限位耳之后, Ø6→Ø12不再形成悬空直角台阶
            translate([0,0,gear_t+bridge_len-motor_transition_len])
                cylinder(d1=bridge_d, d2=motor_hub_d, h=motor_transition_len, $fn=48);
            translate([0,0,gear_t+bridge_len])
                cylinder(d=motor_hub_d, h=motor_hub_len, $fn=48);
        }

        // +Y端D形盲孔, 保留0.8mm导入倒角; 按实物28BYJ轴轻微修整
        difference() {
            translate([0,0,total_len-d_socket_depth])
                cylinder(d=motor_shaft_d+tol, h=d_socket_depth+1, $fn=32);
            translate([shaft_flat/2, -motor_shaft_d, total_len-d_socket_depth-1])
                cube([motor_shaft_d, motor_shaft_d*2, d_socket_depth+3]);
        }
        translate([0,0,total_len-socket_chamfer_h])
            cylinder(d1=motor_shaft_d+tol, d2=motor_shaft_d+tol+1.2, h=socket_chamfer_h+0.1, $fn=32);
    }
}

extended_drive_gear();

// 装配说明:
// - 总装轴心X=226、Z≈33.6; 齿轮段位于齿条宽度Y=39..49内。
// - Ø6桥接杆保持与托盘限位耳的间隙, 电机端由锥肩平滑连接Ø12毂。
// - 打印后检查D孔与实物轴形状, 不要硬压; 必要时先打印短孔规验证尺寸。
