// ============================================================
// 直线样品滑台 - 零件 #11: 完整装配预览 Assembly Preview v14
// 不打印: 500mm光轴 + 28BYJ倒装电机座/16号一体延长轴传动空间检查
//
// v14重点修复:
//   - 同步02号v9托盘: 一体齿条两端各延长14mm(232→260)。机械行程240mm大于
//     原齿条232mm, 托盘压到挡块(tray_x0=-10/230)时小齿轮(X=226)越过齿条末齿
//     约5mm只剩单齿; 延长后挡块位置啮合窗口内恢复3~4颗整齿。
//   - 同步09号v6端部支座: 沿全长在两条Y向顶棱切1.6×10mm通长让位槽,
//     让延长段(全局Y=41..49, Z=14..22)在挡块位置从+Y支座内侧上方通过。
//   - 机械挡块/托盘耳片/软件0..240mm坐标基准完全不变。
//
// v13重点修复:
//   - 齿轮厚度5.0→6.5mm(齿条宽度8-1.5), 端部支座增高32.5→35.0
//   - shaft_z修正: rack_z+10=22, 匹配tray_t=2后齿条实际位置
//
// v12重点修复:
//   - 按打印排版B一比一还原02号托盘: 取消独立滑盖/卯槽/防脱孔, 光轴孔为半开放圆孔
//   - 半开放来自孔心高度: Ø9孔中心Z=10、导轨凸台顶面Z=14, 孔顶高出顶面约0.5mm
//
// v11重点修复:
//   - 同步02号样品托盘v7滑盖: 顶部滑盖不侵入光轴孔
//   - 预览中加入滑盖侧向凸点和卯槽内限位凹坑, 防止光轴滑动时带出滑盖
//
// v10重点修复:
//   - 保留中间传动, 让28BYJ电机退到+Y外侧, 降低对磁力搅拌中心的影响
//   - 按用户实测28BYJ输出轴有效长度8.5mm: 电机轴穿过3.2mm竖直面后直驱04号薄型小齿轮
//   - 旧版说明: 曾取消16号长连接段并改为照片中的电机在竖直面后侧(+Y)、小齿轮在前侧(-Y)
//   - 小齿轮直接啮合托盘侧齿条, 底脚孔与15号侧板Y=26近端孔位对齐
//   - 限位开关本体移到+Y外侧, 只让触发舌片进入托盘路径
//   - 清理端部支座、托盘、齿条、电机座、侧板、支撑腿重叠
// ============================================================
$fn = 48;

// ---------- 全局基准 ----------
base_x0 = -45;
base_len = 540;
base_x1 = base_x0 + base_len;
base_w = 98;
base_y0 = -base_w/2;
base_t = 4;
table_z = -103;

TITRATE_X = 226;
TITRATE_Y = 0;
CAMERA_MOUNT_X = TITRATE_X + 50;
CAMERA_MOUNT_Y = 0;              // 摄像头硬件固定在滴定点+X侧, 不移动摄像头

// 分体底座卯榫定位: 三段式底座避开X=226搅拌窗口; 左/中段伸出榫舌, 中/右段开槽
base_seg_lens = [180, 190, 170];
base_seg_x0s = [base_x0, base_x0 + base_seg_lens[0], base_x0 + base_seg_lens[0] + base_seg_lens[1]];
seam_xs = [base_seg_x0s[1], base_seg_x0s[2]];
seam_tenon_len = 18;
seam_tenon_w = 14;
seam_tenon_ys = [-27, 27];
splice_plate_inner_dx = 8;
splice_plate_outer_dx = 16;
splice_plate_edge_margin = 4;
splice_plate_len = splice_plate_inner_dx + splice_plate_outer_dx + splice_plate_edge_margin*2; // 32, 内侧边离搅拌器8mm
splice_plate_offset_x = (splice_plate_outer_dx - splice_plate_inner_dx) / 2;                  // 4, 两块鱼板向外侧偏移
splice_plate_w = 16;
splice_plate_t = 3;
splice_plate_hole_dx = (splice_plate_inner_dx + splice_plate_outer_dx) / 2;                  // 12
splice_plate_tab_len = 34;
splice_plate_tab_w = 8;
splice_plate_tab_h = 0;

// 瓶子: 当前透明试剂瓶几何, 滴定无盖
bottle_d = 22.5;
bottle_h = 74;
bottle_bottom_z = 10;
bottle_top_z = bottle_bottom_z + bottle_h;
CAMERA_TARGET_Z = bottle_bottom_z + 10;  // 固定摄像头观察瓶底/液体底部区域

// 4孔托盘: 固定摄像头在+X侧, 因此减少瓶数并加大间距, 避免相邻瓶挡住滴定瓶瓶底视线
sample_count = 4;
pitch = 64;
first_hole_x = 20;
tray_len = first_hole_x*2 + (sample_count-1)*pitch; // 232
tray_w = 82;
tray_t = 2;
tray_x0_first = TITRATE_X - first_hole_x;             // 第1孔: 206..438
tray_x0_last  = TITRATE_X - (first_hole_x + (sample_count-1)*pitch); // 第4孔: 14..246
tray_x0 = tray_x0_first;
tray_y0 = -tray_w/2;
rail_y_offsets = [-32, 32];
rail_z = 24;                         // 09号端部支座光轴中心全局Z=24, 托盘底面抬到Z=14以避开电机支撑座底脚
tray_z = rail_z - 10;                // 14: 托盘随光轴抬高, 保持局部Ø9孔中心Z=10

// 500mm光轴: 端部支座中心距500, 光轴从-24到476; 中心Z=24
left_end_x = -38;                 // 支座实体 -38..-10, 避开托盘最左X=0
right_end_x = left_end_x + 500;    // 支座实体 462..490, 避开托盘最右X=460
rod_len = (right_end_x+14) - (left_end_x+14); // 500

// 齿条/延长轴齿轮/电机: 齿轮保持在齿条啮合线, 通过一体延长杆把28BYJ推到+Y外侧, 远离磁力搅拌中心
rack_y = tray_y0 + tray_w;          // 41, 齿条紧贴托盘+Y齿条安装台表面
rack_z = tray_z + tray_t + 4;       // 20
rack_pad_w = 8;                     // 02号托盘齿条安装台宽度
rack_tooth_y_overlap = 2.0;         // 02号托盘齿向内伸入2mm, 实际齿宽为10mm(Y=39..49)
drive_gear_teeth = 20;
drive_module = 4 / PI;
direct_gear_pitch_d = drive_module * drive_gear_teeth;          // ≈25.46
direct_gear_root_d = direct_gear_pitch_d - 2.5 * drive_module;   // ≈22.28
direct_gear_outer_d = direct_gear_pitch_d + 2 * drive_module;    // ≈28.01
drive_gear_t = 6.5;
extension_rod_d = 6.0;
drive_bridge_len = 25.5;
drive_motor_hub_len = 12.0;
drive_total_len = drive_gear_t + drive_bridge_len + drive_motor_hub_len; // 44mm
shaft_x = TITRATE_X;                 // 主动轴与对称中心同轴, 距两端工作位置齿条近端均20mm
rack_pitch_z = rack_z + 0.9;         // 三角齿约在半齿高处啮合
shaft_z = rack_pitch_z + direct_gear_pitch_d/2; // ≈33.6
pinion_y0 = rack_y - rack_tooth_y_overlap + ((rack_pad_w + rack_tooth_y_overlap) - drive_gear_t)/2;
motor_face_t = 3.2;
motor_face_h = 51;                 // 光轴/托盘抬高后, 立板继续覆盖真实28BYJ偏心外壳包络
motor_shaft_offset_z = 5.5;         // 28BYJ-48输出轴不在圆壳中心; 绕轴转180°后圆壳中心=轴心−5.5mm
motor_face_y = base_y0 + base_w - 12.5 + 64 - 16; // 84.5, 05号底脚Y=16对齐15号侧板Y=64孔; 05号底脚+Y长边离15号板+Y长边8mm
motor_mount_x0 = shaft_x - 25;      // 让05号电机座输出轴local X=25落在shaft_x, 28BYJ两耳孔都落在立板内
motor_mount_y0 = motor_face_y;

side_plate_x0 = 155;                // 保持15号板与01号底座连接孔不变
side_plate_y0 = base_y0 + base_w - 12.5; // 36.5

// 机械限位挡块: 底板+Y边一体成型外伸耳用于固定纯机械挡块, 不再占用GPIO引脚
// 左右挡块安装座各向外侧边缘挪动10mm: 左座X=-20..12, 右座X=440..472
limit_stop_x0s = [-20, 440];
limit_stop_y0 = base_y0 + base_w + 6; // 55, 外伸耳Y=49..75

// 支撑腿: 4个主支撑分散在底板四角, X方向避开机械限位挡块外伸耳(X=-20..12和X=440..472)
// +Y腿Y=20, 脚Y=15..43, 与外伸耳Y=49间隔6mm; -Y腿Y=-38, 脚Y=-43..-15
leg_positions = [[50, -38], [50, 20], [395, -38], [395, 20]];

show_environment = true;
show_debug_markers = false;
show_mechanical_stops = true;     // 纯机械限位挡块: 不接线, 不占用GPIO
show_camera_cone = false;    // 默认隐藏摄像头视场透明块, 避免遮住滑台光轴槽检查

// ---------- 参考件 ----------
module stirrer_preview() {
    if (show_environment) {
        %color("RoyalBlue", 0.10)
            translate([TITRATE_X-75, -100, table_z]) cube([150, 200, 100]);
        %color("WhiteSmoke", 0.18)
            translate([TITRATE_X-75, -105, table_z+100]) cube([150, 210, 2]);
    }
    if (show_debug_markers) {
        color("Red", 0.75) translate([TITRATE_X-14, -1, table_z+102.1]) cube([28,2,1]);
        color("Red", 0.75) translate([TITRATE_X-1, -14, table_z+102.1]) cube([2,28,1]);
    }
}

module base_plate_preview() {
    difference() {
        union() {
            color("LightSteelBlue", 0.42)
                translate([base_x0, base_y0, 0]) cube([base_len, base_w, base_t]);
            // 拼缝榫舌: 打印时左/中段伸出, 中/右段开卯槽, 装配后在这里对齐
            color("LightSteelBlue", 0.50)
                for (sx=seam_xs)
                    for (ty=seam_tenon_ys)
                        translate([sx-0.01, ty-seam_tenon_w/2, 0]) cube([seam_tenon_len, seam_tenon_w, base_t]);
            // 限位开关座外伸安装耳: 从底板+Y边向外延伸, 承托06号限位座
            color("LightSteelBlue", 0.42)
            for (sx0=limit_stop_x0s)
                translate([sx0, base_y0+base_w, 0]) cube([32, limit_stop_y0 - (base_y0+base_w) + 20, base_t]);
        }
        // 搅拌器中心孔
        translate([TITRATE_X, 0, -1]) cylinder(d=72, h=base_t+3, $fn=96);
        // 支撑腿螺孔
        for (p=leg_positions)
            for (off=[[5,5],[13,13]])
                translate([p[0]+off[0], p[1]+off[1], -1]) cylinder(d=3.4, h=base_t+3, $fn=16);
        // 侧板连接孔: 底座侧为M3自攻pilot, 保留原X=155安装基准，不随主动轴右移
        for (sx=[16,94])
            translate([side_plate_x0+sx, base_y0+base_w-3, -1]) cylinder(d=2.6, h=base_t+3, $fn=16);
        // 拼接鱼板安装pilot孔: 底部鱼板Ø3.4通孔穿过后拧入底座中心线
        // 左拼缝鱼板向-X外侧偏移, 右拼缝鱼板向+X外侧偏移, 给磁力搅拌器边缘让出间隙
        for (si=[0:len(seam_xs)-1]) {
            sx = seam_xs[si];
            side = (si == 0) ? -1 : 1;
            for (gy=[0])
                for (dx=[side*splice_plate_outer_dx, -side*splice_plate_inner_dx])
                    translate([sx+dx, gy, -1]) cylinder(d=2.6, h=base_t+3, $fn=16);
        }
        // 限位开关座安装孔: 穿过外伸耳
        for (sx0=limit_stop_x0s)
            for (mx=[8,24])
                translate([sx0+mx, limit_stop_y0+10, -1]) cylinder(d=3.4, h=base_t+3, $fn=16);
        // 端部支座孔位
        for (x0=[left_end_x, right_end_x])
            for (y=rail_y_offsets)
                for (dx=[7,21])
                    translate([x0+dx, y, -1]) cylinder(d=3.4, h=base_t+3, $fn=16);
    }
    if (show_debug_markers) {
        color("DimGray", 0.55) translate([base_x0+270-0.5, base_y0, base_t+0.2]) cube([1, base_w, 0.8]);
        color("Red", 0.9) translate([TITRATE_X, 0, base_t]) cylinder(d=5, h=1, $fn=24);
        color("Green", 0.9) translate([CAMERA_MOUNT_X, CAMERA_MOUNT_Y, base_t]) cylinder(d=4, h=1, $fn=24);
    }
}

module seam_splice_plates_preview() {
    color("DimGray", 0.62)
    for (si=[0:len(seam_xs)-1]) {
        sx = seam_xs[si];
        side = (si == 0) ? -1 : 1;
        for (ty=[0])
            translate([sx + side*splice_plate_offset_x, ty, -splice_plate_t])
                difference() {
                    translate([-splice_plate_len/2, -splice_plate_w/2, 0])
                        cube([splice_plate_len, splice_plate_w, splice_plate_t]);
                    for (x=[-splice_plate_hole_dx, splice_plate_hole_dx])
                        translate([x, 0, -1]) cylinder(d=3.4, h=splice_plate_t+2, $fn=16);
                }
    }
}

module support_legs_preview() {
    color("SlateGray", 0.55)
    for (p=leg_positions) {
        difference() {
            union() {
                translate([p[0], p[1], table_z]) cube([18,18,-table_z]);
            }
            // 预览中同步13号件顶部pilot孔, 避免看起来像支撑腿挡住底板螺孔
            for (off=[[5,5],[13,13]])
                translate([p[0]+off[0], p[1]+off[1], -12]) cylinder(d=2.5, h=14, $fn=16);
        }
    }
}

module side_motor_plate_preview() {
    color("LightSlateGray", 0.34)
    difference() {
        translate([side_plate_x0, side_plate_y0, base_t]) cube([130,92,4]);
        // 底座连接孔: 外侧2个, 与base_plate_preview对应
        for (sx=[16,94])
            translate([side_plate_x0+sx, side_plate_y0+9.5, base_t-1]) cylinder(d=3.4, h=6, $fn=16);
        // 电机座安装pilot孔: local X=71/101, 使输出轴落在全局X=226
        for (sx=[71,101])
            translate([side_plate_x0+sx, side_plate_y0+64, base_t-1]) cylinder(d=2.6, h=6, $fn=16);
    }
}

module rail_preview(y) {
    color("Silver", 0.85)
        translate([left_end_x+14, y, rail_z]) rotate([0,90,0])
            cylinder(d=8, h=rod_len, $fn=32);
}

module rail_end_blocks_preview() {
    color("SlateGray", 0.62)
    for (x=[left_end_x, right_end_x])
        for (y=rail_y_offsets)
            difference() {
                translate([x, y-10, base_t]) cube([28,20,35.0]);
                // M3底座连接pilot孔, 底座Ø3.4通孔穿过后拧入端部支座
                for (dx=[7,21])
                    translate([x+dx, y, base_t-1]) cylinder(d=2.6, h=10, $fn=16);
                // 光轴盲孔只朝两支座中间开口: 外侧为闭合挡肩, 防止光轴从端部滑出
                bore_depth = 15;
                bore_x0 = (x == left_end_x) ? x + 28 - bore_depth : x - 1;
                translate([bore_x0, y, rail_z]) rotate([0,90,0]) cylinder(d=8.3, h=bore_depth+1, $fn=32);
                translate([bore_x0+1, y-0.6, rail_z]) cube([bore_depth, 1.2, 22]);
                translate([bore_x0+bore_depth/2, y-11, rail_z+7]) rotate([-90,0,0]) cylinder(d=3.0, h=22, $fn=16);
                // 齿条延长段让位槽(09号v6): 两条Y向顶棱各切1.6×10通长槽,
                // 全局Z=13..23, 覆盖延长段Z=14..22
                for (ny=[y-10-1, y+10-1.6])
                    translate([x-1, ny, base_t+9]) cube([30, 2.6, 10]);
            }
}

module tray_preview(x0=tray_x0) {
    color("SlateBlue", 0.62)
    difference() {
        union() {
            translate([x0, tray_y0, tray_z]) cube([tray_len, tray_w, tray_t]);
            // -Y导轨凸台: 全高12mm, 无小齿轮冲突
            translate([x0, tray_y0+9-9, tray_z+tray_t]) cube([tray_len,18,12]);
            // +Y导轨凸台: 开放U槽式光轴长孔, 与-Y光轴孔同高
            translate([x0, tray_y0+73-9, tray_z+tray_t]) cube([tray_len,18,12]);
            // +Y外侧一体齿条: 与02号托盘同件打印, 随滑台一起移动
            translate([x0, tray_y0+tray_w, tray_z+tray_t]) cube([tray_len,8,4]);
            for (tx=[x0+2:4:x0+tray_len-2])
                translate([tx-1.3, tray_y0+tray_w+rack_pad_w, tray_z+tray_t+4])
                    rotate([90,0,0])
                        linear_extrude(height=rack_pad_w + rack_tooth_y_overlap)
                            polygon(points=[[0,0],[1.3,2],[2.6,0]]);
            // 齿条延长段(02号v9): 两端各+14mm全高落床; 挡块位置保持3~4齿啮合
            translate([x0-14, tray_y0+tray_w, tray_z]) cube([20, 8, tray_t+4]);
            translate([x0+tray_len-6, tray_y0+tray_w, tray_z]) cube([20, 8, tray_t+4]);
            for (tx=[x0-10:4:x0-2])
                translate([tx-1.3, tray_y0+tray_w+rack_pad_w, tray_z+tray_t+4])
                    rotate([90,0,0])
                        linear_extrude(height=rack_pad_w)
                            polygon(points=[[0,0],[1.3,2],[2.6,0]]);
            for (tx=[x0+tray_len+2:4:x0+tray_len+10])
                translate([tx-1.3, tray_y0+tray_w+rack_pad_w, tray_z+tray_t+4])
                    rotate([90,0,0])
                        linear_extrude(height=rack_pad_w)
                            polygon(points=[[0,0],[1.3,2],[2.6,0]]);
            // 机械限位加强耳片: 位于齿条外侧, 直接撞左右机械挡块
            translate([x0, tray_y0+tray_w+8, tray_z+tray_t+1]) cube([14,10,11]);
            translate([x0+tray_len-14, tray_y0+tray_w+8, tray_z+tray_t+1]) cube([14,10,11]);
            for (i=[0:sample_count-1]) {
                x = x0 + first_hole_x + i*pitch;
                translate([x, 0, tray_z+tray_t]) cylinder(d=bottle_d+7, h=3, $fn=64);
            }
        }
        for (i=[0:sample_count-1]) {
            x = x0 + first_hole_x + i*pitch;
            translate([x, 0, tray_z+tray_t-1]) cylinder(d=bottle_d+0.9, h=4, $fn=64);
            translate([x, 0, tray_z-1]) cylinder(d=17, h=tray_t+3, $fn=48);
        }
        for (y=[tray_y0+9, tray_y0+73]) {
            // 与打印排版B一致: 只切Ø9mm水平长圆孔; 孔心局部Z=10, 因此顶部自然半开放
            translate([x0-1, y, rail_z]) rotate([0,90,0]) cylinder(d=9.0, h=tray_len+2, $fn=32);
        }
    }
}

module d_shaft_preview(len=12) {
    difference() {
        rotate([90,0,0]) cylinder(d=5, h=len, $fn=24);
        translate([1.5, -len-1, -3]) cube([5, len+2, 6]);
    }
}

module extended_drive_gear_preview() {
    root_d = direct_gear_root_d; outer_d = direct_gear_outer_d;
    tooth_h = (outer_d-root_d)/2;
    bridge_d = extension_rod_d; motor_hub_d = 12.0; motor_shaft_d = 5; shaft_flat = 3; tol = 0.18; d_socket_depth = 8.2;
    color("Goldenrod", 0.9)
    translate([shaft_x, pinion_y0, shaft_z]) rotate([-90,0,0]) {
        difference() {
            union() {
                cylinder(d=root_d, h=drive_gear_t, $fn=64);
                for (i=[0:drive_gear_teeth-1])
                    rotate([0,0,i*360/drive_gear_teeth])
                        translate([root_d/2-0.15,-1,0])
                            linear_extrude(height=drive_gear_t)
                                polygon(points=[[0,0],[0,2],[tooth_h,1.36],[tooth_h,0.64]]);
                translate([0,0,drive_gear_t]) cylinder(d1=root_d,d2=bridge_d,h=1.5,$fn=64);
                translate([0,0,drive_gear_t]) cylinder(d=bridge_d,h=drive_bridge_len,$fn=48);
                translate([0,0,drive_gear_t+drive_bridge_len-3]) cylinder(d1=bridge_d,d2=motor_hub_d,h=3,$fn=48);
                translate([0,0,drive_gear_t+drive_bridge_len]) cylinder(d=motor_hub_d,h=drive_motor_hub_len,$fn=48);
            }
            difference() {
                translate([0,0,drive_total_len-d_socket_depth]) cylinder(d=motor_shaft_d+tol,h=d_socket_depth+1,$fn=32);
                translate([shaft_flat/2,-motor_shaft_d,drive_total_len-d_socket_depth-1]) cube([motor_shaft_d,motor_shaft_d*2,d_socket_depth+3]);
            }
            translate([0,0,drive_total_len-0.8]) cylinder(d1=motor_shaft_d+tol,d2=motor_shaft_d+tol+1.2,h=0.9,$fn=32);
        }
    }
}

module drive_clearance_preview() {
    // 透明包络用于检查延长杆与限位: 齿轮宽6.5mm居中在实际10mm齿条内, Ø6延长杆不会挡住托盘端部限位耳的有效行程。
    color("Red", 0.16)
        translate([shaft_x, pinion_y0, shaft_z]) rotate([-90,0,0]) cylinder(d=extension_rod_d + 2, h=drive_total_len, $fn=32);
}

module motor_mount_preview() {
    color("WhiteSmoke", 0.70)
    difference() {
        union() {
            // 倒装/悬挂式电机座: 输出轴靠左, 底脚/固定孔整体向+X右侧展开, 避开支撑板左侧/中部干涉
            translate([motor_mount_x0, motor_mount_y0, base_t+4]) cube([65,36,4]);
            translate([motor_mount_x0, motor_mount_y0, base_t+4]) cube([65,motor_face_t,motor_face_h]);
        }
        // 底脚安装圆通孔, 对应15号侧板Y=64孔位
        for (x=[motor_mount_x0+25, motor_mount_x0+55])
            translate([x, motor_mount_y0+16, base_t+3]) cylinder(d=3.4, h=6, $fn=16);
        // 底脚保持完整实心, 不再挖掉底部一段
        // 延长杆/齿轮毂让位孔
        translate([shaft_x, motor_mount_y0-0.2, shaft_z]) rotate([-90,0,0]) cylinder(d=13.0, h=motor_face_t+0.4, $fn=48);
        // 电机前端凸台浅让位
        translate([shaft_x, motor_mount_y0+motor_face_t-1.4, shaft_z]) rotate([-90,0,0]) cylinder(d=18.5, h=1.7, $fn=64);
        // 两耳安装孔（电机绕轴转 180° 后圆壳在轴下方，耳孔在轴心 −offset）
        for (dx=[-17.5,17.5])
            translate([shaft_x+dx, motor_mount_y0-0.2, shaft_z - motor_shaft_offset_z]) rotate([-90,0,0]) cylinder(d=2.6, h=motor_face_t+0.4, $fn=16);
    }
}

module byj28_motor_preview() {
    motor_front_y = motor_mount_y0 + motor_face_t;
    // 本体在竖直板 +Y；绕输出轴转 180°：圆壳到轴下方，线圈/5 线接头朝上，接到 ULN2003
    translate([shaft_x, 0, shaft_z]) rotate([0, 180, 0]) translate([-shaft_x, 0, -shaft_z]) {
        color("SteelBlue", 0.65)
            translate([shaft_x, motor_front_y+19, shaft_z + motor_shaft_offset_z]) rotate([90,0,0]) cylinder(d=28.5, h=19, $fn=64);
        color("RoyalBlue", 0.75)
            translate([shaft_x-12, motor_front_y+7, shaft_z + motor_shaft_offset_z - 18]) cube([24,12,14]);
        color("LightSteelBlue", 0.78)
            for (dx=[-17.5,17.5])
                translate([shaft_x+dx, motor_front_y+0.6, shaft_z + motor_shaft_offset_z]) rotate([90,0,0])
                    difference() {
                        cylinder(d=7, h=2, $fn=24);
                        translate([0,0,-0.5]) cylinder(d=3.2, h=3, $fn=16);
                    }
        color("LightSteelBlue", 0.78)
            translate([shaft_x, motor_front_y+1.6, shaft_z]) rotate([90,0,0]) cylinder(d=9.5, h=3.2, $fn=64);
    }
    color("Silver", 0.9)
        translate([shaft_x, motor_mount_y0-0.2, shaft_z]) d_shaft_preview(8.5);
}

module rack_and_drive_preview() {
    // 齿条已并入tray_preview()并随滑台移动；16号一体延长轴齿轮让28BYJ远离搅拌中心。
    extended_drive_gear_preview();
    drive_clearance_preview();
    motor_mount_preview();
    byj28_motor_preview();
}

module bottle_open(x) {
    color("SkyBlue", 0.32) translate([x,0,bottle_bottom_z]) cylinder(d=bottle_d, h=bottle_h, $fn=64);
    color("DodgerBlue", 0.25) translate([x,0,bottle_bottom_z+2]) cylinder(d=bottle_d-2, h=42, $fn=64);
    color("DimGray", 0.75) translate([x,0,bottle_top_z-1]) difference() {
        cylinder(d=bottle_d, h=1.2, $fn=64);
        translate([0,0,-0.2]) cylinder(d=bottle_d-3, h=1.6, $fn=64);
    }
}

module needle_camera_preview() {
    // 针头从上方进入瓶口中心; 摄像头硬件位置固定在+X侧
    color("OrangeRed", 0.95) translate([TITRATE_X,0,bottle_top_z-10]) cylinder(d=0.8, h=38, $fn=12);
    color("OrangeRed", 0.8) translate([TITRATE_X,0,bottle_top_z+28]) cylinder(d=5, h=8, $fn=24);

    cam_z = bottle_top_z + 34;
    target = [TITRATE_X, TITRATE_Y, CAMERA_TARGET_Z];
    cam = [CAMERA_MOUNT_X, CAMERA_MOUNT_Y, cam_z];

    // 摄像头本体保持固定位置; 只用瓶位间距保证+X方向视线不被相邻瓶遮挡
    color("Black", 0.85)
        translate([cam[0]-15, cam[1]-12.5, cam[2]]) cube([30,25,3]);

    if (show_camera_cone) {
        // 固定摄像头到瓶底ROI的视场包络: 相机小窗口 → 目标ROI矩形, 不画成垂直向下
        color("Green", 0.16)
            polyhedron(
                points=[
                    [cam[0], cam[1]-6, cam[2]-3],
                    [cam[0], cam[1]+6, cam[2]-3],
                    [cam[0], cam[1]+6, cam[2]+3],
                    [cam[0], cam[1]-6, cam[2]+3],
                    [target[0], target[1]-17, target[2]-10],
                    [target[0], target[1]+17, target[2]-10],
                    [target[0], target[1]+17, target[2]+10],
                    [target[0], target[1]-17, target[2]+10]
                ],
                faces=[[0,1,2,3],[4,7,6,5],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0]]
            );
        color("Lime", 0.65) translate(target) sphere(d=4, $fn=16);
    }
}

module mechanical_end_stop_preview(left_stop=true) {
    base_x = 32;
    base_y0_local = -6;
    base_y = 26;
    base_t_local = 4;
    mount_y = 10;
    stop_w = 8;
    stop_y0_local = -5;
    stop_y = 10;
    stop_h = 18;
    rear_step_y = 13;
    rear_step_h = 5;
    left_stop_x = 2;
    right_stop_x = 22;
    bx = left_stop ? left_stop_x : right_stop_x;
    difference() {
        union() {
            translate([0, base_y0_local, 0]) cube([base_x, base_y, base_t_local]);
            translate([bx, stop_y0_local, base_t_local]) cube([stop_w, stop_y, stop_h]);
            translate([bx, stop_y0_local + stop_y - 0.1, base_t_local]) cube([stop_w, rear_step_y, rear_step_h]);
        }
        for (x=[8, base_x-8])
            translate([x, mount_y, -1]) cylinder(d=2.6, h=base_t_local+2, $fn=16);
        translate([bx + stop_w/2, stop_y0_local-1, base_t_local+10])
            rotate([-90,0,0]) cylinder(d=3.2, h=stop_y+2, $fn=16);
    }
}

module mechanical_stops_preview() {
    if (show_mechanical_stops) {
        // 以总装预览的简化限位块为标准: 底板 + 竖直挡块 + 后侧低台阶。
        color("Orange", 0.62) {
            translate([limit_stop_x0s[0], limit_stop_y0, base_t]) mechanical_end_stop_preview(true);
            translate([limit_stop_x0s[1], limit_stop_y0, base_t]) mechanical_end_stop_preview(false);
        }
    }
}

// ---------- 装配 ----------
stirrer_preview();
support_legs_preview();
base_plate_preview();
seam_splice_plates_preview();
side_motor_plate_preview();
rail_end_blocks_preview();
rail_preview(-32);
rail_preview(32);
tray_preview(tray_x0);
rack_and_drive_preview();
mechanical_stops_preview();
for (i=[0:sample_count-1]) bottle_open(tray_x0 + first_hole_x + i*pitch);
needle_camera_preview();

// 极限位置提示线已移除: 原紫色细线仅用于显示托盘两端行程, 不是可打印零件

// 说明:
// - 500mm光轴在X=-24..476; 托盘常用瓶位行程在修正后的左右机械挡块内。
// - 16号一体延长轴齿轮: 实际托盘齿条齿宽Y=39..49, 齿轮段Y=40.75..47.25居中啮合, Ø6延长杆/D孔毂末端到Y≈84.75, 28BYJ短轴只插入+Y端D形盲孔。
// - 05号倒装电机座底脚孔与15号侧板Y=64孔位对齐, 电机本体位于Y≈87.7..109.7, 已向+Y退出搅拌器中心附近。
// - 主动轴位于X=226、输出轴全局Z≈33.6；对托盘X=14和X=206两个端部工作位置, 齿条近端余量均为20mm。
// - 齿条延长段(v14): 托盘压到左挡块(tray_x0=-10)时齿条覆盖X=-24..236,
//   压到右挡块(tray_x0=230)时覆盖X=216..476, 小齿轮啮合窗口X=226±7内
//   两种极限位置都保有3~4颗整齿; 延长段经09号v6支座顶棱让位槽通过,
//   与06号挡块(Y=50..60)保持1mm间隙。
// - 15号板仍固定在原X=155底座孔位；滴定/搅拌中心及主动轴统一为X=226。
// - +Y外侧为纯机械限位挡块, 不接线不占GPIO; 开机需手动归零或低速短时撞左挡块归零。
