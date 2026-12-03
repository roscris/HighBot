// ============================================================
// 直线样品滑台 - 打印排版A / 310×310×310mm
// 底座导轨台三段完整排版: 左段 + 中段 + 右段 + 底部中线拼接鱼板
// 与01号底座导轨板同一孔位逻辑; 鱼板装在底座下方Y=0中心线, 避开上方滑台。
// ============================================================
$fn = 32;
bed_x = 310; bed_y = 310;

base_x0 = -45;
base_w = 98; base_y0 = -base_w/2; base_t = 4;
base_seg_lens = [180,190,170];
base_seg_x0s = [base_x0, base_x0+base_seg_lens[0], base_x0+base_seg_lens[0]+base_seg_lens[1]];
seam_xs = [base_seg_x0s[1], base_seg_x0s[2]];
seam_tenon_len = 18; seam_tenon_w = 14; seam_tenon_clear = 0.35; seam_tenon_ys = [-27,27];
join_hole_ys = [0];
splice_plate_inner_dx = 8; splice_plate_outer_dx = 16; splice_plate_edge_margin = 4;
splice_plate_len = splice_plate_inner_dx + splice_plate_outer_dx + splice_plate_edge_margin*2; splice_plate_w = 16; splice_plate_t = 3;
splice_plate_hole_dx = (splice_plate_inner_dx + splice_plate_outer_dx)/2; splice_plate_clear_d = 3.4;
TITRATE_X = 226; TITRATE_Y = 0; CAMERA_MOUNT_X = TITRATE_X + 50;
stir_window_d = 72; stir_mount_r = 42;
rail_y_offsets = [-32,32];
side_plate_x0 = 155; side_plate_join_xs = [16,94]; side_plate_join_y = base_y0 + base_w - 3;
limit_switch_x0s = [-20,440]; limit_switch_y0 = base_y0 + base_w + 6;
leg_positions = [[50,-38],[50,20],[395,-38],[395,20]];

module bed_outline(){
    %color("LightGray",0.22) translate([0,0,-0.2]) cube([bed_x,bed_y,0.2]);
    %color("DimGray",0.55){
        translate([0,0,0]) cube([bed_x,1,0.8]);
        translate([0,bed_y-1,0]) cube([bed_x,1,0.8]);
        translate([0,0,0]) cube([1,bed_y,0.8]);
        translate([bed_x-1,0,0]) cube([1,bed_y,0.8]);
    }
}
module screw_pair_x(cx, cy, span=14, d=3.4) {
    for (dx=[-span/2,span/2]) translate([cx+dx,cy,-1]) cylinder(d=d,h=base_t+3,$fn=16);
}
module base_segment(global_x0, local_len, add_stir=false) {
    difference() {
        union() {
            translate([0,base_y0,0]) cube([local_len,base_w,base_t]);
            if (global_x0 == base_seg_x0s[0] || global_x0 == base_seg_x0s[1])
                for (ty=seam_tenon_ys) translate([local_len-0.01,ty-seam_tenon_w/2,0]) cube([seam_tenon_len,seam_tenon_w,base_t]);
            for (sx0=limit_switch_x0s) {
                lx=sx0-global_x0;
                if (lx>=0 && lx<=local_len-32)
                    translate([lx,base_y0+base_w,0]) cube([32,limit_switch_y0-(base_y0+base_w)+20,base_t]);
            }
        }
        if (global_x0 == base_seg_x0s[1] || global_x0 == base_seg_x0s[2])
            for (ty=seam_tenon_ys) translate([-1,ty-(seam_tenon_w+seam_tenon_clear)/2,-0.5]) cube([seam_tenon_len+1.5,seam_tenon_w+seam_tenon_clear,base_t+1]);
        if (add_stir) translate([TITRATE_X-global_x0,TITRATE_Y,-1]) cylinder(d=stir_window_d,h=base_t+4,$fn=96);
        for (block_x0=[base_x0+7,base_x0+507]) {
            lx=block_x0+14-global_x0;
            if (lx>=14 && lx<=local_len-14) for (y=rail_y_offsets) screw_pair_x(lx,y,14,3.4);
        }
        for (si=[0:len(seam_xs)-1]) {
            sx=seam_xs[si]; side=(si==0) ? -1 : 1;
            for (gy=join_hole_ys) for (dx=[side*splice_plate_outer_dx,-side*splice_plate_inner_dx]) {
                lx=sx+dx-global_x0;
                if (lx>=6 && lx<=local_len-6) translate([lx,gy,-1]) cylinder(d=2.6,h=base_t+3,$fn=16);
            }
        }
        for (p=leg_positions) for (off=[[5,5],[13,13]]) {
            gx=p[0]+off[0]; gy=p[1]+off[1]; lx=gx-global_x0;
            if (lx>=4 && lx<=local_len-4 && gy>=base_y0+2 && gy<=base_y0+base_w-2)
                translate([lx,gy,-1]) cylinder(d=3.4,h=base_t+3,$fn=16);
        }
        for (sx=side_plate_join_xs) {
            gx=side_plate_x0+sx; lx=gx-global_x0;
            if (lx>=4 && lx<=local_len-4) translate([lx,side_plate_join_y,-1]) cylinder(d=2.6,h=base_t+3,$fn=16);
        }
        for (sx0=limit_switch_x0s) for (mx=[8,24]) {
            lx=sx0+mx-global_x0;
            if (lx>=4 && lx<=local_len-4) translate([lx,limit_switch_y0+10,-1]) cylinder(d=3.4,h=base_t+3,$fn=16);
        }
        if (add_stir)
            for (a=[45,135,225,315]) translate([TITRATE_X-global_x0+stir_mount_r*cos(a),stir_mount_r*sin(a),-1]) cylinder(d=3.4,h=base_t+3,$fn=16);
        for (gx=[TITRATE_X,CAMERA_MOUNT_X]) {
            lx=gx-global_x0;
            if (lx>=6 && lx<=local_len-6) translate([lx,0,-1]) cylinder(d=1.6,h=2,$fn=16);
        }
    }
}
module seam_splice_plate(){
    difference(){
        translate([-splice_plate_len/2,-splice_plate_w/2,0]) cube([splice_plate_len,splice_plate_w,splice_plate_t]);
        for(x=[-splice_plate_hole_dx,splice_plate_hole_dx]) translate([x,0,-1]) cylinder(d=splice_plate_clear_d,h=splice_plate_t+3,$fn=16);
    }
}

bed_outline();
translate([0,60,0])  base_segment(base_seg_x0s[0], base_seg_lens[0], false);
translate([0,250,0]) base_segment(base_seg_x0s[1], base_seg_lens[1], true);
translate([258,10,0]) rotate([0,0,90]) base_segment(base_seg_x0s[2], base_seg_lens[2], false); // 向内移3mm，给310mm打印床留边界余量
translate([270,220,0]) seam_splice_plate();
translate([270,250,0]) seam_splice_plate();
