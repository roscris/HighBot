// ============================================================
// 龙门顶板电子件预览 (不打印)
// 按实拍布局：树莓派4B铝壳、半板面包板 + HW-131、
// 俯视 UVC、针座上的鲁尔/针管加强显示、整洁走线。
// 线束是整理后的示意，不是现场乱线的一比一复制。
// ============================================================

module rpi4_case() {
    // 原点=底面左后；USB / 以太网在 -X 短边（朝面包板一侧）
    w = 88; d = 58; h = 21;
    color("Gainsboro") difference() {
        cube([w, d, h]);
        translate([-1, 7, 5]) cube([7, 13, 8]);
        translate([-1, 22, 5]) cube([7, 13, 8]);
        translate([-1, 38, 6]) cube([7, 14, 9]);
    }
    color("#1C1C1C") {
        translate([-9, 9, 6]) cube([11, 9, 6]);
        translate([-9, 24, 6]) cube([11, 9, 6]);
    }
    color("#2B2B2B")
        translate([-6, 40, 7]) cube([8, 12, 8]);
    color("Gold")
        translate([16, d - 5, h]) cube([51, 3.2, 2.6]);
    color("Silver")
        for (i = [0:4])
            translate([22 + i * 10, 14, h - 0.2]) cube([5, 30, 1.4]);
}

module half_breadboard() {
    color("#F4F1EA") cube([82, 55, 9.5]);
    color("#C0392B") translate([6, 4, 9.5]) cube([70, 1.4, 0.35]);
    color("#2471A3") translate([6, 49.5, 9.5]) cube([70, 1.4, 0.35]);
    color("#D5D0C6")
        for (x = [10:8:72])
            for (y = [12:8:44])
                translate([x, y, 9.2]) cube([1.6, 1.6, 0.6]);
}

module hw131_psu() {
    color("#1A1A1A") cube([52, 34, 15]);
    color("Silver")
        translate([10, -1, 8]) rotate([90, 0, 0])
            cylinder(d=8.5, h=7);
    color("#2C3E50") translate([34, 10, 15]) cube([12, 14, 3.5]);
    color("Gold") translate([18, 13, 15]) cube([7, 8, 2.5]);
}

module uvc_downlook() {
    // 吊在顶板下方，镜头朝 −Z
    color("#1A1A1A") translate([-15, -12.5, 0]) cube([30, 25, 2]);
    color("DimGray") translate([0, 0, -5]) cylinder(d=9, h=5);
    color("SteelBlue") translate([0, 0, -6.2]) cylinder(d=6.5, h=1.4);
    color("Gold") translate([-7, -12.5, 2]) cube([14, 3, 0.7]);
}

module preview_luer_needle() {
    // 比装配件更不透明，针管略加粗以便渲染可见（实物 0.6 mm）
    color("WhiteSmoke") {
        cylinder(d=10, h=7, $fn=24);
        translate([0, 0, 7]) cylinder(d=16, h=3, $fn=6);
        translate([0, 0, 10]) cylinder(d1=5, d2=4.4, h=5, $fn=16);
    }
    color("DodgerBlue")
        translate([0, 0, -8]) cylinder(d1=3.2, d2=5.4, h=8, $fn=20);
    color("Silver")
        translate([0, 0, -8 - 80]) cylinder(d=1.15, h=80, $fn=10);
}

module loom_seg(a, b, d, c) {
    color(c)
        hull() {
            translate(a) sphere(d=d, $fn=8);
            translate(b) sphere(d=d, $fn=8);
        }
}

module deck_electronics(plat_x0, plat_y0, plat_z, plat_t, titrate_cx, titrate_cy) {
    deck_z = plat_z + plat_t;
    cam_cx = titrate_cx + 50;
    cam_cy = titrate_cy;

    // 面包板 + HW-131：顶板左前（实拍左下）
    bb_x = plat_x0 + 22;
    bb_y = plat_y0 + 22;
    translate([bb_x, bb_y, deck_z]) half_breadboard();
    translate([bb_x + 78, bb_y + 10, deck_z]) hw131_psu();

    // 树莓派 4B 铝壳：顶板右后，USB 朝 −X
    pi_x = plat_x0 + 150;
    pi_y = plat_y0 + 118;
    translate([pi_x, pi_y, deck_z]) rpi4_case();

    // 吊装摄像头在顶板下方；顶面无过线圆环
    translate([cam_cx, cam_cy, plat_z - 10]) uvc_downlook();

    // 鲁尔/针管由装配预览的 luer_needle_ref 提供，这里只补电子件。

    // 整洁线束（直角折线，不是乱线）
    gpio = [pi_x + 40, pi_y + 2, deck_z + 24];
    bb_in = [bb_x + 70, bb_y + 40, deck_z + 12];
    mid_g = [pi_x + 8, bb_y + 40, deck_z + 16];
    loom_seg(gpio, [gpio[0], mid_g[1], gpio[2]], 2.4, "#C0392B");
    loom_seg([gpio[0], mid_g[1], gpio[2]], mid_g, 2.4, "#2471A3");
    loom_seg(mid_g, bb_in, 2.4, "#1A5276");

    usb = [pi_x - 4, pi_y + 28, deck_z + 12];
    cam_top = [cam_cx, cam_cy, deck_z + 8];
    usb_mid = [pi_x - 4, cam_cy, deck_z + 18];
    loom_seg(usb, usb_mid, 3.2, "#1C1C1C");
    loom_seg(usb_mid, cam_top, 3.2, "#1C1C1C");
}
