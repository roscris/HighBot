// ----- inlined ivts_beaker_shield_station.scad (OpenSCAD 2026 cannot include from a Chinese path) -----
$fa = 4;
$fs = 0.4;
EPS = 0.01;

/* ── 显示选择 ── */
part = "plate";      // "plate" | "body" | "lid" | "clip" | "assembly" | "bank"
station_no = "01";   // 正面徽标编号（每台改一个号再打印）

/* ── 烧杯实测参数 ── */
bk_body_d  = 53.0;   // 杯身最大直径
bk_mouth_d = 57.0;   // 杯口直径（不含嘴）
bk_h       = 72.0;   // 总高

/* ── 软管参数 ── */
tube_od = 4.0;
tube_id = 2.0;

/* ── 主体（body）参数 ── */
bore_d   = 59.5;             // 内腔直径：杯口57 + 2.5 间隙
floor_t  = 3.0;              // 底板厚
expose_h = 12.0;             // 杯口高出主体的外露段（装卸抓握区）
AF       = 72.0;             // 八角塔对边宽度（across flats）
spigot_d = 66.5;             // 顶部圆台（盖扣合面）直径
spigot_h = 10.0;             // 圆台高度
body_h   = floor_t + bk_h - expose_h;   // = 63，主体总高
oct_h    = body_h - spigot_h;           // = 53，八角段高度
rib_top  = 28.0;             // 底部定心肋顶高
rib_id   = 54.0;             // 定心肋内切直径（杯身53 + 1 间隙）

/* ── 盖（lid）参数 ── */
fit_cl    = 0.30;            // 裙边-圆台单边间隙
skirt_h   = 10.0;            // 遮光裙深度（= spigot_h）
wall_h    = 15.0;            // 圆台顶以上的盖腔壁高（罩住外露杯口12+3余量）
crown_h   = 10.0;            // 实心冠部高度（含 45° 冠面倒角）
crown_ch  = 5.0;             // 45° 冠面倒角宽
lid_top_h = wall_h + crown_h;   // = 25，圆台顶以上的盖体总高
guide_r   = 18.5;            // 导管立柱轴线到中心距离
guide_od  = 9.0;             // 导管立柱外径
guide_id  = 4.8;             // 导管内孔（软管4.0 + 0.8 顺滑滑动）
guide_gap = 3.4;             // C 形开口宽（<4.0，软管不会侧向脱出）
guide_tip_z = 10.0;          // 立柱底端绝对高度（杯内底约6 → 底端悬空）
boss_d    = 13.0;            // 立柱顶部加厚段直径（喉部漏斗壁厚保障）
port_d    = 5.2;             // 45° 入管孔径

/* ── 燕尾拓展参数 ── */
dt_depth  = 3.4;             // 母槽深
dt_mouth  = 6.5;             // 母槽表面开口宽
dt_root   = 10.5;            // 母槽底部宽（燕尾大端）
dt_z0     = 4.0;             // 槽下端（卡扣落底限位）
dt_cl     = 0.15;            // 公件单边间隙
clip_h    = 30.0;            // 连接卡高度
bank_gap  = 0.6;             // 并联时两站立面间距（由卡扣腰肩定义）

/* ── 派生量 ── */
bore_r    = bore_d / 2;
ceil_z    = body_h + wall_h;           // 盖内顶面绝对高度 = 78
guide_len = ceil_z - guide_tip_z;      // 导管立柱长度 = 68
dt_ztop   = body_h + 0.6;              // 槽贯通圆台顶（圆台 r33.25 悬挑在
                                       // 槽根 32.6 之上，不切穿会夹死卡扣；
                                       // 槽根离内腔仍有 2.85 实体壁，不漏光）
clip_half = bank_gap / 2 + dt_depth - 0.15;   // 卡扣半宽（放平用）
insert_len = crown_h / cos(45)         // 45° 斜孔段 ≈ 14.1
           + guide_len                 // 导管立柱段
           + 4                         // 底端斜口到玻璃底
           + 8;                        // 沉孔外余量
echo(str("软管建议插入深度 ≈ ", round(insert_len), " mm"));

/* ════════════════════════════════════════════════════════════
   基础形状
   ════════════════════════════════════════════════════════════ */

// 对边宽 af 的正八边形（平边朝向 ±X/±Y），圆角 r
module oct(af, r = 2) {
    offset(r = r) offset(delta = -r)
        rotate(22.5) circle(d = af / cos(22.5), $fn = 8);
}

/* ════════════════════════════════════════════════════════════
   主体
   ════════════════════════════════════════════════════════════ */

// 燕尾母槽（+X 立面；截面在 XY、沿 Z 拉伸，槽口朝 +X）
// 槽顶贯通到圆台顶上方，卡扣自顶部滑入，底端 dt_z0 落底限位。
module dovetail_slot() {
    flat_x = AF / 2;
    pts = [
        [flat_x + EPS,      -dt_mouth / 2],
        [flat_x + EPS,       dt_mouth / 2],
        [flat_x - dt_depth,  dt_root / 2],
        [flat_x - dt_depth, -dt_root / 2],
    ];
    pts_wide = [
        [flat_x + EPS,      -dt_mouth / 2 - 1.2],
        [flat_x + EPS,       dt_mouth / 2 + 1.2],
        [flat_x - dt_depth,  dt_root / 2 + 1.2],
        [flat_x - dt_depth, -dt_root / 2 - 1.2],
    ];
    translate([0, 0, dt_z0]) linear_extrude(dt_ztop - dt_z0) polygon(pts);
    // 槽顶导入喇叭口（最后 3.5mm 渐宽，直至完全敞开）
    hull() {
        translate([0, 0, dt_ztop - 3.5]) linear_extrude(EPS) polygon(pts);
        translate([0, 0, dt_ztop]) linear_extrude(EPS) polygon(pts_wide);
    }
}

// 单条定心肋：竖直贴内壁，顶端 45° 导入倒角
module centering_rib() {
    rib_t = (bore_d - rib_id) / 2;   // 径向凸出 2.75
    translate([rib_id / 2, -3, floor_t])
        difference() {
            cube([rib_t + 1.5, 6, rib_top - floor_t]);
            translate([-EPS, -EPS, rib_top - floor_t - rib_t - 0.5])
                rotate([0, -45, 0])
                    cube([rib_t * 3, 6 + 2 * EPS, rib_t * 3]);
        }
}

// 正面徽标：0.7 深凹面板 + 1.4 深 "IVTS"/编号刻字（由外向内切）
module front_badge() {
    translate([0, AF / 2 - 0.7, 28]) rotate([90, 0, 180])
        linear_extrude(1.0) offset(r = 2) square([17, 34], center = true);
    translate([0, AF / 2 - 1.4, 28]) rotate([90, 0, 180]) {
        translate([0, 9, 0]) linear_extrude(1.7)
            text("IVTS", size = 6, font = "Arial:style=Bold",
                 halign = "center", valign = "center");
        translate([0, -7, 0]) linear_extrude(1.7)
            text(station_no, size = 11, font = "Arial:style=Bold",
                 halign = "center", valign = "center");
    }
}

module body() {
    difference() {
        union() {
            // 八角塔身（底缘 1.5 收口防象脚）
            hull() {
                linear_extrude(1.5) oct(AF - 3);
                translate([0, 0, 1.5]) linear_extrude(oct_h - 1.5) oct(AF);
            }
            // 顶部扣合圆台 + 顶缘导入倒角
            translate([0, 0, oct_h - EPS])
                cylinder(h = spigot_h - 1 + EPS, d = spigot_d);
            translate([0, 0, body_h - 1])
                cylinder(h = 1, d1 = spigot_d, d2 = spigot_d - 2);
        }

        // 内腔（烧杯下段 60mm；杯口外露 12mm 供抓取）
        translate([0, 0, floor_t]) cylinder(h = body_h, d = bore_d);
        // 腔口导入倒角（顶缘保留 0.75 壁厚，避免零厚刀口）
        translate([0, 0, body_h - 3])
            cylinder(h = 3 + EPS, d1 = bore_d, d2 = 63.0);

        // 燕尾母槽（±X 两立面）
        dovetail_slot();
        mirror([1, 0, 0]) dovetail_slot();

        // 环形装饰刻线 ×2
        for (z = [12, 44])
            translate([0, 0, z]) linear_extrude(1.4, center = true)
                difference() { oct(AF + 1.4); oct(AF - 1.4); }

        // 正面徽标
        front_badge();

        // 底面脚垫凹位 ×4（贴 Ø10 橡胶脚垫）
        for (a = [45 : 90 : 315]) rotate(a)
            translate([25, 0, -EPS]) cylinder(h = 1.0 + EPS, d = 10.2);
    }

    // 底部定心肋 ×4（45° 方位，避开正面徽标薄壁）
    for (a = [45 : 90 : 315]) rotate(a) centering_rib();
}

/* ════════════════════════════════════════════════════════════
   遮光盖（建模基准：Z=0 为主体圆台顶面 = 绝对高度 63，安装姿态）
   ════════════════════════════════════════════════════════════ */

// C 形导管立柱：外径9、顶部加厚喉部，经杯口直达杯底，底端 30° 斜口
module tube_guide() {
    translate([0, -guide_r, wall_h - guide_len]) difference() {
        union() {
            cylinder(h = guide_len, d = guide_od);
            // 顶部加厚段（喉部漏斗需要壁厚），缓锥融入
            translate([0, 0, guide_len - 8])
                cylinder(h = 8, d1 = guide_od, d2 = boss_d);
        }
        // 内孔
        translate([0, 0, -EPS])
            cylinder(h = guide_len + 2 * EPS, d = guide_id);
        // 喉部漏斗：45° 斜孔 → 竖直导管的圆滑过渡
        translate([0, 0, guide_len - 4])
            cylinder(h = 4 + EPS, d1 = guide_id, d2 = 8.0);
        // C 形开口（朝 +Y = 杯中心；宽 3.4 < 软管 4.0，不会侧向脱出。
        // 止于加厚段之下：喉部漏斗保持整圈壁，斜入的软管不会挂边）
        translate([-guide_gap / 2, 0, -EPS])
            cube([guide_gap, boss_d, guide_len - 8 + EPS]);
        // 底端 30° 斜口：外侧(-Y)切高、内侧留低唇，软管尖端被导向杯底
        rotate([-30, 0, 0])
            translate([-guide_od, -guide_od, -2 * guide_od])
                cube([2 * guide_od, 2 * guide_od, 2 * guide_od]);
    }
}

// 45° 入管斜孔：冠顶面 → 盖内顶面处的导管喉部
module port_bore() {
    translate([0, -guide_r, wall_h]) rotate([45, 0, 0]) {
        // 主孔（贯穿实心冠部）
        translate([0, 0, -2]) cylinder(h = 26, d = port_d);
        // 顶面沉孔漏斗（跨越平顶与冠面倒角，导管入口）
        translate([0, 0, 10.14]) cylinder(h = 9, d1 = port_d, d2 = 12);
    }
}

// 顶面刻字：中心 IVTS + 液滴徽记，入管口旁标注插入深度
module top_engraving() {
    translate([0, 0, lid_top_h - 0.6]) linear_extrude(0.7) {
        translate([0, 7]) text("IVTS", size = 7, font = "Arial:style=Bold",
                               halign = "center", valign = "center");
        // 液滴徽记（圆 + 三角）
        translate([0, -5]) {
            circle(d = 6);
            polygon([[-3, 1.0], [3, 1.0], [0, 7.2]]);
        }
        // 插入深度复核（口旁，朝外读）
        translate([0, -18]) rotate(180)
            text(str("PUSH ", round(insert_len), "mm"), size = 3.2,
                 font = "Arial:style=Bold", halign = "center",
                 valign = "center");
    }
}

module lid() {
    difference() {
        union() {
            // 一体壳壁：遮光裙(-10..0 扣圆台) + 盖腔壁(0..15 罩外露杯口)
            translate([0, 0, -skirt_h]) linear_extrude(skirt_h + wall_h)
                difference() {
                    oct(AF);
                    circle(d = spigot_d + 2 * fit_cl);
                }
            // 实心冠部：直壁 + 45° 冠面倒角 + 平顶
            // （倒角高差=径向内收=5，倒置打印时恰为 45° 自支撑面）
            hull() {
                translate([0, 0, wall_h - EPS])
                    linear_extrude(crown_h - crown_ch - 1) oct(AF);
                translate([0, 0, lid_top_h - 1])
                    linear_extrude(1) oct(AF - 2 * crown_ch);
            }
        }
        // 裙口导入倒角
        translate([0, 0, -skirt_h - EPS])
            cylinder(h = 1.5, d1 = spigot_d + 2 * fit_cl + 3,
                              d2 = spigot_d + 2 * fit_cl);
        // 45° 入管孔
        port_bore();
        // 顶面刻字
        top_engraving();
    }

    // 锁位微凸点 ×4，置于 45° 对角（±X 圆台面被燕尾槽切出凹口，
    // 对角布置保证任意盖向至少两颗压在实体面上；约 0.25 干涉）
    for (a = [45 : 90 : 315]) rotate(a)
        translate([34.15, 0, -6.5]) sphere(r = 1.15);

    // 导管立柱
    tube_guide();
}

/* ════════════════════════════════════════════════════════════
   燕尾连接卡（双公 H 形，把两站并排锁死）
   ════════════════════════════════════════════════════════════ */

module clip() {
    m_root  = dt_mouth - 2 * dt_cl;   // 穿过槽口的颈宽
    m_tip   = dt_root  - 2 * dt_cl;   // 槽底处的燕尾大端宽
    m_depth = dt_depth - 0.15;        // 单侧入槽深
    hw      = bank_gap / 2;
    pts = [
        [ hw,            -m_root / 2],
        [ hw + m_depth,  -m_tip  / 2],
        [ hw + m_depth,   m_tip  / 2],
        [ hw,             m_root / 2],
        [-hw,             m_root / 2],
        [-hw - m_depth,   m_tip  / 2],
        [-hw - m_depth,  -m_tip  / 2],
        [-hw,            -m_root / 2],
    ];
    // 底端 3mm 相似收锥便于对准滑入（linear_extrude+scale 保持 H 形凹腰，
    // 不能用 hull —— 凸包会把腰部豁口填实，卡扣将无法进槽）
    translate([0, 0, 3]) mirror([0, 0, 1])
        linear_extrude(3, scale = 0.82) polygon(pts);
    translate([0, 0, 3 - EPS]) linear_extrude(clip_h - 3) polygon(pts);
}

/* ════════════════════════════════════════════════════════════
   预览辅助（% 虚影仅 F5 预览可见）
   ════════════════════════════════════════════════════════════ */

module beaker_ghost() {
    %translate([0, 0, floor_t]) {
        cylinder(h = bk_h - 4, d = bk_body_d);
        translate([0, 0, bk_h - 4])
            cylinder(h = 4, d1 = bk_body_d, d2 = bk_mouth_d);
        // 杯嘴示意
        translate([0, bk_mouth_d / 2 - 3, bk_h - 6])
            rotate([-20, 0, 0]) cylinder(h = 7, d1 = 11, d2 = 14);
    }
}

module tube_ghost() {
    %color("cyan", 0.5) {
        translate([0, -guide_r, guide_tip_z - 5])
            cylinder(h = ceil_z - guide_tip_z + 5, d = tube_od);
        translate([0, -guide_r, ceil_z]) rotate([45, 0, 0])
            cylinder(h = 32, d = tube_od);
    }
}

module station_solid() {
    body();
    translate([0, 0, body_h]) lid();
}

module station_assembly(cutaway = true) {
    difference() {
        union() {
            body();
            translate([0, 0, body_h]) lid();
        }
        if (cutaway)   // 剖视：去掉 +X 半边（仅预览用，非打印件）
            translate([0, -200, -60]) cube([200, 400, 300]);
    }
    beaker_ghost();
    tube_ghost();
}

/* ════════════════════════════════════════════════════════════
   输出（单独打开本文件时才实例化；被总装 include 时设 IVTS_SHIELD_LIB）
   ════════════════════════════════════════════════════════════ */
// ----- end inlined shield station -----
// ============================================================
// 当前项目总装预览 - HighBot_v7.6f.scad
// 组成: 4孔直线样品滑台 + 固定滴定龙门架（摄像头/泵/针管）
// 几何由当前滑台v14与固定滴定龙门架装配同步。
// 坐标说明: CAD托盘左边缘RIGHT/LEFT为206/14；软件X0接触面坐标为216/24，二者固定相差10mm。
// Z说明: 总装将龙门架与试剂架整体抬高3mm，使其桌面基准与滑台-103一致；零件自身尺寸不拉伸。
// ============================================================
// ============================================================
// 内嵌同步: 当前直线样品滑台11号v14装配模块(模块名保留v13以兼容调用处)
// ============================================================
module linear_stage_v13_assembly(show_stirrer=true, tray_state="RIGHT", show_opposite_ghost=false) {
// ============================================================
// 直线样品滑台 - 零件 #11: 完整装配预览 Assembly Preview v14
// 不打印: 500mm光轴 + 28BYJ倒装电机座/16号一体延长轴传动空间检查
//
// v14重点修复(已同步到本内嵌副本):
//   - 02号v9托盘一体齿条两端各延长14mm(232→260): 托盘压到机械挡块时
//     小齿轮啮合窗口内保持3~4颗整齿, 不再只剩单颗残齿。
//   - 09号v6端部支座沿Y向顶棱切1.6×10通长让位槽, 供延长段通过。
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
                // 全局Z=13..23, 覆盖02号v9托盘齿条延长段Z=14..22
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
            // 齿条延长段(02号v9): 两端各+14mm, 托盘压到挡块时小齿轮保持3~4齿啮合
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

    active_x0 = tray_state == "LEFT" ? tray_x0_last : tray_x0_first;
    opposite_x0 = tray_state == "LEFT" ? tray_x0_first : tray_x0_last;
    if (show_stirrer) stirrer_preview();
    support_legs_preview(); base_plate_preview(); seam_splice_plates_preview();
    side_motor_plate_preview(); rail_end_blocks_preview(); rail_preview(-32); rail_preview(32);
    tray_preview(active_x0); rack_and_drive_preview(); mechanical_stops_preview();
    for (i=[0:sample_count-1]) bottle_open(active_x0 + first_hole_x + i*pitch);
    if (show_opposite_ghost) {
        %tray_preview(opposite_x0);
        for (i=[0:sample_count-1]) %bottle_open(opposite_x0 + first_hole_x + i*pitch);
    }
}
// ============================================================
// 顶板电子件（树莓派 / 面包板 / HW-131）
// ============================================================
module rpi4_case() {
    w = 88; d = 58; h = 16;
    color("#2E7D32") translate([-1.5, -1.5, 0]) cube([w + 3, d + 3, 1.6]);
    color("Gainsboro") cube([w, d, h]);
    color("#1C1C1C") {
        translate([-10, 8, 3]) cube([12, 10, 7]);
        translate([-10, 22, 3]) cube([12, 10, 7]);
    }
    color("#37474F") translate([-8, 38, 4]) cube([10, 14, 9]);
    color("Gold") translate([14, d - 4, h]) cube([52, 3.4, 3]);
    color("#90A4AE")
        for (i = [0:3]) translate([24 + i * 12, 16, h]) cube([7, 26, 2.2]);
}
// 400 孔半板 82.5×55；两侧红/蓝电源轨 + 中间凹槽
module half_breadboard() {
    color("#F4F1EA") cube([82.5, 55, 9.5]);
    color("#C0392B") {
        translate([4, 2.4, 9.5]) cube([74, 2.0, 0.45]);
        translate([4, 7.2, 9.5]) cube([74, 2.0, 0.45]);
    }
    color("#2471A3") {
        translate([4, 45.8, 9.5]) cube([74, 2.0, 0.45]);
        translate([4, 50.6, 9.5]) cube([74, 2.0, 0.45]);
    }
    color("#D6D0C6") translate([3, 26.4, 8.9]) cube([76.5, 2.2, 0.7]);
    color("#D4CFC6") {
        for (x = [6:2.54:76]) for (y = [12:2.54:24])
            translate([x, y, 9.15]) cube([1.1, 1.1, 0.5]);
        for (x = [6:2.54:76]) for (y = [31:2.54:43])
            translate([x, y, 9.15]) cube([1.1, 1.1, 0.5]);
    }
}
// HW-131 / MB102：跨面包板电源轨；X=沿板长 32.5，Y=跨轨 52.5
module hw131_psu() {
    color("#111111") cube([32.5, 52.5, 12]);
    color("Silver") translate([32.5, 10, 6.2]) rotate([0, 90, 0])
        cylinder(d=9.0, h=7.0, $fn=20);
    color("#CFD8DC") translate([31.6, 22, 2.2]) cube([8.2, 13.2, 7.0]);
    color("#37474F") translate([32.5, 24.2, 3.4]) cube([7.4, 8.8, 4.6]);
    color("White") translate([11, 41, 12]) cube([8, 8, 4.2]);
    color("#2ECC71") translate([7, 44.5, 12]) cylinder(d=2.4, h=1.4, $fn=10);
    for (y = [6, 26]) {
        color("#1A1A1A") translate([12, y, 12]) cube([9, 10, 3.4]);
        color("#F1C40F") translate([14.2, y + 3.4, 15.2]) cube([4.4, 2.6, 5.2]);
    }
    color("Gold")
        for (sy = [3.2, 49.0]) for (sx = [6, 26])
            translate([sx, sy, -6]) cube([0.7, 0.7, 6.5]);
}
// L9110S 28×21：+X 绿端子，−X 六针弯排，两颗 SOP-8
module l9110s_ref() {
    w = 28; d = 21;
    color("#1565C0") difference() {
        cube([w, d, 1.6]);
        translate([w - 4.2, 4.2, -0.2]) cylinder(d=3.2, h=2, $fn=16);
    }
    color("#2E7D32") translate([w - 6.4, 1.6, 1.6]) cube([6.4, 17.8, 8.4]);
    color("#1B5E20")
        for (i = [0:3]) translate([w - 5.4, 2.6 + i * 4.2, 6.6]) cube([4.4, 2.6, 3.4]);
    color("Silver")
        for (i = [0:3]) translate([w - 3.2, 3.9 + i * 4.2, 9.8]) cylinder(d=1.5, h=1.1, $fn=8);
    color("#1A1A1A") translate([-7.2, 3.2, 1.8]) cube([7.4, 14.6, 2.6]);
    color("Gold")
        for (i = [0:5]) translate([-6.6, 4.2 + i * 2.2, 2.6]) cube([8.2, 0.55, 0.55]);
    color("#111111") {
        translate([7.5, 3.2, 1.6]) cube([6.2, 6.8, 1.7]);
        translate([7.5, 11.0, 1.6]) cube([6.2, 6.8, 1.7]);
    }
}
// 绿板 ULN2003：DIP-16、白 5P 电机座、四灯、IN1–IN7
module uln2003_ref() {
    w = 35; d = 32;
    color("#2E7D32") cube([w, d, 1.6]);
    color("#111111") translate([6, 8, 1.6]) cube([9.6, 19.8, 4.4]);
    color("Silver")
        for (i = [0:7]) {
            translate([4.6, 9.2 + i * 2.4, 1.6]) cube([1.6, 0.5, 1.2]);
            translate([15.4, 9.2 + i * 2.4, 1.6]) cube([1.6, 0.5, 1.2]);
        }
    color("WhiteSmoke") translate([21, 22.2, 1.6]) cube([12.2, 8.2, 6.8]);
    color("Gold")
        for (i = [0:4]) translate([22.4 + i * 2.2, 28.8, 4.2]) cube([0.6, 4.2, 0.6]);
    color("#1A1A1A") translate([1.2, -2.4, 1.6]) cube([18.5, 6.2, 2.2]);
    color("Gold")
        for (i = [0:6]) translate([2.2 + i * 2.54, -2.0, 2.0]) cube([0.6, 5.6, 0.6]);
    color("Gold") {
        translate([27.2, 1.6, 1.6]) cube([0.7, 6, 0.7]);
        translate([30.4, 1.6, 1.6]) cube([0.7, 6, 0.7]);
    }
    color("#F1C40F") translate([27.6, 6.2, 2.4]) cube([2.8, 4.4, 5.2]);
    for (i = [0:3])
        color("#E74C3C") translate([22.4 + i * 2.7, 16.2, 1.6]) cylinder(d=1.8, h=1.2, $fn=10);
    color("#E67E22") translate([19.5, 4.8, 1.6]) cube([3.4, 2.6, 1.9]);
}
module uvc_downlook() {
    color("#1A1A1A") translate([-15, -12.5, 0]) cube([30, 25, 2]);
    color("DimGray") translate([0, 0, -5]) cylinder(d=9, h=5);
    color("SteelBlue") translate([0, 0, -6.2]) cylinder(d=6.5, h=1.4);
    color("Gold") translate([-7, -12.5, 2]) cube([14, 3, 0.7]);
}
module loom_seg(a, b, d, c) {
    color(c) hull() {
        translate(a) sphere(d=d, $fn=8);
        translate(b) sphere(d=d, $fn=8);
    }
}
// YZ 平面外凸半圆：整段 y>=y0，圆角不会扫进后横梁
module loom_drape_yz(x, y0, z_hi, z_lo, r, d, col) {
    n = 16;
    color(col) {
        for (k = [0:n-1]) {
            a0 = 90*k/n;
            a1 = 90*(k+1)/n;
            hull() {
                translate([x, y0 + r*sin(a0), z_hi - r*(1-cos(a0))]) sphere(d=d, $fn=16);
                translate([x, y0 + r*sin(a1), z_hi - r*(1-cos(a1))]) sphere(d=d, $fn=16);
            }
        }
        hull() {
            translate([x, y0 + r, z_hi - r]) sphere(d=d, $fn=16);
            translate([x, y0 + r, z_lo + r]) sphere(d=d, $fn=16);
        }
        for (k = [0:n-1]) {
            a0 = 90*k/n;
            a1 = 90*(k+1)/n;
            hull() {
                translate([x, y0 + r*cos(a0), z_lo + r*(1-sin(a0))]) sphere(d=d, $fn=16);
                translate([x, y0 + r*cos(a1), z_lo + r*(1-sin(a1))]) sphere(d=d, $fn=16);
            }
        }
    }
}
module hose_run(pts, d=6, col="#E69F00") {
    color(col)
        for (i = [0:len(pts)-2])
            hull() {
                translate(pts[i]) sphere(d=d, $fn=10);
                translate(pts[i+1]) sphere(d=d, $fn=10);
            }
}
function _unit(v) = norm(v) < 0.001 ? [0,0,0] : v / norm(v);
function _cross(a, b) = [
    a[1]*b[2] - a[2]*b[1],
    a[2]*b[0] - a[0]*b[2],
    a[0]*b[1] - a[1]*b[0]
];
function _fillet_tlen(r, a, b, c) =
    let(
        u = _unit(b-a),
        v = _unit(c-b),
        th = acos(min(0.999, max(-0.999, u*v)))
    )
    (th < 8 || th > 170) ? 0
        : min(r * tan(th/2), 0.38*norm(b-a), 0.38*norm(c-b));
// 吊装叉臂 rotate([0,0,90]) 后，托架 Y- 线缆凹槽的世界坐标
function cam_notch_pt(cam_cx, cam_cy, plat_z, out_y=0) =
    let(
        wall_c=1.8, tol_c=0.3,
        tray_d=25+wall_c*2+tol_c*2,
        tray_base=2, pcb_t=1.5, lid_gap=5.5,
        tab_cz=tray_base+(pcb_t+lid_gap+1.5+0.4+1.0)/2,
        lx=15-9.6,
        ly=-tray_d/2-out_y,
        lz=tray_base+(pcb_t+lid_gap)/2-tab_cz,
        y1=ly*cos(45)-lz*sin(45),
        z1=ly*sin(45)+lz*cos(45)
    )
    [cam_cx - y1, cam_cy + lx, plat_z - 3 + z1 - 16];
module hose_fillet(a, b, c, r, d, n=12) {
    u = _unit(b-a);
    v = _unit(c-b);
    th = acos(min(0.999, max(-0.999, u*v)));
    tlen = min(r * tan(th/2), 0.38*norm(b-a), 0.38*norm(c-b));
    r_use = (th > 8 && th < 170 && tlen > 1.2) ? tlen / tan(th/2) : 0;
    npl = _unit(_cross(u, v));
    nu = _unit(_cross(npl, u));
    p0 = b - u*tlen;
    p1 = b + v*tlen;
    cr = p0 + nu*r_use;
    v0 = p0 - cr;
    v1 = p1 - cr;
    e0 = _unit(v0);
    w = v1 - e0*(e0*v1);
    e1 = _unit(w);
    ang = acos(min(1, max(-1, e0*_unit(v1))));
    if (r_use > 1.2 && norm(w) > 0.05)
        for (k = [0:n-1]) {
            t0 = k/n;
            t1 = (k+1)/n;
            hull() {
                translate(cr + r_use*(e0*cos(ang*t0) + e1*sin(ang*t0)))
                    sphere(d=d, $fn=20);
                translate(cr + r_use*(e0*cos(ang*t1) + e1*sin(ang*t1)))
                    sphere(d=d, $fn=20);
            }
        }
}
function _catmull(p0, p1, p2, p3, t) =
    let(t2 = t*t, t3 = t2*t)
    0.5 * (2*p1 + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t2 + (-p0+3*p1-3*p2+p3)*t3);
module hose_spline(pts, d=6, col="#E69F00", n=10) {
    np = len(pts);
    color(col)
        if (np >= 2)
            for (i = [0:np-2]) {
                p0 = pts[max(0, i-1)];
                p1 = pts[i];
                p2 = pts[i+1];
                p3 = pts[min(np-1, i+2)];
                for (k = [0:n-1]) {
                    a = _catmull(p0, p1, p2, p3, k/n);
                    b = _catmull(p0, p1, p2, p3, (k+1)/n);
                    if (norm(b-a) > 0.15)
                        hull() {
                            translate(a) sphere(d=d, $fn=20);
                            translate(b) sphere(d=d, $fn=20);
                        }
                }
            }
}
module hose_smooth(pts, r=20, d=6, col="#E69F00", n=12) {
    np = len(pts);
    color(col)
        if (np >= 2)
            for (i = [0:np-2]) {
                a = pts[i];
                b = pts[i+1];
                L = norm(b-a);
                if (L > 0.3) {
                    u = (b-a)/L;
                    ra = (i==0) ? 0 : _fillet_tlen(r, pts[max(0,i-1)], a, b);
                    rb = (i>=np-2) ? 0 : _fillet_tlen(r, a, b, pts[min(np-1,i+2)]);
                    p0 = a + u*ra;
                    p1 = b - u*rb;
                    if (norm(p1-p0) > 0.2)
                        hull() {
                            translate(p0) sphere(d=d, $fn=20);
                            translate(p1) sphere(d=d, $fn=20);
                        }
                    if (i < np-2 && rb > 1.2)
                        hose_fillet(a, b, pts[min(np-1,i+2)], r, d, n);
                }
            }
}
// 顶板走线：GPIO 沿针与摄像头之间落到面包板。
// USB 不穿板：翻过后围栏外侧再下到吊装摄像头。顶面无圆环、摄像头处无孔。
module deck_electronics(plat_x0, plat_y0, plat_z, plat_t, titrate_cx, titrate_cy, drv_x, drv_y) {
    deck_z = plat_z + plat_t;
    cam_cx = titrate_cx + 50;
    cam_cy = titrate_cy;
    plat_d = 200;
    bb_x = plat_x0 + 155;
    bb_y = plat_y0 + 22;
    pi_x = plat_x0 + 150;
    pi_y = plat_y0 + 118;
    z_hi = deck_z + 18;
    z_lo = deck_z + 7;
    z_over = deck_z + 22;
    z_low = plat_z - 40;
    back_in_y = plat_y0 + plat_d - 24;
    y_out = plat_y0 + plat_d + 28;
    alley_x = cam_cx + 40;
    translate([bb_x, bb_y, deck_z]) half_breadboard();
    translate([bb_x + 50, bb_y + 1.25, deck_z + 9.5]) hw131_psu();
    translate([pi_x, pi_y, deck_z]) rpi4_case();

    // GPIO 排针在铝壳 +Y 边 → 从派左缘上方跨过，沿针与摄像头之间落到面包板左侧
    gpio0 = [pi_x + 40, pi_y + 60, deck_z + 22];
    gpio1 = [plat_x0 + 236, pi_y + 60, deck_z + 22];
    gpio2 = [plat_x0 + 236, bb_y + 58, deck_z + 22];
    gpio3 = [bb_x + 20, bb_y + 58, deck_z + 22];
    gpio4 = [bb_x + 20, bb_y + 30, z_lo];
    hose_spline([gpio0, gpio1, gpio2, gpio3, gpio4], d=2.2, col="#1A5276", n=8);

    // USB：先水平出到板外 +28，再外凸半圆落下（圆心在梁外），板底 z=plat_z-40 接到凹槽
    notch_out = cam_notch_pt(cam_cx, cam_cy, plat_z, 10);
    usb0 = [pi_x - 6, pi_y + 16, deck_z + 7];
    usb1 = [pi_x - 16, pi_y + 10, deck_z + 14];
    usb2 = [pi_x - 16, back_in_y, z_over];
    usb3 = [alley_x, back_in_y, z_over];
    usb4 = [alley_x, y_out, z_over];
    hose_spline([usb0, usb1, usb2, usb3, usb4], d=2.4, col="#1C1C1C", n=8);
    usb5 = [alley_x, y_out, z_low];
    loom_drape_yz(alley_x, y_out, z_over, z_low, 16, 2.4, "#1C1C1C");
    usb6 = [cam_cx + 34, cam_cy + 10, z_low];
    usb7 = [cam_cx + 24, cam_cy + 6, z_low];
    hose_smooth([usb5, usb6, usb7, notch_out], r=10, d=2.4, col="#1C1C1C");

    // 面包板 → L9110S / ULN2003：两条独立走线，不在空中汇合
    l9  = [drv_x + 6, drv_y + 16, deck_z + 6];
    uln_in = [drv_x + 34.5, drv_y - 2, deck_z + 4];
    hose_smooth([
        [bb_x + 6, bb_y + 14, z_lo],
        [bb_x + 6, bb_y + 14, z_hi],
        [drv_x + 8, bb_y + 14, z_hi],
        l9
    ], r=8, d=1.8, col="#5DADE2");
    hose_smooth([
        [bb_x + 12, bb_y + 42, z_lo],
        [bb_x + 12, bb_y + 42, z_hi],
        [drv_x + 34, bb_y + 42, z_hi],
        [drv_x + 34, drv_y - 2, z_hi],
        uln_in
    ], r=8, d=1.8, col="#58D68D");
}
// 28BYJ 五线：从接线盒竖直爬上顶板后沿，沿板面接到 ULN2003 白色 5 针端子。
// 电机世界系 [226,108,46]；白色端子世界系 [219,-47,177.5+gantry_dz]。
module stepper_uln_loom(gantry_dz=0) {
    mx = 226;
    my = 108;
    mz = 46;
    ux = 219;
    uy = -47;
    uz = 177.5 + gantry_dz;
    z_top = uz + 22;
    hose_smooth([
        [mx, my, mz],
        [mx, 112, mz + 10],
        [mx, 112, z_top],
        [205, 96, z_top],
        [205, -20, z_top],
        [ux, uy + 8, z_top - 8],
        [ux, uy + 2, uz + 5],
        [ux, uy, uz]
    ], r=10, d=2.0, col="#F4D03F");
}
// ============================================================
// 内嵌同步: 当前滴定台09号详细装配模块
// ============================================================
module titration_gantry_assembly(center_x=226, center_y=0, show_equipment=true, needle_extension=25) {
// ============================================================
// 装配预览: 滴定站龙门架 (独立桌面框架)
// 跨越搅拌器(210×150mm) + 传送带, 站在桌面上
// 参考 HighBot_v7.6f.scad dispenser_gantry
// 坐标系: 与传送带一致, X=皮带方向, Y=辊轴方向, Z=竖直
// Z=0 = 传送带底板上表面
// ============================================================
$fn = 32;

// ═══════════════════════════════════════════
//  实物参数 (从图片确认)
// ═══════════════════════════════════════════

// 搅拌器 85-1 (用户修正高度100mm)
stir_panel_x = 210; stir_panel_y = 150;
stir_body_x  = 200; stir_body_y = 150; stir_body_h = 100;

// 传送带
roller_spacing = 460;   // v2: 300→460, 滴定位在新传送带中心X=230
belt_z         = 27.5;    // 辊轴中心
pulley_r       = 10;
belt_w         = 30;
side_plate_h   = 55;
side_plate_t   = 3;
frame_inner_w  = 40;
bottom_plate_t = 3;
leg_h          = 103;  // 与11_支撑腿一致; 桌面到传送带底板下表面
overhang       = 20;
plate_len      = roller_spacing + overhang * 2;  // 500mm
bottom_plate_w = frame_inner_w + side_plate_t * 2;  // 46mm

// 桌面Z (传送带坐标系)
table_z = -(bottom_plate_t + leg_h);  // -106

// 皮带面/瓶顶高度
belt_surface = belt_z + pulley_r;        // 37.5
bottle_h     = 74;                       // 试剂瓶总高(实测, 用于碰撞检查)
bottle_top   = belt_surface + 1.5 + bottle_h; // ≈113

// 摄像头模组 HBVCAM F2170HD V22 (PCB 30×25mm)
// PCB板上能用的孔:
//   - 4角半圆缺口 (Ø3 凹缺口, 套在支架4角销柱上)
//   - 镜头两旁2圆孔 (Ø1.6, 镜头中心±9mm X方向, 距镜头边缘5mm, 用销柱穿入)
//   其他焊盘/小圆圈都是SMD不能固定
cam_pcb_x = 30;  cam_pcb_y = 25;  cam_pcb_t = 1.5;
cam_lens_d = 8;   cam_lens_h = 3;
cam_corner_r = 1.5;        // PCB 4角半圆缺口半径
cam_lens_hole_d = 1.6;     // 镜头两旁圆孔Ø1.6
cam_lens_hole_off = 9;     // 圆孔距镜头中心 (X方向, 距镜头边缘5mm)
cam_conn_w = 14; cam_conn_h = 0.6;  // 4针焊盘 V D- D+ G (扁平焊盘, 在底边长边中央)

// 水泵 CJLP19 (水平放置, 管嘴朝上)
// ★ 电机在左, 泵头在右, 管嘴从泵头顶面向上出水 (修正)
// 泵头: ~24(X)×24(Y)×30(Z)mm  (★ v3: 全局 pump_head_w 29.5→24, 匹配 G7 单件实测)
// 电机: Ø12×14.5mm, 水平延伸
// 管嘴: 顶面向上, Ø3.5×5mm ×2
pump_head_len = 24;     // 泵头X
pump_head_w   = 24;     // ★ 泵头Y(宽) v3: 29.5→24 (G7 单件实测一致)
pump_head_h   = 30;     // ★ 实测泵高度 30mm
pump_motor_d  = 12;     // 电机直径
pump_motor_len = 14.5;  // 电机长
pump_total_len = pump_head_len + pump_motor_len; // 38.5mm
pump_port_d   = 3.5;    // 管嘴外径
pump_port_h   = 5;      // 管嘴长(向下)
pump_port_gap = 8;      // 两管嘴间距

// ULN2003 驱动板 (★实测: ~28×25mm, 2个安装孔均在左侧)
uln_x = 28; uln_y = 25; uln_z = 10;
// 安装孔位置 (从板子左下角起算): 左下(5,2), 左上(5,23)
// ★ X距插针侧边缘5mm, Y距上下侧边2mm
uln_hole_1x = 5;  uln_hole_1y = 2;   // 左下孔
uln_hole_2x = 5;  uln_hole_2y = 23;  // 左上孔

// 针管/鲁尔 (实拍确认)
// 2.4鲁尔内纹PP接头 + 23G蓝色平口针管
needle_d = 0.6;       // 23G针管外径 0.6mm
needle_len = 25;      // 23G×25 mm
luer_body_d = 10;     // 鲁尔接头体外径
luer_body_h = 10;     // 鲁尔接头体高度
luer_flange_d = 16;   // 花边法兰外接圆直径
luer_flange_h = 3;    // 花边法兰高度
luer_barb_d = 5;      // 顶部barb外径
needle_hub_d = 5;     // 23G蓝色针座外径
needle_hub_h = 8;     // 针座高度
pp_tube_od = 2.4;     // PP管外径 2.4mm

// 瓶子 (传送带上的74mm试剂瓶)
VOD = 22.5; VH = bottle_h; CAP_H = 0;

// PP管
pp_od = 4;

// ═══════════════════════════════════════════
//  龙门架参数
// ═══════════════════════════════════════════
stir_center_x = roller_spacing / 2;  // 230 (搅拌器/滴定位X中心)

// 龙门架跨距 (必须大于搅拌器)
gantry_x = stir_panel_x + 50;  // 260mm
gantry_y = stir_panel_y + 50;  // 200mm

// 立柱截面
pw = 15;

// 龙门架结构高度
// ★ 恢复原来的正常高度: 立柱打印高度260mm + 15mm横梁。
//   不再用针尖/瓶口反推平台高度; 通过加长针/下探针管让针尖到达瓶口。
platform_t = 4;    // 平台厚度
beam_h = 15;       // 横梁高度
pillar_h = 275;    // 桌面到平台底面 = 260mm立柱 + 15mm横梁
platform_z = table_z + pillar_h;  // 平台底面Z: 当前腿高103时为169mm

// 针尖高度诊断: 加长针后针尖进入瓶口下方, 不再悬在瓶口上方。
// 需要单独加长针/下探支架, 不应降低整架。
needle_holder_bot_t = 14;       // 鲁尔法兰对准固定座Z≈21mm沉孔: origin=底面+14
needle_tip_z = platform_z + platform_t + needle_holder_bot_t - needle_hub_h - needle_len;
needle_tip_target_z = bottle_top - 10;
needle_extra_drop_needed = needle_tip_z - needle_tip_target_z;  // 负值表示针尖已低于目标高度

// 立柱位置 (传送带坐标系)
px1 = stir_center_x - gantry_x/2;              // 100
px2 = stir_center_x + gantry_x/2 - pw;         // 345
py1 = -gantry_y/2;                              // -100
py2 = gantry_y/2 - pw;                          // 85

// 横梁
// beam_h 已在结构高度段定义

// 顶板 (覆盖整个XY横梁框架)
plat_w = gantry_x;  // 260mm (X), 覆盖X横梁
plat_d = gantry_y;  // 200mm (Y), 覆盖Y横梁

// 围栏
rail_h = 20;
rail_t = 3;


// ═══════════════════════════════════════════
//  参考件模型 (不打印, 仅预览)
// ═══════════════════════════════════════════

// 搅拌器
module stirrer_ref() {
    color("RoyalBlue", 0.25)
        translate([-stir_body_x/2, -stir_body_y/2, 0])
            cube([stir_body_x, stir_body_y, stir_body_h]);
    color("WhiteSmoke", 0.3)
        translate([-stir_panel_x/2, -stir_panel_y/2, stir_body_h])
            cube([stir_panel_x, stir_panel_y, 2]);
}

// 传送带简化
module conveyor_ref() {
    // 皮带
    color("DarkSlateGray", 0.15)
        translate([0, -belt_w/2, belt_surface])
            cube([roller_spacing, belt_w, 1.5]);
    // 侧板
    color("SteelBlue", 0.12)
        for (sy = [1, -1])
            translate([-overhang, sy*(frame_inner_w/2+side_plate_t/2)-side_plate_t/2, 0])
                cube([plate_len, side_plate_t, side_plate_h]);
    // 底板
    color("BurlyWood", 0.1)
        translate([-overhang, -bottom_plate_w/2, -bottom_plate_t])
            cube([plate_len, bottom_plate_w, bottom_plate_t]);
    // 支撑腿
    color("DimGray", 0.15)
        for (ex = [-overhang+5, roller_spacing+overhang-20])
            for (sy = [-(bottom_plate_w/2)+2, bottom_plate_w/2-17])
                translate([ex, sy, -bottom_plate_t-leg_h])
                    cube([15, 15, leg_h]);
}

// 瓶子
module bottle_ref() {
    color("LightBlue", 0.25) {
        cylinder(d=VOD, h=VH-CAP_H, $fn=20);
        cylinder(d=VOD, h=1.5, $fn=20);
    }
}



// === CJLP19 Pump Reference (corrected from actual photo) ===
// Horizontal: motor on -X end, pump head on +X end
// Two silicone tubes exit from TOP of pump head (+Z)
// Wires from motor end going downward
// Origin: center-bottom of entire unit
module pump_ref() {
    pump_head_l = pump_head_len;
    motor_d     = pump_motor_d;
    motor_l     = pump_motor_len;
    r_top       = 4;    // top rounding radius
    total_l     = pump_total_len;

    // --- Pump head (white plastic, +X side) ---
    color("WhiteSmoke", 0.9) {
        translate([motor_l/2, 0, pump_head_h/2])
        hull() {
            // Bottom rect
            cube([pump_head_l, pump_head_w, 0.1], center=true);
            // Rounded top
            for (sx=[-1,1], sy=[-1,1])
                translate([sx*(pump_head_l/2-r_top), sy*(pump_head_w/2-r_top), pump_head_h/2-r_top])
                    sphere(r=r_top, $fn=24);
            // Bottom corners
            for (sx=[-1,1], sy=[-1,1])
                translate([sx*(pump_head_l/2-1), sy*(pump_head_w/2-1), -pump_head_h/2+0.5])
                    sphere(r=1, $fn=12);
        }
    }

    // --- Label sticker on pump head ---
    color("White")
        translate([motor_l/2 + pump_head_l/2 - 0.1, 0, pump_head_h*0.55])
            cube([0.2, 14, 10], center=true);

    // --- Small Phillips screw on pump head side ---
    color("Silver")
        translate([motor_l/2 + pump_head_l/2 + 0.1, 0, pump_head_h*0.5])
            rotate([0,90,0])
                cylinder(d=3.5, h=0.8, $fn=12);

    // --- Motor (silver cylinder, -X side) ---
    color("Silver", 0.85)
        translate([-motor_l/2, 0, pump_head_h/2 - 0.5])
            rotate([0, -90, 0])
                cylinder(d=motor_d, h=motor_l, center=true, $fn=30);

    // Motor end cap
    color("DimGray")
        translate([-motor_l, 0, pump_head_h/2 - 0.5])
            rotate([0, -90, 0])
                cylinder(d=motor_d+0.5, h=1.5, $fn=30);

    // --- Wires from motor SIDE (up/down layout, not from end) ---
    motor_cz = pump_head_h/2 - 0.5;  // 电机中心Z
    color("DodgerBlue", 0.7)
        translate([-total_l/2 + 3, 0, motor_cz + motor_d/2 + 0.5])
            rotate([0, 90, 0])
                cylinder(d=0.8, h=20, $fn=16);
    color("Black", 0.7)
        translate([-total_l/2 + 3, 0, motor_cz - motor_d/2 - 0.5])
            rotate([0, 90, 0])
                cylinder(d=0.8, h=20, $fn=16);

    // --- Nozzles (TOP, X-axis spacing, pointing UP) ---
    nozzle_od = 3.5;
    nozzle_h  = 5;
    nozzle_sp = 8;
    for (dx = [-nozzle_sp/2, nozzle_sp/2]) {
        color("WhiteSmoke")
            translate([motor_l/2 + 2 + dx, 0, pump_head_h - 0.1])
                cylinder(d=nozzle_od, h=nozzle_h, $fn=24);
    }
}



// 摄像头模组 HBVCAM F2170HD V22 (30×25×1.5mm)
// 真实结构:
//   - 4角半圆缺口 (r=1.5, 凹陷, 套在支架销柱上)
//   - 镜头模块居中, 两旁2圆孔 Ø1.6 (距镜头中心±6mm Y方向)
//   - 4针接口 (V D- D+ G) 在底边长边 Y=0 中央
// 原点 = PCB左下角, 镜头面朝下(-Z)
module camera_ref() {
    // PCB板 (含4角半圆缺口, 黑色)
    color("#1a1a1a", 0.9)
        difference() {
            cube([cam_pcb_x, cam_pcb_y, cam_pcb_t]);
            // 4角半圆缺口
            for (cx = [0, cam_pcb_x])
                for (cy = [0, cam_pcb_y])
                    translate([cx, cy, -0.1])
                        cylinder(r=cam_corner_r, h=cam_pcb_t+0.2, $fn=24);
            // 镜头两旁2圆孔 (居中X, Y方向距镜头中心±6mm)
            for (sy = [-cam_lens_hole_off, cam_lens_hole_off])
                translate([cam_pcb_x/2, cam_pcb_y/2 + sy, -0.1])
                    cylinder(d=cam_lens_hole_d, h=cam_pcb_t+0.2, $fn=16);
        }
    // ★ 镜头模块 (居中, 向下凸起)
    color("DimGray", 0.85)
        translate([cam_pcb_x/2, cam_pcb_y/2, -cam_lens_h])
            cube([cam_lens_d, cam_lens_d, cam_lens_h], center=true);
    // ★ 4针接口 V D- D+ G (在Y=0 长边中央)
    color("Gold", 0.7)
        translate([cam_pcb_x/2 - cam_conn_w/2, 0, cam_pcb_t])
            cube([cam_conn_w, 3, cam_conn_h]);
    // 接口引线 (4根, 向Y-延伸表示线缆方向)
    for (i=[0:3])
        color(["Red","Green","White","Black"][i], 0.6)
            translate([cam_pcb_x/2 - 4.5 + i*3, -10, 1.0])
                rotate([90, 0, 0])
                    cylinder(d=0.7, h=10, $fn=4);
    // 背面元件区 (低矮SMD, 不能超过支架cavity 0.8mm余量)
    color("Silver", 0.6)
        translate([cam_pcb_x/2 - 5, cam_pcb_y/2 - 4, cam_pcb_t])
            cube([10, 8, 0.7]);
}

module uln_ref() { uln2003_ref(); }



// === Luer Needle Assembly ===
// 鲁尔从上方塞入针管固定座, barb在顶部接硅胶管, 23G针在底部向下
// 原点 = 针管固定座底面 (= 顶板上表面)
// 鲁尔本体在 Z=0~10 (固定座内), 针座在 -hub_h ~ 0, 针管在更下方
module luer_needle_ref(extra_needle=0) {
    luer_od    = luer_body_d;
    luer_h     = luer_body_h;
    luer_barb_h   = 5;
    hub_h     = 8;
    hub_d_top = 5.5;
    hub_d_mid = 4;
    hub_d_bot = 3;
    needle_od = 0.6;
    needle_len = 25;

    // 鲁尔本体 (Z=0~7, 含底部锥)
    color("White", 0.25)
        translate([0, 0, 0])
            cylinder(d=luer_od, h=luer_h - luer_flange_h, $fn=30);
    // 鲁尔六角法兰
    color("White", 0.3)
        translate([0, 0, luer_h - luer_flange_h])
            cylinder(d=luer_flange_d, h=luer_flange_h, $fn=6);
    // 顶部barb (PP管接头)；硅胶管由装配管路接到此处，不在零件上再画一段
    color("WhiteSmoke")
        translate([0, 0, luer_h])
            cylinder(d1=luer_barb_d, d2=luer_barb_d-0.5, h=luer_barb_h, $fn=20);

    // 针座 (蓝色23G, 在鲁尔下方)
    color("DodgerBlue", 0.9)
        translate([0, 0, -hub_h])
        difference() {
            union() {
                translate([0,0, hub_h*0.4])
                    cylinder(d1=hub_d_mid, d2=hub_d_top, h=hub_h*0.6, $fn=20);
                cylinder(d1=hub_d_bot, d2=hub_d_mid, h=hub_h*0.4, $fn=20);
            }
            translate([0,0,-0.1])
                cylinder(d=1.2, h=hub_h+0.2, $fn=12);
        }
    // 23G针管 (0.6mm)
    color("Silver")
        translate([0, 0, -hub_h - needle_len])
            cylinder(d=needle_od, h=needle_len, $fn=16);
}




// ═══════════════════════════════════════════
//  龙门架打印件
// ═══════════════════════════════════════════

// --- G1 立柱 ×4 ---
// ★ 顶部削减beam_h(15mm), 横梁坐在顶面上
// ★ 顶面2×Ø2.5自攻孔 (X=3, X=12, 接收X横梁竖向螺丝)
module gantry_pillar() {
    cut_h = pillar_h - beam_h;  // 260mm
    difference() {
        cube([pw, pw, cut_h]);
        // 底部M3自攻孔×2
        for (d = [pw/4, pw*3/4])
            translate([d, pw/2, -1])
                cylinder(d=2.5, h=12, $fn=16);
        // ★ 顶面M3自攻孔×2 (X=3, X=12, 深40mm)
        for (dx = [3, 12])
            translate([dx, pw/2, cut_h-40])
                cylinder(d=2.5, h=41, $fn=16);
    }
}

// --- G2 X方向顶梁 ×2 ---
// ★ 每端3孔: 2竖向(X=3,12) + 1水平(X=7.5,Z=7.5)
module x_beam() {
    difference() {
        cube([gantry_x, pw, beam_h]);
        // ★ 两端竖向M3通孔×2 (X=3, X=12)
        for (end_x = [0, gantry_x - pw])
            for (dx = [3, 12])
                translate([end_x + dx, pw/2, -1])
                    cylinder(d=3.4, h=beam_h+2, $fn=16);
        // ★ 两端水平M3通孔×1 (X=7.5, Z=7.5, 连接Y横梁)
        for (end_x = [0, gantry_x - pw])
            translate([end_x + pw/2, -1, beam_h/2])
                rotate([-90, 0, 0])
                    cylinder(d=3.4, h=pw+2, $fn=16);
        // 顶面M3自攻孔 (顶板拧入)
        for (bx = [30 : 50 : gantry_x - 20])
            translate([bx, pw/2, beam_h - 8])
                cylinder(d=2.5, h=9, $fn=16);
    }
}

// --- G3 Y方向顶梁 ×2 (夹在X横梁之间) ---
// ★ 两端只有Ø2.5自攻孔 (接收X横梁水平螺丝)
module y_beam() {
    inner_y = gantry_y - pw*2;  // 170mm
    difference() {
        cube([pw, inner_y, beam_h]);
        // ★ Y=0端面M3自攻孔 (X=7.5, Z=7.5, 深40mm)
        translate([pw/2, -1, beam_h/2])
            rotate([-90, 0, 0])
                cylinder(d=2.5, h=41, $fn=16);
        // ★ Y=inner_y端面M3自攻孔
        translate([pw/2, inner_y-40, beam_h/2])
            rotate([-90, 0, 0])
                cylinder(d=2.5, h=41, $fn=16);
        // 顶面M3自攻孔 (顶板拧入)
        for (by = [20 : 50 : inner_y - 10])
            translate([pw/2, by, beam_h - 8])
                cylinder(d=2.5, h=9, $fn=16);
    }
}

// --- G4 顶板 (260×200mm, 覆盖XY横梁, 集成围栏) ---
// 直接坐在横梁顶面, 自攻螺丝从上拧入横梁
// 四周集成20mm围栏 (在横梁内侧区域)
// ★ 所有管路在顶板上方, 顶板只有 ø3.4螺丝通孔 + 中心ø15针管孔 + 镜头孔
module top_platform() {
    titrate_x = plat_w / 2;
    titrate_y = plat_d / 2;
    // 摄像头支架中心 = 滴定中心X+50 (避免与针管座重叠, 净间隙18mm)
    cam_cx = titrate_x + 50;
    cam_cy = titrate_y;
    cam_base_w_local = cam_pcb_x + 4.2;   // 34.2 (PCB + 2×1.8壁 + 2×0.3容差)
    cam_base_d_local = cam_pcb_y + 4.2;   // 29.2

    // 泵固定座位置 (平台坐标, 在横梁内侧)
    pump_bx = pw + 5;
    pump_by = pw + 5;
    pb_ox = pump_total_len + 0.5 + 2.5*2;  // 与G7泵固定座外形一致
    pb_oy = 24 + 0.5 + 1.25*2;          // ★ ~27mm (实测泵宽24mm)

    difference() {
        union() {
            // 底板
            cube([plat_w, plat_d, platform_t]);
            // ★ 集成围栏 (横梁内侧, 高rail_h=20mm)
            translate([pw, pw, platform_t])
                cube([plat_w - pw*2, rail_t, rail_h]);
            translate([pw, plat_d - pw - rail_t, platform_t])
                cube([plat_w - pw*2, rail_t, rail_h]);
            translate([pw, pw, platform_t])
                cube([rail_t, plat_d - pw*2, rail_h]);
            translate([plat_w - pw - rail_t, pw, platform_t])
                cube([rail_t, plat_d - pw*2, rail_h]);
        }

        // ★ 中心滴定孔 Ø15 (只贯穿顶板4mm, 不穿透围栏!)
        translate([titrate_x, titrate_y, -1])
            cylinder(d=15, h=platform_t + 2, $fn=24);

        // ★ 摄像头改为吊装在顶板下方 → 不再需要镜头孔
        //   (镜头朝下直视瓶口, 不被顶板/针管遮挡)

        // ★ 泵固定座M3通孔×4 (Ø3.4, 螺丝从顶板下方穿过→拧入泵座Ø2.5自攻孔)
        for (dx = [pump_bx + 8, pump_bx + pb_ox - 8])
            for (dy = [pump_by + 6, pump_by + pb_oy - 6])
                translate([dx, dy, -1])
                    cylinder(d=3.4, h=platform_t+2, $fn=16);

        // ★ 针管固定座M3通孔×2 (Ø3.4, ±12mm, 螺丝从下穿入针管座底)
        for (dx = [-12, 12])
            translate([titrate_x + dx, titrate_y, -1])
                cylinder(d=3.4, h=platform_t+2, $fn=16);

        // ★ 摄像头叉臂连接板M3通孔×2 (Ø3.4)
        // ★ 叉臂在装配时旋转了-90°, 叉臂局部X±10→装配Y±10
        for (dy = [-10, 10])
            translate([cam_cx, cam_cy + dy, -1])
                cylinder(d=3.4, h=platform_t+2, $fn=16);

        // ★ ULN2003驱动板M3自攻孔×2 (Ø2.5, 对角布局, 泵座右侧)
        uln_bx = pump_bx + pb_ox + 10;
        uln_by = pump_by;
        // 左上孔 (3, 22), 右下孔 (25, 3)
        translate([uln_bx + uln_hole_1x, uln_by + uln_hole_1y, -1])
            cylinder(d=2.5, h=platform_t+2, $fn=16);
        translate([uln_bx + uln_hole_2x, uln_by + uln_hole_2y, -1])
            cylinder(d=2.5, h=platform_t+2, $fn=16);

        // ★ 立柱固定M3通孔 (Ø3.4, 4个立柱角各2个, 螺丝穿过→拧入立柱顶面Ø2.5)
        for (corner_x = [0, plat_w - pw])
            for (corner_y = [0, plat_d - pw])
                for (dx = [3, 12])
                    translate([corner_x + dx, corner_y + pw/2, -1])
                        cylinder(d=3.4, h=platform_t+2, $fn=16);

        // ★ 横梁固定自攻孔 (顶板从上方拧入横梁)
        // X横梁 (Y=pw/2 和 plat_d-pw/2)
        for (by = [pw/2, plat_d - pw/2])
            for (bx = [30 : 50 : plat_w - 20])
                translate([bx, by, -1])
                    cylinder(d=2.5, h=platform_t+2, $fn=16);
        // Y横梁 (X=pw/2 和 plat_w-pw/2, 避开立柱区域)
        for (bx = [pw/2, plat_w - pw/2])
            for (by = [pw + 20 : 50 : plat_d - pw - 10])
                translate([bx, by, -1])
                    cylinder(d=2.5, h=platform_t+2, $fn=16);
        // ★ 围栏已与顶板一体化union, 围栏上无开孔, 连接处也无开孔
    }
}

// --- G5 摄像头支架 (★ 叉形铰链+滑盖, 全M3×8自攻版) ---
module cam_fork_assembly() {
    wall_c = 1.8;  tol_c = 0.3;
    lid_t_c = 1.5;  lid_gap_c = 5.5;   // ★ v3.2: 2.0→5.5
    rail_depth_c = 1.2;  rail_h_c = lid_t_c + 0.4;

    tray_w = cam_pcb_x + wall_c*2 + tol_c*2;
    tray_d = cam_pcb_y + wall_c*2 + tol_c*2;
    tray_base = 2;
    tray_wh = cam_pcb_t + lid_gap_c + lid_t_c + 0.4 + 1.0;
    tab_t = 3;  tab_w = 20;  tab_h = 16;       // ★ v3: 8→20, 10→16 (容锁定弧)
    tab_cz = tray_base + tray_wh / 2;

    fork_gap = tray_w + tab_t*2 + 1;
    fork_wall = 3;  fork_w = fork_gap + fork_wall*2;
    fork_pd = 30;  fork_ph = 3;
    fork_ah = 25;  fork_ad = 24;  piv_up = 9;   // ★ v3: 12→24, 6→9
    arc_r = 8;  lock_angles = [0, 15, 30, 45, 60];

    peg_r = cam_corner_r - 0.15;
    pin_d_local = cam_lens_hole_d - 0.2;
    slot_w = cam_pcb_x + tol_c*2;
    slot_d = cam_pcb_y + tol_c*2;
    rail_z = tray_base + cam_pcb_t + lid_gap_c;

    // ── 叉臂 ──
    color("Teal", 0.7)
    difference() {
        union() {
            translate([-fork_w/2, -fork_pd/2, 0]) cube([fork_w, fork_pd, fork_ph]);
            translate([-fork_w/2, -fork_ad/2, -fork_ah]) cube([fork_wall, fork_ad, fork_ah]);
            translate([fork_w/2-fork_wall, -fork_ad/2, -fork_ah]) cube([fork_wall, fork_ad, fork_ah]);
        }
        for (dx=[-10,10]) translate([dx,0,-0.1]) cylinder(d=2.5, h=fork_ph+0.2, $fn=16);
        for (sx=[-1,1])
            translate([sx*(fork_w/2-fork_wall/2), 0, -fork_ah+piv_up])
                rotate([0,90,0]) cylinder(d=2.5, h=fork_wall+2, center=true, $fn=16);
        translate([fork_w/2-fork_wall/2, 0, -fork_ah+piv_up])
            rotate([0,90,0])
                for (a=lock_angles)
                    translate([arc_r*sin(a), arc_r*cos(a), 0])
                        cylinder(d=3.4, h=fork_wall+2, center=true, $fn=16);
    }

    // ── 托架 (含导轨槽) ──
    color("DarkCyan", 0.7)
    translate([0, 0, -fork_ah+piv_up])
        rotate([45, 0, 0])
            translate([0, 0, -tab_cz]) {
                // ★ v3: 线缆缺口收窄并偏移到 PCB 角部 (4 针接口不在中央, 在 Y=0 长边的角)
                cable_w = 8;
                cable_off_x = cam_pcb_x/2 - 9.6;   // ★ v3.2: 左移2.1mm
                difference() {
                    union() {
                        translate([-tray_w/2, -tray_d/2, 0]) cube([tray_w, tray_d, tray_base]);
                        translate([-tray_w/2, -tray_d/2, 0]) cube([tray_w, wall_c, tray_base+tray_wh]);
                        translate([-tray_w/2, -tray_d/2, 0]) cube([wall_c, tray_d, tray_base+tray_wh]);
                        translate([tray_w/2-wall_c, -tray_d/2, 0]) cube([wall_c, tray_d, tray_base+tray_wh]);
                        // Y+墙 (实心, 旧版滑盖入口已移到 Y- 边)
                        translate([-tray_w/2, tray_d/2-wall_c, 0]) cube([tray_w, wall_c, tray_base+tray_wh]);
                        translate([-tray_w/2-tab_t, -tab_w/2, tab_cz-tab_h/2]) cube([tab_t, tab_w, tab_h]);
                        translate([tray_w/2, -tab_w/2, tab_cz-tab_h/2]) cube([tab_t, tab_w, tab_h]);
                    }
                    translate([-(cam_lens_d+3)/2, -(cam_lens_d+3)/2, -0.1])
                        cube([cam_lens_d+3, cam_lens_d+3, tray_base+0.2]);
                    // PCB口袋
                    translate([-slot_w/2, -slot_d/2, tray_base])
                        cube([slot_w, slot_d, cam_pcb_t+lid_gap_c+0.1]);
                    // ★ Y- 线缆缺口 (★ 偏移到 PCB 角部 — 4 针接口不在 Y=0 长边中央)
                    translate([cable_off_x - cable_w/2, -tray_d/2-0.1, tray_base])
                        cube([cable_w, wall_c+0.2, cam_pcb_t+lid_gap_c+0.1]);
                    // 导轨槽 (从内壁面切入, 贯穿Y-墙)
                    translate([-tray_w/2+wall_c-rail_depth_c, -tray_d/2-0.1, rail_z])
                        cube([rail_depth_c+0.1, tray_d-wall_c+0.1, rail_h_c]);
                    translate([tray_w/2-wall_c-0.1, -tray_d/2-0.1, rail_z])
                        cube([rail_depth_c+0.1, tray_d-wall_c+0.1, rail_h_c]);
                    // Y-滑盖入口 (主体, 翼走导轨槽)
                    translate([-slot_w/2, -tray_d/2-0.1, rail_z])
                        cube([slot_w, wall_c+0.2, rail_h_c]);
                    // ★ Y+墙卡扣凹槽 (snap-fit, 滑盖推入到位后卡住)
                    translate([-4.4/2, tray_d/2-wall_c-0.1, rail_z])
                        cube([4.4, 0.9+0.1, rail_h_c]);
                    // 枢轴孔
                    for (sx=[-1,1])
                        translate([sx*(tray_w/2+tab_t/2), 0, tab_cz])
                            rotate([0,90,0]) cylinder(d=3.4, h=tab_t+1, center=true, $fn=16);
                    // 锁定孔 (★ v3.2: 最下面60°盲孔, 其余通孔)
                    translate([tray_w/2+tab_t/2, 0, tab_cz])
                        rotate([0,90,0]) {
                            for (a=[0,15,30,45])
                                translate([arc_r*sin(a), arc_r*cos(a), 0])
                                    cylinder(d=2.5, h=tab_t+1, center=true, $fn=12);
                        }
                    translate([tray_w/2+tab_t+0.1, 0, tab_cz])
                        rotate([0,-90,0])
                            translate([arc_r*sin(60), arc_r*cos(60), 0])
                                cylinder(d=2.5, h=tab_t-1.0+0.1, $fn=12);
                }
                // ★ 定位销 — 移到 PCB Y+ 角 (远离滑盖入口), 高度降为 cam_pcb_t (不超 PCB 顶面)
                for (dx=[-slot_w/2+tol_c+3, slot_w/2-tol_c-3])
                    translate([dx, slot_d/2-tol_c, tray_base])
                        intersection() {
                            cylinder(r=peg_r, h=cam_pcb_t, $fn=16);
                            translate([-peg_r,-peg_r,0]) cube([peg_r*2, peg_r, cam_pcb_t]);  // D形, 平面朝 Y+
                        }
                for (sx=[-cam_lens_hole_off, cam_lens_hole_off])
                    translate([sx, 0, tray_base]) cylinder(d=pin_d_local, h=cam_pcb_t, $fn=12);
                // 线从 Y- 凹槽进出，不穿壳体
                color("#1C1C1C")
                    hull() {
                        translate([cable_off_x, -tray_d/2 + 1.2, tray_base + 3.2])
                            sphere(d=2.2, $fn=8);
                        translate([cable_off_x, -tray_d/2 - 10, tray_base + 3.2])
                            sphere(d=2.2, $fn=8);
                    }
            }

    // ── 滑盖 (橙色) ──
    lid_rw = rail_depth_c - 0.2;
    lid_tw = slot_w + lid_rw*2;
    lid_dc = cam_pcb_y + tol_c*2 - 0.5;
    color("Orange", 0.6)
    translate([0, 0, -fork_ah+piv_up])
        rotate([45, 0, 0])
            translate([0, 0, -tab_cz+rail_z])
                // ★ v3: 滑盖全实心, 不开镜头孔 (镜头朝下从托架底板拍, 滑盖是背面盖板)
                union() {
                    translate([-lid_tw/2, -lid_dc/2, 0]) cube([lid_tw, lid_dc, lid_t_c]);
                    // ★ 拉手从 Y+ 边 → Y- 边 (与滑盖入口同侧)
                    translate([-4, -lid_dc/2 - 5, 0]) cube([8, 5, lid_t_c]);
                    // ★ Y+端卡扣 (snap-fit, 卡入 Y+ 墙凹槽)
                    translate([-4/2, lid_dc/2, 0]) cube([4, 0.6, lid_t_c]);
                }
}


// --- G6 针管固定座 (坐在顶板上方, 鲁尔从顶部塞入) ---
// 内部: 底板Ø6针出口 → 鲁尔本体Ø10.4 → 顶部Ø14.6六角法兰沉孔 → 顶面Ø6 barb出口
// 底面M3自攻孔×2 (±12mm), 螺丝从顶板下方Ø3.4通孔穿入
module needle_holder() {
    hw = 30; hd = 20; hh = 25;
    bot_t = 3;
    luer_body_local = luer_body_d;
    luer_flange_local = luer_flange_d;
    luer_flange_h_local = luer_flange_h;
    luer_barb_local = luer_barb_d;
    needle_hub_local = needle_hub_d;
    flange_seat_z = hh - luer_flange_h_local - 1;
    difference() {
        translate([-hw/2, -hd/2, 0]) cube([hw, hd, hh]);
        // 鲁尔本体让位 Ø11.4 (★ 扩大1mm)
        translate([0, 0, bot_t])
            cylinder(d=luer_body_local + 1.4, h=hh - bot_t + 1, $fn=32);
        // 顶部花边法兰沉孔 (圆形, Ø16.6)
        translate([0, 0, flange_seat_z])
            cylinder(d=16 + 0.6, h=luer_flange_h_local + 2, $fn=32);
        // 顶面 barb 出口 Ø6
        translate([0, 0, hh - 0.1])
            cylinder(d=luer_barb_local + 1, h=3, $fn=24);
        // 底面针座出口 Ø6
        translate([0, 0, -1])
            cylinder(d=needle_hub_local + 1, h=bot_t + 1.5, $fn=24);
        // 底面M3自攻孔×2 (±12mm)
        for (dx = [-12, 12])
            translate([dx, 0, -1])
                cylinder(d=2.5, h=10, $fn=16);
    }
}

// --- G7 泵固定座 (匹配CJLP19水平放置) ---
// ★ 泵宽24mm, 高30mm, 垫高11mm, 总高39.5mm, 无L型压片
module pump_bracket() {
    wall_x = 2.5; wall_y = 1.25; tol = 0.5;
    ix = pump_total_len + tol;
    iy = 24 + tol;              // ★ 实测泵宽24mm (不用全局pump_head_w)
    ox = ix + wall_x*2;
    oy = iy + wall_y*2;         // ~27mm
    h = pump_head_h + wall_x + 7;  // 30+2.5+7=39.5mm
    motor_pad_h = 11;           // ★ 3原+8增=11mm
    motor_pad_len = pump_motor_len + tol;

    difference() {
        cube([ox, oy, h]);
        translate([wall_x, wall_y, wall_x])
            cube([ix, iy, h]);
        translate([-1, oy/2 - pump_motor_d/2 - 1, wall_x])
            cube([wall_x + 2, pump_motor_d + 2, h]);
        for (dx = [8, ox-8])
            for (dy = [6, oy-6])
                translate([dx, dy, -1])
                    cylinder(d=2.5, h=wall_x + 2, $fn=16);
    }
    translate([wall_x, wall_y, wall_x])
        cube([motor_pad_len, iy, motor_pad_h]);
}

// --- G8 围栏已集成到顶板 (union), 无单独零件 ---
// 围栏上无任何开孔


    x_shift = center_x - stir_center_x;
    translate([x_shift, center_y, 0]) {
        color("SlateGray",0.82) for(px=[px1,px2]) for(py=[py1,py2]) translate([px,py,table_z]) gantry_pillar();
        color("SlateGray",0.78) for(py=[py1,py2]) translate([px1,py,platform_z-beam_h]) x_beam();
        color("SlateGray",0.78) for(px=[px1,px2]) translate([px,py1+pw,platform_z-beam_h]) y_beam();
        color("DimGray",0.82) translate([px1,py1,platform_z]) top_platform();
        holder_bot_z=platform_z+platform_t; holder_h_local=25; titrate_cx=stir_center_x; titrate_cy=0;
        color("WhiteSmoke",0.95) translate([titrate_cx,titrate_cy,holder_bot_z]) needle_holder();
        translate([titrate_cx,titrate_cy,holder_bot_z+14]) luer_needle_ref(needle_extension);
        translate([titrate_cx+50,titrate_cy,platform_z-3]) rotate([0,0,90]) cam_fork_assembly();
        if(show_equipment) {
            pump_area_x=px1+pw+5; pump_area_y=py1+pw+5;
            deck_z=platform_z+platform_t;
            pb_wall_x=2.5; pb_wall_y=1.25; pb_tol=0.5;
            pb_ox=pump_total_len+pb_tol+pb_wall_x*2;
            pb_oy=24+pb_tol+pb_wall_y*2;
            pump_ref_x=pump_area_x+pb_wall_x+(pump_total_len+pb_tol)/2;
            pump_ref_y=pump_area_y+pb_wall_y+(24+pb_tol)/2;
            pump_ref_z=deck_z+pb_wall_x;
            // 装配转 180°：电机朝 +X 驱动板，泵头朝 −X 碘瓶；四孔对称，顶板孔位不变
            color("Teal",0.88)
                translate([pump_area_x+pb_ox, pump_area_y+pb_oy, deck_z])
                    rotate([0,0,180]) pump_bracket();
            translate([pump_ref_x,pump_ref_y,pump_ref_z]) rotate([0,0,180]) pump_ref();
            drv_x=pump_area_x+pb_ox+8;
            translate([drv_x, pump_area_y+28, deck_z]) rotate([0,0,-90]) l9110s_ref();
            translate([drv_x+24, pump_area_y, deck_z]) uln2003_ref();
            deck_electronics(px1, py1, platform_z, platform_t, titrate_cx, titrate_cy, drv_x, pump_area_y);
            sh_x=px1-80; sh_y=py1-50;
            color("#D2C4A8") translate([sh_x-48,sh_y-42,table_z-4]) cube([150,88,4]);
            color("#2B2B2B") translate([sh_x,sh_y,table_z]) rotate([0,0,90]) station_solid();
            n_in=[pump_ref_x-13.25,pump_ref_y,pump_ref_z+pump_head_h+5];
            n_out=[pump_ref_x-5.25,pump_ref_y,pump_ref_z+pump_head_h+5];
            sh_ex=[sh_x+guide_r+16, sh_y, table_z+ceil_z+16];
            barb=[titrate_cx,titrate_cy,holder_bot_z+holder_h_local+5];
            hose_spline([
                sh_ex,
                [sh_ex[0]+26, sh_ex[1]+14, sh_ex[2]+32],
                [px1+8, py1-16, deck_z+22],
                [n_in[0]-8, n_in[1]-18, deck_z+48],
                [n_in[0]-3, n_in[1]-6, n_in[2]+14],
                n_in
            ], d=6, col="#E69F00", n=12);
            hose_spline([
                n_out,
                [n_out[0]+10, n_out[1]+12, n_out[2]+14],
                [titrate_cx-42, titrate_cy+22, deck_z+50],
                [titrate_cx, titrate_cy+16, barb[2]+12],
                barb
            ], d=6, col="#D55E00", n=12);
        }
    }
}
// ============================================================
// 当前项目总装参数与显示开关
// 滑台来自当前11号完整装配预览；滴定台来自当前09号龙门架预览并整体对齐X=226。
// ============================================================
$fn = 48;

show_linear_stage = true;
stage_tray_state = "RIGHT";
show_opposite_tray_ghost = false;
show_gantry = true;
show_gantry_equipment = true;
show_gantry_clearance_box = false;
show_labels = false;

TITRATE_X = 226;
TITRATE_Y = 0;
TABLE_Z = -106;

module gantry_wire_box(x, y, z, sx, sy, sz, t=1.5) {
    for (zz=[z, z+sz]) {
        translate([x, y, zz]) cube([sx, t, t]);
        translate([x, y+sy-t, zz]) cube([sx, t, t]);
        translate([x, y, zz]) cube([t, sy, t]);
        translate([x+sx-t, y, zz]) cube([t, sy, t]);
    }
    for (xx=[x, x+sx-t]) for (yy=[y, y+sy-t])
        translate([xx, yy, z]) cube([t, t, sz]);
}

module gantry_clearance_ref() {
    if (show_gantry_clearance_box)
        color("Red", 0.18) gantry_wire_box(TITRATE_X-130, -100, TABLE_Z, 260, 200, 319, 2);
}

module optional_label(txt, p, size=8) {
    if (show_labels)
        color("Black", 0.75) translate(p) linear_extrude(height=0.6)
            text(txt, size=size, halign="center", valign="center");
}

if (show_linear_stage)
    linear_stage_v13_assembly(true, stage_tray_state, show_opposite_tray_ghost);

if (show_gantry) {
    translate([0,0,3]) {
        titration_gantry_assembly(TITRATE_X, TITRATE_Y, show_gantry_equipment, 0);
        gantry_clearance_ref();
    }
}

if (show_linear_stage && show_gantry && show_gantry_equipment)
    stepper_uln_loom(3);

optional_label("gantry", [TITRATE_X, 120, 2], 10);
optional_label("linear stage", [TITRATE_X, -70, 2], 10);

// === 说明 ===
// - 滑台几何/装配位置来自当前11号v14预览；滴定台来自当前09号详细预览并整体从X230平移到X226。
// - stage_tray_state切换RIGHT/LEFT实体托盘，show_opposite_tray_ghost可显示另一端半透明状态。
// - 滴定台总装整体抬高3mm统一桌面Z=-103；针管仅延长28mm，鲁尔/法兰保持在固定座内，针尖目标约Z=74。
// - 若要查看固定滴定架的空间包络，将 show_gantry_clearance_box=true。
