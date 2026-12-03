// ============================================================
// 直线样品滑台 - 零件 #1: 分体式窄底座导轨板 Base Rail Plate v7
// 坐标系与传送带龙门架一致: X=原皮带方向, Y=原辊轴方向, Z=竖直
//
// v6修正:
//   - 两块270×98mm分体底座, 配合500mm光轴, 适配310×310×310打印盘
//   - 增加13号支撑腿 M3×10 自攻安装通孔, 孔位在边缘/端部, 避开托盘/光轴/齿条
//   - 增加15号侧边长轴电机安装板连接孔, 用M3×10自攻螺丝连接
//   - 保留端部光轴支座孔, 取消中部高柱孔, 避免与移动托盘冲突
// ============================================================
$fn = 32;

base_x0 = -45;
base_len = 540;              // 配合500mm光轴: 端部支座中心距500, 底座两端各留余量
base_x1 = base_x0 + base_len;
base_w = 98;
base_y0 = -base_w/2;
base_t = 4;                  // 底座导轨板减薄: 原6mm -> 4mm
// 540mm底座拆成3段, 避开X=226搅拌窗口, 每段都适配310打印盘
base_seg_lens = [180, 190, 170];
base_seg_x0s = [base_x0, base_x0 + base_seg_lens[0], base_x0 + base_seg_lens[0] + base_seg_lens[1]];
segment_len = base_seg_lens[0];       // 兼容旧注释/局部引用

TITRATE_X = 226;
TITRATE_Y = 0;
CAMERA_MOUNT_X = TITRATE_X + 50;
stir_window_d = 72;
stir_mount_r = 42;
rail_y_offsets = [-32, 32];
seam_xs = [base_seg_x0s[1], base_seg_x0s[2]];
join_hole_ys = [0];       // 鱼板放在底座宽度中线, 两侧受力对称

// 分体底座卯榫定位: 榫舌/卯槽负责平面定位; 实际夹紧由上方拼接鱼板完成
seam_tenon_len = 18;
seam_tenon_w = 14;
seam_tenon_clear = 0.35;
seam_tenon_ys = [-27, 27];

// 底部拼接鱼板: M3从下方穿过鱼板Ø3.4孔, 拧入底座中心线pilot孔, 避开上方直线滑台运动包络
// 每块鱼板向远离搅拌器的一侧偏移: 内侧螺丝离拼缝8mm, 外侧螺丝离拼缝16mm, 与搅拌器边缘留8mm间隙
splice_plate_inner_dx = 8;
splice_plate_outer_dx = 16;
splice_plate_edge_margin = 4;
splice_plate_len = splice_plate_inner_dx + splice_plate_outer_dx + splice_plate_edge_margin*2; // 32
splice_plate_offset_x = (splice_plate_outer_dx - splice_plate_inner_dx) / 2;                  // 4
splice_plate_w = 16;
splice_plate_t = 3;
splice_plate_hole_dx = (splice_plate_inner_dx + splice_plate_outer_dx) / 2;                  // 12
splice_plate_clear_d = 3.4;
splice_plate_tab_len = 34;
splice_plate_tab_w = 6;
splice_plate_tab_h = 0;

// 支撑腿位置: 与11号装配预览一致, 避开限位开关外伸耳和搅拌器主体
leg_positions = [[50, -38], [50, 20], [395, -38], [395, 20]];

// 侧边长轴电机安装板连接孔: 对应15号件join_xs, 装在+Y边缘; 底座侧为M3自攻pilot孔
side_plate_x0 = 155;              // 保持15号侧板原安装基准；v8侧板调整05号孔使主动轴定位到全局X=226
side_plate_join_xs = [16, 94];
side_plate_join_y = base_y0 + base_w - 3; // Y=46, 与15号件base_join_y=9.5配合: 15号板装配Y0=36.5后全局Y=46

// 机械限位挡块孔: 06号件装到底座+Y外伸耳上, 不接线不占GPIO; 左右安装座各向外侧边缘挪动10mm
limit_switch_x0s = [-20, 440];
limit_switch_y0 = base_y0 + base_w + 6; // Y=55, 外伸耳Y=49..75

module screw_pair_x(cx, cy, span=14, d=3.4) {
    for (dx=[-span/2, span/2])
        translate([cx+dx, cy, -1]) cylinder(d=d, h=base_t+3, $fn=16);
}

module base_segment(global_x0, local_len=segment_len, add_stir=false) {
    difference() {
        union() {
            translate([0, base_y0, 0]) cube([local_len, base_w, base_t]);
            // 每个拼缝左侧段伸出两个榫舌, 右侧段对应开卯槽, 保证拆件打印后可定位装配
            if (global_x0 == base_seg_x0s[0] || global_x0 == base_seg_x0s[1])
                for (ty = seam_tenon_ys)
                    translate([local_len-0.01, ty-seam_tenon_w/2, 0])
                        cube([seam_tenon_len, seam_tenon_w, base_t]);
            // 06号机械限位挡块安装耳: 承托左右机械挡块, 保持底部有实体可拧
            for (sx0=limit_switch_x0s) {
                lx = sx0 - global_x0;
                if (lx >= 0 && lx <= local_len-32)
                    translate([lx, base_y0+base_w, 0]) cube([32, limit_switch_y0 - (base_y0+base_w) + 20, base_t]);
            }
        }

        // 拼缝右侧段开卯槽, 与左侧段榫舌配合
        if (global_x0 == base_seg_x0s[1] || global_x0 == base_seg_x0s[2])
            for (ty = seam_tenon_ys)
                translate([-1, ty-(seam_tenon_w+seam_tenon_clear)/2, -0.5])
                    cube([seam_tenon_len+1.5, seam_tenon_w+seam_tenon_clear, base_t+1]);

        // 搅拌窗口
        if (add_stir)
            translate([TITRATE_X-global_x0, TITRATE_Y, -1]) cylinder(d=stir_window_d, h=base_t+4, $fn=96);

        // 端部光轴支座孔: 仅在托盘运动包络之外; 孔位对应09号件local X=7/21
        for (block_x0 = [base_x0+7, base_x0+507]) {
            lx = block_x0 + 14 - global_x0;
            if (lx >= 14 && lx <= local_len-14)
                for (y = rail_y_offsets)
                    screw_pair_x(lx, y, 14, 3.4);
        }

        // 分体底座拼接孔: M3自攻pilot孔; 底部鱼板Ø3.4通孔穿过后拧入底座
        // 左拼缝鱼板向-X外侧偏移, 右拼缝鱼板向+X外侧偏移, 给磁力搅拌器边缘让出间隙
        for (si = [0:len(seam_xs)-1]) {
            sx = seam_xs[si];
            side = (si == 0) ? -1 : 1;
            for (gy = join_hole_ys)
                for (dx = [side*splice_plate_outer_dx, -side*splice_plate_inner_dx]) {
                    lx = sx + dx - global_x0;
                    if (lx >= 6 && lx <= local_len-6)
                        translate([lx, gy, -1]) cylinder(d=2.6, h=base_t+3, $fn=16);
                }
        }

        // 13号支撑腿M3×10安装通孔: 从底座上方穿过, 拧入腿顶部pilot孔
        for (p=leg_positions)
            for (off=[[5,5],[13,13]]) {
                gx = p[0] + off[0];
                gy = p[1] + off[1];
                lx = gx - global_x0;
                if (lx >= 4 && lx <= local_len-4 && gy >= base_y0+2 && gy <= base_y0+base_w-2)
                    translate([lx, gy, -1]) cylinder(d=3.4, h=base_t+3, $fn=16);
            }

        // 15号侧边长轴电机安装板连接孔: 只在右半底座上开, 靠+Y边; 底座侧为M3自攻pilot
        for (sx=side_plate_join_xs) {
            gx = side_plate_x0 + sx;
            lx = gx - global_x0;
            if (lx >= 4 && lx <= local_len-4)
                translate([lx, side_plate_join_y, -1]) cylinder(d=2.6, h=base_t+3, $fn=16);
        }

        // 06号机械限位挡块安装孔: 外伸耳上M3通孔, 对应06号件x=8/24,y=10
        for (sx0=limit_switch_x0s)
            for (mx=[8,24]) {
                lx = sx0 + mx - global_x0;
                if (lx >= 4 && lx <= local_len-4)
                    translate([lx, limit_switch_y0+10, -1]) cylinder(d=3.4, h=base_t+3, $fn=16);
            }

        // 搅拌器定位框安装孔
        if (add_stir)
            for (a = [45,135,225,315])
                translate([TITRATE_X-global_x0 + stir_mount_r*cos(a), stir_mount_r*sin(a), -1])
                    cylinder(d=3.4, h=base_t+3, $fn=16);

        // 针头/摄像头基准浅孔
        for (gx=[TITRATE_X, CAMERA_MOUNT_X]) {
            lx = gx - global_x0;
            if (lx >= 6 && lx <= local_len-6)
                translate([lx, 0, -1]) cylinder(d=1.6, h=2.0, $fn=16);
        }
    }
}

module seam_splice_plate() {
    difference() {
        union() {
            translate([-splice_plate_len/2, -splice_plate_w/2, 0])
                cube([splice_plate_len, splice_plate_w, splice_plate_t]);
            translate([-splice_plate_tab_len/2, -splice_plate_tab_w/2, splice_plate_t])
                cube([splice_plate_tab_len, splice_plate_tab_w, splice_plate_tab_h]);
        }
        for (x=[-splice_plate_hole_dx, splice_plate_hole_dx])
            translate([x, 0, -1])
                cylinder(d=splice_plate_clear_d, h=splice_plate_t+splice_plate_tab_h+3, $fn=16);
    }
}

// 打印布局: 三段式底座, 避开搅拌窗口拆分, 每段长度≤190mm
translate([0, 0, 0]) base_segment(base_seg_x0s[0], base_seg_lens[0], false);
translate([0, base_w + 14, 0]) base_segment(base_seg_x0s[1], base_seg_lens[1], true);
translate([0, (base_w + 14)*2, 0]) base_segment(base_seg_x0s[2], base_seg_lens[2], false);
// 2块底部拼接鱼板: 两条拼缝 × 底座中心线Y=0, 装配时贴在底座下方以避开上方滑台
for (i=[0:1])
    translate([230 + i*66, 16, 0]) seam_splice_plate();

// 装配说明:
// - M3×10自攻螺丝: 底座Ø3.4通孔 → 拧入13号支撑腿顶部Ø2.5 pilot孔。
// - 底座三段拼接: 左/中段榫舌插入中/右段卯槽, 再用底部鱼板从下方锁紧。
// - 支撑腿孔位避开Y=±32光轴、+Y齿条和瓶位中心。
// - 侧边长轴安装板通过+Y边缘孔连接, 不占用托盘运动空间。
