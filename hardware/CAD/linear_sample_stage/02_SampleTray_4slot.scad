// ============================================================
// 直线样品滑台 - 零件 #2: 4孔大间距半开放光轴托盘 Sample Tray v9
// v9修正:
//   - 一体齿条两端各延长14mm(齿条总长232→260): 机械行程240mm大于原齿条
//     232mm, 托盘压到左右机械挡块(X0=0/240)时小齿轮(全局X=226)会越过齿条
//     末齿约5mm, 只剩单颗残齿啮合; 参考确认与首轮装瓶恰好都停在挡块位置。
//     延长后挡块位置啮合窗口(±7mm)内恢复3~4颗整齿。
//   - 延长段只搭在8mm齿条安装台宽度上(Y=tray_w..tray_w+8), 全高落到打印床,
//     无需支撑; 端部支座(09号v6)沿Y向顶棱开通长让位槽与之配合。
//   - 机械挡块、限位耳片与软件0/240坐标完全不变。
// v8修正:
//   - 取消独立滑盖和滑盖卯槽/防脱孔, 两条光轴孔改为与排版B一致的半开放圆孔
//   - 导轨凸台保持整块实体, Ø9mm长圆孔顶部超出凸台顶面约0.5mm, 形成窄开口
//   - 齿条继续与托盘一体打印, 保持中间驱动啮合位置不变
// ============================================================
$fn = 48;

sample_count = 4;              // 固定摄像头在+X侧, 减少瓶数避免相邻瓶遮挡滴定瓶瓶底
pitch = 64;
first_hole_x = 20;
tray_len = first_hole_x*2 + (sample_count - 1) * pitch;  // 232mm
tray_w = 82;
tray_t = 2;               // 滑台托盘底板再减薄2mm: 原4mm -> 2mm, 瓶底高度和光轴/齿条啮合高度保持不变

bottle_d = 22.5;
bottle_clear = 0.9;
seat_d = bottle_d + bottle_clear;
seat_depth = 1.0;              // 2mm底板时瓶座只下沉1mm, 保留约1mm底部材料
seat_ring_h = 3.0;             // 顶部定位环仍保持3mm高度
seat_ring_extra = 6;
mag_window_d = 17;

rail_slide_ys = [9, tray_w - 9];
rail_clear_d = 9.0;           // Ø8光轴滑动孔留约0.5mm单边余量
rail_boss_w = 18;
rail_boss_h_neg = 12;         // -Y导轨凸台: 光轴孔local中心随4mm底板降到Z=10, 装配后全局Z仍≈16
rail_boss_h_pos = 12;         // +Y导轨凸台: 与-Y光轴孔同高; 小齿轮在+Y外侧不冲突
rail_hole_z = 10;             // 半开放光轴孔中心: Ø9孔顶端超出14mm凸台顶面0.5mm, 与排版B一致

rack_pad_w = 8;
rack_pad_body_overlap = 3.0; // 齿条安装台向托盘本体内延长, 使下面台座也和滑台完全一体
tooth_pitch = 4;
tooth_h = 2.0;
tooth_w = 2.6;

tooth_overlap = 0.35;       // 齿根向齿条安装台内重叠
rack_tooth_y_overlap = 2.0; // 齿条沿Y方向伸入托盘本体, 让齿条/滑台成为真正一体

rack_ext = 14;              // 齿条两端延长段长度: 行程240 + 啮合窗口≈14 > 托盘232
rack_ext_teeth = 3;         // 每端延长段整齿数(4mm齿距, 最外齿沿距端头≤14mm)
rack_ext_bond = 6;          // 延长段向托盘本体内搭接长度, 增强打印结合

module rack_tooth(x) {
    // 齿条与托盘一体打印: 齿形在XZ平面, 沿Y挤出; 装配后位于+Y侧与小齿轮啮合
    // 齿条宽度从Y=tray_w+rack_pad_w一直伸到Y=tray_w-rack_tooth_y_overlap,
    // 不是只搭在8mm安装台上, 这样切片器会把齿条、安装台、托盘本体合并为一个实体。
    translate([x - tooth_w/2, tray_w + rack_pad_w, tray_t + 4 - tooth_overlap])
        rotate([90,0,0])
            linear_extrude(height=rack_pad_w + rack_tooth_y_overlap)
                polygon(points=[[0,0], [tooth_w/2,tooth_h + tooth_overlap], [tooth_w,0]]);
}

module rack_ext_tooth(x) {
    // 延长段上的齿: 此处没有托盘本体可以伸入, 齿宽只取8mm安装台宽度
    // (装配后Y=41..49); 小齿轮啮合带Y=40.75..47.25仍有约96%宽度覆盖。
    translate([x - tooth_w/2, tray_w + rack_pad_w, tray_t + 4 - tooth_overlap])
        rotate([90,0,0])
            linear_extrude(height=rack_pad_w)
                polygon(points=[[0,0], [tooth_w/2,tooth_h + tooth_overlap], [tooth_w,0]]);
}

module sample_tray() {
    difference() {
        union() {
            cube([tray_len, tray_w, tray_t]);
            // -Y导轨凸台: 一体封顶, 只切光轴滑动圆孔
            translate([0, rail_slide_ys[0] - rail_boss_w/2, tray_t])
                cube([tray_len, rail_boss_w, rail_boss_h_neg]);
            // +Y导轨凸台: 一体封顶, 与光轴同心; 小齿轮/齿条在外侧Y>=42, 不与凸台重叠
            translate([0, rail_slide_ys[1] - rail_boss_w/2, tray_t])
                cube([tray_len, rail_boss_w, rail_boss_h_pos]);
            // +Y外侧一体齿条安装台: 台座向托盘本体内重叠3mm, 不再只是贴在外边缘
            translate([0, tray_w - rack_pad_body_overlap, tray_t])
                cube([tray_len, rack_pad_w + rack_pad_body_overlap, 4]);
            for (x = [tooth_pitch/2:tooth_pitch:tray_len-tooth_pitch/2])
                rack_tooth(x);
            // 齿条两端延长段: 托盘压到机械挡块时保持3~4齿啮合(见文件头v9说明)。
            // 延长段全高(Z=0..6)落到打印床, 并向本体内搭接rack_ext_bond增强结合。
            translate([-rack_ext, tray_w, 0])
                cube([rack_ext + rack_ext_bond, rack_pad_w, tray_t + 4]);
            translate([tray_len - rack_ext_bond, tray_w, 0])
                cube([rack_ext + rack_ext_bond, rack_pad_w, tray_t + 4]);
            // 延长段齿: 与本体齿保持同一4mm相位(本体齿心=2+4k), 每端3颗;
            // 最外齿沿-11.3/+243.3, 均在±14mm延长段内。
            for (x = [tooth_pitch/2 - rack_ext_teeth*tooth_pitch
                      : tooth_pitch : tooth_pitch/2 - tooth_pitch])
                rack_ext_tooth(x);
            for (x = [tray_len - tooth_pitch/2 + tooth_pitch
                      : tooth_pitch : tray_len - tooth_pitch/2 + rack_ext_teeth*tooth_pitch])
                rack_ext_tooth(x);
            // 机械限位加强耳片: 移到齿条外侧, 撞左右机械挡块; 不侵入齿条/小齿轮啮合区
            translate([0, tray_w + rack_pad_w, tray_t+1]) cube([14,10,11]);
            translate([tray_len-14, tray_w + rack_pad_w, tray_t+1]) cube([14,10,11]);
            for (i = [0:sample_count-1]) {
                x = first_hole_x + i*pitch;
                translate([x, tray_w/2, tray_t])
                    difference() {
                        cylinder(d=seat_d + seat_ring_extra, h=seat_ring_h, $fn=64);
                        translate([0,0,-0.5]) cylinder(d=seat_d, h=seat_ring_h+1, $fn=64);
                    }
            }
        }
        for (i = [0:sample_count-1]) {
            x = first_hole_x + i*pitch;
            translate([x, tray_w/2, tray_t - seat_depth])
                cylinder(d=seat_d, h=seat_depth + 2, $fn=64);
            translate([x, tray_w/2, -1])
                cylinder(d=mag_window_d, h=tray_t + 3, $fn=48);
        }
        // -Y光轴滑动半开放圆孔: 与排版B一致, 孔顶略高出导轨凸台顶面
        translate([-1, rail_slide_ys[0], rail_hole_z])
            rotate([0,90,0]) cylinder(d=rail_clear_d, h=tray_len + 2, $fn=32);
        // +Y光轴滑动半开放圆孔: 与排版B一致, 孔顶略高出导轨凸台顶面
        translate([-1, rail_slide_ys[1], rail_hole_z])
            rotate([0,90,0]) cylinder(d=rail_clear_d, h=tray_len + 2, $fn=32);
    }
}

sample_tray();

// 使用说明:
// - 每个瓶位中心: X=20+i×64, Y=41(local)。装配时托盘Y=-41, 所以瓶中心Y=0。
// - 第1瓶对准X=226时, 托盘X=206..438; 第4瓶对准时, 托盘X=14..246。
// - 500mm光轴版端部支座实体约X=-38..-10和X=462..490, 不与托盘本体重叠。
// - 齿条延长段(v9): 齿条有效范围local X=-14..246; 托盘压到左挡块(tray_x0=-10)
//   时小齿轮位于local 236, 窗口229..243内有230/234/238/242四颗齿; 压到右挡块
//   (tray_x0=230)时小齿轮位于local -4, 窗口-11..3内有-10/-6/-2/2四颗齿。
//   延长段扫过端部支座内侧上方, 由09号v6支座的Y向顶棱让位槽避让。
// - 半开放光轴孔与排版B一致: Ø9孔中心Z=10, 顶端比14mm导轨凸台顶面高约0.5mm, 便于打印且仍包住大部分光轴。
