// ============================================================
// 直线样品滑台 - 打印排版B / 310×310×310mm
// 合并打印盘: 托盘、端座、传动件、侧板和支撑腿
// 自包含版, 避免OpenSCAD命令行在中文路径下use<>解析失败。
// 同步: 02号v9齿条两端各+14mm; 09号v6端部支座开通长让位槽;
// 托盘放置 translate([21,195,0]), 延长后local X=-14..246 仍在310床内。
// ============================================================
$fn = 48;
bed_x = 310;
bed_y = 310;

module bed_outline() {
    %color("LightGray", 0.22) translate([0,0,-0.2]) cube([bed_x,bed_y,0.2]);
    %color("DimGray", 0.55) {
        cube([bed_x,1,0.8]);
        translate([0,bed_y-1,0]) cube([bed_x,1,0.8]);
        cube([1,bed_y,0.8]);
        translate([bed_x-1,0,0]) cube([1,bed_y,0.8]);
    }
}

tooth_overlap = 0.35;
rack_tooth_y_overlap = 2.0;
module rack_tooth(x) {
    translate([x-1.3,90,6-tooth_overlap]) rotate([90,0,0])
        linear_extrude(height=8+rack_tooth_y_overlap)
            polygon(points=[[0,0],[1.3,2+tooth_overlap],[2.6,0]]);
}
module rack_ext_tooth(x) {
    // 延长段齿: 无托盘本体可伸入, 齿宽只取8mm安装台宽度(同02号v9)
    translate([x-1.3,90,6-tooth_overlap]) rotate([90,0,0])
        linear_extrude(height=8)
            polygon(points=[[0,0],[1.3,2+tooth_overlap],[2.6,0]]);
}
module sample_tray() {
    tray_len=232; tray_w=82; tray_t=2; rack_pad_body_overlap=3;
    difference() {
        union() {
            cube([tray_len,tray_w,tray_t]);
            translate([0,0,tray_t]) cube([tray_len,18,12]);
            translate([0,64,tray_t]) cube([tray_len,18,12]);
            translate([0,tray_w-rack_pad_body_overlap,tray_t]) cube([tray_len,8+rack_pad_body_overlap,4]);
            for (x=[2:4:230]) rack_tooth(x);
            // 齿条延长段(02号v9): 两端各+14mm, 托盘压到机械挡块时保持3~4齿啮合;
            // 延长段全高落床无需支撑, 端部支座由Y向顶棱让位槽避让。
            translate([-14,tray_w,0]) cube([20,8,6]);
            translate([tray_len-6,tray_w,0]) cube([20,8,6]);
            for (x=[-10:4:-2]) rack_ext_tooth(x);
            for (x=[234:4:242]) rack_ext_tooth(x);
            translate([0,tray_w+8,tray_t+1]) cube([14,10,11]);
            translate([tray_len-14,tray_w+8,tray_t+1]) cube([14,10,11]);
            for (i=[0:3]) translate([20+i*64,tray_w/2,tray_t])
                difference(){cylinder(d=29.4,h=3,$fn=64);translate([0,0,-0.5]) cylinder(d=23.4,h=4,$fn=64);}
        }
        for (i=[0:3]) {
            translate([20+i*64,tray_w/2,tray_t-1]) cylinder(d=23.4,h=3,$fn=64);
            translate([20+i*64,tray_w/2,-1]) cylinder(d=17,h=tray_t+3,$fn=48);
        }
        for (y=[9,73]) translate([-1,y,10]) rotate([0,90,0]) cylinder(d=9,h=tray_len+2,$fn=32);
    }
}

module rail_end_block(open_to_positive_x=false) {
    block_x=28; block_y=20; block_z=35; bore_depth=15;
    bore_x0=open_to_positive_x ? block_x-bore_depth : -1;
    slot_x0=open_to_positive_x ? block_x-bore_depth : 0;
    difference(){
        cube([block_x,block_y,block_z]);
        translate([bore_x0,block_y/2,20]) rotate([0,90,0]) cylinder(d=8.3,h=bore_depth+1,$fn=32);
        translate([slot_x0,block_y/2-0.6,20]) cube([bore_depth+1,1.2,17]);
        for(x=[7,21]) translate([x,block_y/2,-1]) cylinder(d=2.6,h=10,$fn=16);
        for(side_y=[-1,block_y+1]) translate([slot_x0+bore_depth/2,side_y,27])
            rotate([side_y<block_y/2?-90:90,0,0]) cylinder(d=2.6,h=9,$fn=16);
        // 齿条延长段让位槽(09号v6): 两条Y向顶棱各切1.6×10mm通长槽
        for(ny=[-1,block_y-1.6]) translate([-1,ny,9]) cube([block_x+2,2.6,10]);
    }
}

module motor_mount_28byj() {
    difference(){
        union(){cube([65,36,4]);cube([65,3.2,51]);}
        for(x=[25,55]) translate([x,16,-1]) cylinder(d=3.4,h=7,$fn=16);
        translate([25,-0.2,25.6]) rotate([-90,0,0]) cylinder(d=13,h=3.6,$fn=48);
        translate([25,1.8,25.6]) rotate([-90,0,0]) cylinder(d=18.5,h=1.7,$fn=64);
        for(dx=[-17.5,17.5]) translate([25+dx,-0.2,31.1]) rotate([-90,0,0]) cylinder(d=2.6,h=3.6,$fn=16);
    }
}

module extended_drive_gear() {
    m=4/PI; teeth=20; pitch_d=m*teeth; root_d=pitch_d-2.5*m; outer_d=pitch_d+2*m;
    gear_t=6.5; bridge_d=6; bridge_len=25.5; hub_d=12; hub_len=12; total_len=44;
    tooth_h=(outer_d-root_d)/2;
    difference(){
        union(){
            cylinder(d=root_d,h=gear_t,$fn=64);
            for(i=[0:teeth-1]) rotate([0,0,i*360/teeth]) translate([root_d/2-0.15,-1,0])
                linear_extrude(height=gear_t) polygon(points=[[0,0],[0,2],[tooth_h,1.36],[tooth_h,0.64]]);
            translate([0,0,gear_t]) cylinder(d1=root_d,d2=bridge_d,h=1.5,$fn=64);
            translate([0,0,gear_t]) cylinder(d=bridge_d,h=bridge_len,$fn=48);
            translate([0,0,gear_t+bridge_len-3]) cylinder(d1=bridge_d,d2=hub_d,h=3,$fn=48);
            translate([0,0,gear_t+bridge_len]) cylinder(d=hub_d,h=hub_len,$fn=48);
        }
        difference(){
            translate([0,0,total_len-8.2]) cylinder(d=5.18,h=9.2,$fn=32);
            translate([1.5,-5,total_len-9.2]) cube([5,10,11.2]);
        }
        translate([0,0,total_len-0.8]) cylinder(d1=5.18,d2=6.38,h=0.9,$fn=32);
    }
}

module mechanical_end_stop(left_stop=true){
    bx=left_stop?2:22;
    difference(){
        union(){translate([0,-6,0]) cube([32,26,4]);translate([bx,-5,4]) cube([8,10,18]);translate([bx,4.9,4]) cube([8,13,5]);}
        for(x=[8,24]) translate([x,10,-1]) cylinder(d=2.6,h=6,$fn=16);
        translate([bx+4,-6,14]) rotate([-90,0,0]) cylinder(d=3.2,h=12,$fn=16);
    }
}
module side_drive_plate(){
    difference(){
        cube([130,92,4]);
        for(x=[16,94]) translate([x,9.5,-1]) cylinder(d=3.4,h=6,$fn=16);
        for(x=[71,101]) translate([x,64,-1]) cylinder(d=2.6,h=6,$fn=16);
    }
}
module support_leg(){difference(){cube([18,18,103]);for(p=[[5,5],[13,13]])translate([p[0],p[1],91])cylinder(d=2.5,h=14,$fn=16);}}

bed_outline();
// 托盘右移到X=21: 齿条延长后local X=-14..246, 全局占X=7..267
translate([21,195,0]) sample_tray();
translate([7,35,0]) side_drive_plate();
translate([168,22,0]) motor_mount_28byj();
translate([171,88,0]) rail_end_block(true);
translate([211,88,0]) rail_end_block(true);
translate([171,122,0]) rail_end_block(false);
translate([211,122,0]) rail_end_block(false);
translate([260,82,0]) extended_drive_gear();
translate([169,165,0]) mechanical_end_stop(true);
translate([211,165,0]) mechanical_end_stop(false);
translate([285,20,0]) support_leg();
translate([285,65,0]) support_leg();
translate([285,110,0]) support_leg();
translate([285,155,0]) support_leg();

// 总包络约X=7..303,Y=20..295,Z=0..103。托盘(含齿条延长段260mm)占X=7..267。
