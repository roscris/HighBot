// ============================================================
// 直线样品滑台 - 零件 #3: 侧装直线齿条 Rack v6 LEGACY
// 注意: 当前02号4孔托盘已将齿条一体打印，本件只保留给旧版分体齿条托盘使用。
// ============================================================
$fn = 24;

rack_len = 232;
rack_w = 8;
rack_t = 5;
tooth_pitch = 4;
tooth_h = 2.0;
tooth_w = 2.6;
mount_d = 3.2;
mount_xs = [22, rack_len/2, rack_len-22];

module tooth(x) {
    // 齿形在XZ平面, 沿Y挤出; 与装配预览中水平Y轴小齿轮啮合一致
    translate([x - tooth_w/2, rack_w, rack_t])
        rotate([90,0,0])
            linear_extrude(height=rack_w)
                polygon(points=[[0,0], [tooth_w/2,tooth_h], [tooth_w,0]]);
}

module linear_rack() {
    difference() {
        union() {
            cube([rack_len, rack_w, rack_t]);
            for (x = [tooth_pitch/2:tooth_pitch:rack_len-tooth_pitch/2])
                tooth(x);
        }
        for (x = mount_xs)
            translate([x, rack_w/2, -1]) cylinder(d=mount_d, h=rack_t + tooth_h + 3, $fn=16);
    }
}

linear_rack();

// 说明: LEGACY旧版分体齿条，当前02号托盘已在+Y侧一体打印齿条，默认不要再打印/叠装本件。
