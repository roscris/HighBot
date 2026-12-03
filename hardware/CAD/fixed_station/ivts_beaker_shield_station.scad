/* ============================================================================
   IVTS 碘液遮光泵站 (Iodine Shield Station)  ·  v2
   ----------------------------------------------------------------------------
   适配烧杯：Labshark 低型烧杯 100mL（3.3 高硼硅）
     杯口直径(不含嘴) 57mm · 杯身最大直径 53mm · 总高 72mm
   适配软管：蠕动泵硅胶管 内径2.0 / 外径4.0 mm

   ★ 用法：改下面的 part 变量后 F5/F6。
     "plate"    打印布局（默认）：主体直立 + 盖倒置 + 2 个卡扣平放 → 导出STL
     "body"     单独主体        "lid" 单独盖（已倒置为打印姿态）
     "clip"     单独燕尾连接卡（平躺）
     "assembly" 装配剖视预览（故意切掉一半看内部结构，非打印件！
                烧杯/软管虚影仅 F5 预览可见，F6 不渲染属正常）
     "bank"     双站并联 + 卡扣的扩展形态预览

   ★ 烧杯装卸：开盖后杯口高出主体 12mm，直接捏住杯口垂直取放；
     任意角度放入（杯嘴无需对位），底部四条定心肋自动居中。

   设计要点：
   · 遮光：无窗全包裹。盖为深罩结构：外裙套住主体圆台 10mm 迷宫扣合，
     杯口外露段被盖腔完整罩住，光路多重折转。软管从盖顶 45° 沉孔进入，
     孔与管仅 0.6mm 环隙，该环隙兼作抽液时的迷宫式补气道（不会负压）。
   · 软管到底：盖内一体打印 C 形导管立柱（内径4.8）经杯口伸到杯内底
     上方约 2mm，软管推入后全程被约束，顶到玻璃底即到位（手感明确）；
     盖顶刻 PUSH 94mm 作插入深度复核。底端 30° 斜口把管尖导向杯底。
   · 可拓展：左右立面贯通燕尾母槽 + 双公 H 形连接卡，任意多站并排锁排；
     母槽亦可挂装自制管夹、铭牌。正面徽标编号用 station_no 参数区分。
   · 造型与 IVTS 控制台一致：八角棱塔、45° 冠面、双环刻线、正面徽标。
     建议黑色 PETG（耐碘蒸气优于 PLA）、≥4 层周壁保证遮光。

   打印建议：
     body 直立免支撑；lid 顶面朝下倒置打印（导管立柱朝上自支撑，
     45° 斜孔为自支撑角度），加 brim；clip 平躺。0.4 喷嘴 / 0.2 层高。

   装配顺序（重要）：
     并联扩展时先把 clip 从两站顶部滑入燕尾槽（盖会挡住滑入路径），
     再放烧杯、最后扣盖。
   限制条款：
     杯嘴尖端到杯轴不得超过 32.6mm（≈口径57/2 + 嘴伸出4.1）——
     盖合时锁位凸点内圆(r33.0)会扫过杯嘴高度区间，须留 0.4 余量。
     收到实物后先量杯嘴再打印；若超出，同步加大 spigot_d 与 AF。
   ============================================================================ */

/* ── 全局精度 ── */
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

if (is_undef(IVTS_SHIELD_LIB)) {

if (part == "body") body();

if (part == "lid")   // 倒置为打印姿态：顶面贴床，导管立柱朝上自支撑
    rotate([180, 0, 0]) translate([0, 0, -lid_top_h]) lid();

if (part == "clip")  // 平躺打印：燕尾大端平面贴床
    translate([0, 0, clip_half]) rotate([0, 90, 0]) clip();

if (part == "plate") {
    // 主体(±39) 与盖(120±39) 之间留出 x=42..78 空带放两枚卡扣
    body();
    translate([120, 0, 0]) rotate([180, 0, 0]) translate([0, 0, -lid_top_h]) lid();
    for (i = [0, 1])
        translate([45, -14 + i * 28, clip_half])
            rotate([0, 90, 0]) clip();
}

if (part == "assembly") station_assembly(cutaway = true);

if (part == "bank") {
    for (i = [0, 1]) translate([i * (AF + bank_gap), 0, 0]) {
        body();
        translate([0, 0, body_h]) lid();
    }
    // 连接卡自顶部滑入两站之间的燕尾母槽
    translate([AF / 2 + bank_gap / 2, 0, 20]) clip();
    beaker_ghost();
}

}
