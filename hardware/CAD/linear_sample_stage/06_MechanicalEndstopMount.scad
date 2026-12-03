// ============================================================
// 直线样品滑台 - 零件 #6: 纯机械限位挡块 Mechanical End Stop v6
// 用途:
//   - 替代微动开关, 不占用GPIO引脚
//   - 外形按总装预览里的简化限位块: 底板 + 竖直挡块 + 后侧低台阶
//   - 左右各一个, 固定在底座+Y外伸耳上
//   - 挡块在齿条外侧(Y=50..60全局)用X向端面挡住托盘加强耳片
// 打印: 平放, 无支撑; 撞击面可贴TPU/硅胶垫
// ============================================================
$fn = 32;

base_x = 32;
base_y0 = -6;                 // 装配到Y=55时覆盖全局Y=49..75
base_y = 26;
base_t = 4;
mount_y = 10;                 // 装配后全局Y=65, 对齐底座安装孔

stop_w = 8;                   // X方向挡块厚度
stop_y0 = -5;                 // 装配后全局Y=50, 避开齿条Y=41..49
stop_y = 10;                  // 装配后全局Y=50..60
stop_h = 18;                  // 装配后全局Z=10..28, 覆盖托盘耳片Z=17..28
rear_step_y = 13;             // 预览里的后侧低台阶, 用于加强但不做斜三角肋
rear_step_h = 5;
left_stop_x = 2;              // 装配到X=-20时, 左挡块X=-18..-10
right_stop_x = 22;            // 右端为左端镜像: 装配到X=440时, 右挡块X=462..470

base_mount_d = 2.6;           // M3×10自攻pilot孔, 底座外伸耳Ø3.4通孔穿过
pad_d = 3.2;                  // 可选软垫固定孔

module mechanical_end_stop(left_stop=true) {
    bx = left_stop ? left_stop_x : right_stop_x;
    difference() {
        union() {
            // 安装底板: 孔位对应底座外伸耳新位置, 左右限位座各向外侧挪动10mm
            translate([0, base_y0, 0]) cube([base_x, base_y, base_t]);
            // 预览里的竖直硬挡块
            translate([bx, stop_y0, base_t]) cube([stop_w, stop_y, stop_h]);
            // 预览里的后侧低台阶, 不再使用排版里那种三角翼片
            translate([bx, stop_y0 + stop_y - 0.1, base_t]) cube([stop_w, rear_step_y, rear_step_h]);
        }

        for (x=[8, base_x-8])
            translate([x, mount_y, -1]) cylinder(d=base_mount_d, h=base_t+2, $fn=16);

        // 可选软垫/短螺丝固定孔, 只用于固定缓冲垫, 不作为长调节撞针
        translate([bx + stop_w/2, stop_y0-1, base_t+10])
            rotate([-90,0,0]) cylinder(d=pad_d, h=stop_y+2, $fn=16);
    }
}

// 单独打开时显示左端挡块; 右端挡块用 mechanical_end_stop(false)。
mechanical_end_stop(true);

// 说明:
// - 左端挡块装到全局X=-20,Y=55,Z=6后, 左挡块X=-18..-10。
// - 右端挡块装到全局X=440,Y=55,Z=6后, 右挡块X=462..470。
// - 左右限位座相对上一版各向外侧边缘挪动10mm。
// - 本件不接线, 不提供电信号; 程序需手动归零或低速短时撞左挡块归零。
