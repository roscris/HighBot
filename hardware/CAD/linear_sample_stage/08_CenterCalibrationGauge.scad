// ============================================================
// 直线样品滑台 - 零件 #8: 针头/摄像头/搅拌中心标定板 Center Gauge v2
// 关键修正:
//   - 直线滑台针头中心为 X=226,Y=0
//   - 摄像头安装中心不是针头中心, 而是 X=276,Y=0, 镜头斜视滴定中心
//   - 本标定板同时标出针孔中心和摄像头支架投影中心
// 打印: 平放, 建议亮色材料
// ============================================================
$fn = 48;

plate_x = 120;
plate_y = 62;
plate_t = 1.6;
needle_center_x = 0;
camera_mount_dx = 50;          // 来自传送带龙门架 cam_offset_x=50
center_hole_d = 2.0;
bottle_roi_d = 22.5;
line_w = 1.2;

module center_gauge() {
    difference() {
        union() {
            translate([-plate_x/2, -plate_y/2, 0]) cube([plate_x, plate_y, plate_t]);

            // 针头/瓶中心十字
            translate([-26, -line_w/2, plate_t]) cube([52, line_w, 0.8]);
            translate([-line_w/2, -26, plate_t]) cube([line_w, 52, 0.8]);
            translate([0,0,plate_t]) cylinder(d=bottle_roi_d, h=0.8, $fn=80);

            // 摄像头支架投影十字: X+50
            translate([camera_mount_dx-18, -line_w/2, plate_t]) cube([36, line_w, 0.8]);
            translate([camera_mount_dx-line_w/2, -18, plate_t]) cube([line_w, 36, 0.8]);
            translate([camera_mount_dx,0,plate_t]) cylinder(d=8, h=0.8, $fn=32);
        }

        // 针尖落点孔
        translate([0,0,-1]) cylinder(d=center_hole_d, h=plate_t+3, $fn=24);
        // 瓶口/ROI环挖空, 留圆环标识
        translate([0,0,plate_t+0.2]) cylinder(d=bottle_roi_d-2.0, h=1.0, $fn=80);
        // 摄像头安装中心小孔
        translate([camera_mount_dx,0,-1]) cylinder(d=1.6, h=plate_t+3, $fn=16);
    }
}

center_gauge();

// 使用:
// 1) 将针头中心小孔放到全局X=226,Y=0。
// 2) 针尖应垂直对准中心小孔; 搅拌子旋转中心也应在此孔下方。
// 3) 摄像头支架投影应在X+50标记处, 镜头通过角度调节看向针头/瓶口中心。
