// ============================================================
// 龙门架 - G5: 摄像头支架 (叉形铰链, 全自攻螺丝版)
// 模组: HBVCAM F2170HD V22 (30×25mm)
//
// ★ 全部使用M3×8自攻螺丝, 无需螺栓/螺母!
//
// 零件A: cam_fork  — U形叉臂, 固定在顶板底面
// 零件B: cam_tray  — PCB托架+两侧凸耳, 嵌入叉臂间
//
// 枢轴原理 (自攻螺丝版):
//   叉壁孔 Ø2.5 (自攻, 螺丝拧入固定)
//   凸耳孔 Ø3.4 (通孔, 螺丝穿过但不咬合)
//   → 螺丝固定在叉壁, 凸耳绕螺丝杆转动
//   → 两侧各1颗M3×8 (壁厚3mm + 间隙0.5mm + 凸耳3mm ≈ 6.5mm < 8mm)
//
// 角度锁定原理:
//   叉壁上沿弧线打一排Ø2.5自攻孔 (每15°一个)
//   凸耳上对应弧线位置有1个Ø2.5自攻孔
//   选好角度后, 螺丝穿叉壁Ø2.5 → 拧入凸耳Ø2.5 → 锁死
//   调角: 拧出锁定螺丝 → 转到新角度 → 重新拧入
// ============================================================
$fn = 24;

// PCB
cam_pcb_x = 30; cam_pcb_y = 25; cam_pcb_t = 1.5;
cam_lens_d = 8;
cam_corner_r = 1.5;
cam_lens_hole_d = 1.6;
cam_lens_hole_off = 9;
wall = 1.8;
tol = 0.3;

// 滑盖
lid_t = 1.5;      // 滑盖厚度
lid_gap = 5.5;    // ★ v3.2: 2.0 → 5.5 (实测 PCB 顶面元件约 5mm, 加 0.5mm 余量, 滑盖才能插入)
rail_depth = 1.2; // 导轨槽深(切入墙壁)
rail_h = lid_t + 0.4;  // 导轨槽高(比盖厚多0.4mm公差)

// 托架
tray_w  = cam_pcb_x + wall*2 + tol*2;  // 34.2
tray_d  = cam_pcb_y + wall*2 + tol*2;  // 29.2
tray_base  = 2;
// ★ 墙高 = PCB厚 + 间隙 + 导轨槽顶 + 1mm天花板 (形成封闭C型槽道)
tray_wall_h = cam_pcb_t + lid_gap + lid_t + 0.4 + 1.0;  // 6.4
tab_t = 3;   // 凸耳厚(X方向)
tab_w = 20;  // ★ 凸耳宽(Y方向, 容纳锁定弧 ±arc_r=±8 + 边距 ±2, 旧值8)
tab_h = 16;  // ★ 凸耳高(Z方向, 容纳锁定弧 0..-arc_r=0..-8 + 边距, 旧值10)

// 枢轴Z (托架局部坐标, 凸耳中心)
tab_cz = tray_base + tray_wall_h / 2;  // 3.9

// 叉臂
fork_gap   = tray_w + tab_t*2 + 1;  // 叉内间距
fork_wall  = 3;
fork_w     = fork_gap + fork_wall*2;
plate_d    = 30;
plate_h    = 3;
arm_h      = 25;
arm_d      = 24;       // ★ 叉壁深度 (匹配 tab_w=20 + 边距 ±2, 旧值12)
pivot_up   = 9;        // ★ 枢轴距叉壁底端 (留 9mm 给锁定弧 60° Z=-9+pivot_up-arc_r·sin60°≈-22.93, 旧值6)

// 弧形锁定: 多个离散角度孔
arc_r      = 8;      // 锁定孔到枢轴的距离
lock_angles = [0, 15, 30, 45, 60];  // 可选角度


// ═════════════════════════════════════
//  零件A: 叉臂 (cam_fork)
// ═════════════════════════════════════
module cam_fork() {
    difference() {
        union() {
            // 连接板
            translate([-fork_w/2, -plate_d/2, 0])
                cube([fork_w, plate_d, plate_h]);
            // 左叉壁
            translate([-fork_w/2, -arm_d/2, -arm_h])
                cube([fork_wall, arm_d, arm_h]);
            // 右叉壁
            translate([fork_w/2 - fork_wall, -arm_d/2, -arm_h])
                cube([fork_wall, arm_d, arm_h]);
        }
        // 连接板M3自攻孔×2 (固定到顶板)
        for (dx = [-10, 10])
            translate([dx, 0, -0.1])
                cylinder(d=2.5, h=plate_h+0.2, $fn=16);

        // ★ 枢轴M3自攻孔 — 两侧叉壁各1个 (Ø2.5, 螺丝拧入固定)
        for (sx = [-1, 1])
            translate([sx * (fork_w/2 - fork_wall/2), 0, -arm_h + pivot_up])
                rotate([0, 90, 0])
                    cylinder(d=2.5, h=fork_wall + 2, center=true, $fn=16);

        // ★ v3: 叉壁侧锁定孔改为 Ø3.4 通孔 (原Ø2.5与凸耳双咬合冲突)
        //   M3×8 螺丝从叉壁外侧穿入 (Ø3.4 不咬合) → 加咬合凸耳Ø2.5自攻 → 螺丝头压紧叉壁外面锁死角度
        translate([fork_w/2 - fork_wall/2, 0, -arm_h + pivot_up])
            rotate([0, 90, 0])
                for (a = lock_angles)
                    translate([arc_r * sin(a), arc_r * cos(a), 0])
                        cylinder(d=3.4, h=fork_wall + 2, center=true, $fn=16);
    }
}


// ═════════════════════════════════════
//  零件B: 托架 (cam_tray)
//  原点在枢轴中心Z=0
//  ★ 四面墙 + Y- 线缆缺口 + 滑盖导轨 (v3: Y+ → Y-)
//  PCB从上方放入 → 滑盖从 Y- 滑入锁住
// ═════════════════════════════════════
module cam_tray() {
    slot_w = cam_pcb_x + tol*2;
    slot_d = cam_pcb_y + tol*2;
    peg_r = cam_corner_r - 0.15;
    pin_d = cam_lens_hole_d - 0.2;

    // 导轨槽Z起点 (PCB顶面 + 间隙)
    rail_z = tray_base + cam_pcb_t + lid_gap;
    // 线缆缺口参数 (★ v3: 偏移到 PCB 角部 — 4针接口不在中央而在边角)
    cable_w = 8;                              // ★ 12→8 (4 根线 ≈11mm 足够)
    cable_off_x = cam_pcb_x/2 - 9.6;          // ★ v3.2: 7.5→9.6 (实测左移2.1mm, 对齐实际插座位置)
    cable_h_from = tray_base;
    cable_h_to = rail_z;

    // ★ 整体下移tab_cz, 使枢轴孔在Z=0
    translate([0, 0, -tab_cz]) {
        difference() {
            union() {
                // 底板
                translate([-tray_w/2, -tray_d/2, 0])
                    cube([tray_w, tray_d, tray_base]);
                // Y-墙
                translate([-tray_w/2, -tray_d/2, 0])
                    cube([tray_w, wall, tray_base + tray_wall_h]);
                // X-墙
                translate([-tray_w/2, -tray_d/2, 0])
                    cube([wall, tray_d, tray_base + tray_wall_h]);
                // X+墙
                translate([tray_w/2 - wall, -tray_d/2, 0])
                    cube([wall, tray_d, tray_base + tray_wall_h]);
                // ★ Y+墙 (第4面墙, 实心, 旧版滑盖入口已移到 Y- 边)
                translate([-tray_w/2, tray_d/2 - wall, 0])
                    cube([tray_w, wall, tray_base + tray_wall_h]);
                // 左凸耳 (X-外伸)
                translate([-tray_w/2 - tab_t, -tab_w/2, tab_cz - tab_h/2])
                    cube([tab_t, tab_w, tab_h]);
                // 右凸耳 (X+外伸)
                translate([tray_w/2, -tab_w/2, tab_cz - tab_h/2])
                    cube([tab_t, tab_w, tab_h]);
            }
            // 镜头孔
            translate([-(cam_lens_d+3)/2, -(cam_lens_d+3)/2, -0.1])
                cube([cam_lens_d+3, cam_lens_d+3, tray_base+0.2]);

            // PCB口袋 (四面围合, 从上方放入)
            translate([-slot_w/2, -slot_d/2, tray_base])
                cube([slot_w, slot_d, cam_pcb_t + lid_gap + 0.1]);

            // ★ Y- 墙线缆缺口 (排线出口, 偏移到角部对准 PCB 4 针接口)
            //   接口不在 PCB Y=0 长边中央, 而是偏向一侧角 (距角 ~5mm)
            translate([cable_off_x - cable_w/2, -tray_d/2 - 0.1, cable_h_from])
                cube([cable_w, wall + 0.2, cable_h_to - cable_h_from + 0.1]);

            // ★ 导轨槽 — X-墙内侧 (从内壁面切入, 贯穿Y-墙给翼开路)
            translate([-tray_w/2 + wall - rail_depth, -tray_d/2 - 0.1, rail_z])
                cube([rail_depth + 0.1, tray_d - wall + 0.1, rail_h]);
            // ★ 导轨槽 — X+墙内侧 (从内壁面切入, 贯穿Y-墙)
            translate([tray_w/2 - wall - 0.1, -tray_d/2 - 0.1, rail_z])
                cube([rail_depth + 0.1, tray_d - wall + 0.1, rail_h]);

            // ★ Y-墙滑盖入口 (主体通过, 翼走导轨槽)
            translate([-slot_w/2, -tray_d/2 - 0.1, rail_z])
                cube([slot_w, wall + 0.2, rail_h]);

            // ★ Y+墙卡扣凹槽 (滑盖推入到位后卡住)
            snap_notch_w = 4 + 0.4;   // 比卡扣宽 0.4mm 公差
            snap_notch_d = 0.6 + 0.3; // 比卡扣深 0.3mm 公差
            translate([-snap_notch_w/2, tray_d/2 - wall - 0.1, rail_z])
                cube([snap_notch_w, snap_notch_d + 0.1, rail_h]);

            // 枢轴M3通孔 — 只在凸耳上开
            for (sx = [-1, 1])
                translate([sx * (tray_w/2 + tab_t/2), 0, tab_cz])
                    rotate([0, 90, 0])
                        cylinder(d=3.4, h=tab_t + 1, center=true, $fn=16);

            // 角度锁定M3自攻孔 — 右侧凸耳
            //   ★ v3.2: 最下面孔(60°)改盲孔(封口1mm防裂), 其余保持通孔
            translate([tray_w/2 + tab_t/2, 0, tab_cz])
                rotate([0, 90, 0]) {
                    for (a = [0, 15, 30, 45])
                        translate([arc_r * sin(a), arc_r * cos(a), 0])
                            cylinder(d=2.5, h=tab_t + 1, center=true, $fn=12);
                }
            // 最下面孔(60°): 盲孔, 从外侧进入, 内侧留1mm封口
            translate([tray_w/2 + tab_t + 0.1, 0, tab_cz])
                rotate([0, -90, 0])
                    translate([arc_r * sin(60), arc_r * cos(60), 0])
                        cylinder(d=2.5, h=tab_t - 1.0 + 0.1, $fn=12);
        }
        // 定位销柱 (PCB角定位, ★ 移到 Y+ 端 — 远离滑盖入口侧, 避免被滑盖压住)
        // ★ 销高度 = cam_pcb_t (1.5mm), 不超出 PCB 顶面 → 滑盖能正常滑入
        //   PCB 防脱靠滑盖压住 PCB 顶面 + lid_gap 间隙
        for (dx = [-slot_w/2 + tol + 3, slot_w/2 - tol - 3])
            translate([dx, slot_d/2 - tol, tray_base])
                intersection() {
                    cylinder(r=peg_r, h=cam_pcb_t, $fn=16);
                    translate([-peg_r, -peg_r, 0])
                        cube([peg_r*2, peg_r, cam_pcb_t]);  // D形, 平面朝 Y+
                }
        // ★ 镜头两旁定位针 (插入 PCB Ø1.6 圆孔, 高度也降到 cam_pcb_t)
        for (sx = [-cam_lens_hole_off, cam_lens_hole_off])
            translate([sx, 0, tray_base])
                cylinder(d=pin_d, h=cam_pcb_t, $fn=12);
    }
}


// ═════════════════════════════════════
//  零件C: 滑盖 (cam_lid)
//  ★ 从Y-方向滑入托架导轨 (与线缆缺口同侧, 远离滴定中心)
// ═════════════════════════════════════
module cam_lid() {
    slot_w = cam_pcb_x + tol*2;
    // 盖体宽度 = 两导轨之间 + 嵌入两侧导轨深度 - 公差
    lid_inner_w = slot_w;  // 内部宽度(不含导轨凸缘)
    lid_rail_w  = rail_depth - 0.2;  // 每侧凸缘宽(比槽浅0.2mm)
    lid_total_w = lid_inner_w + lid_rail_w*2;
    lid_d = cam_pcb_y + tol*2 - 0.5;  // 比PCB槽短0.5mm
    pull_w = 8;  // 拉手宽
    pull_d = 5;  // 拉手伸出长度
    pull_h = lid_t;  // ★ v3.2: 3→lid_t (与盖体同厚, 避免碰撞天花板)

    // 盖体
    translate([-lid_total_w/2, -lid_d/2, 0])
        cube([lid_total_w, lid_d, lid_t]);

    // ★ 中心镜头开口 (与托架底板镜头孔对齐)
    // (用difference在外面切)

    // ★ Y-方向拉手 (方便抽出滑盖, 从远离滴定中心一侧抽)
    translate([-pull_w/2, -lid_d/2 - pull_d, 0])
        cube([pull_w, pull_d, pull_h]);

    // ★ Y+端卡扣 (snap-fit): 滑盖推入到位后, 凸起卡入 Y+ 墙凹槽, 防止退出
    snap_w = 4;     // 卡扣宽
    snap_d = 0.6;   // 卡扣伸出量 (Y方向)
    snap_h = lid_t; // 卡扣高 = 盖厚
    translate([-snap_w/2, lid_d/2, 0])
        cube([snap_w, snap_d, snap_h]);
}

// ★ v3: 滑盖不再开镜头孔 — 镜头朝下从托架底板拍瓶口,
//     滑盖是 PCB 背面盖板, 作防尘+压住 PCB 用, 全实心即可
module cam_lid_final() {
    cam_lid();
}


// ═════════════════════════════════════
//  预览: 组装状态
// ═════════════════════════════════════
preview_angle = 45;

// 叉臂 (固定在顶板底面)
color("Teal", 0.7) cam_fork();

// 托架 (绕枢轴旋转)
color("DarkCyan", 0.7)
    translate([0, 0, -arm_h + pivot_up])
        rotate([preview_angle, 0, 0])
            cam_tray();

// 滑盖 (在托架导轨内, 跟随托架旋转)
color("Orange", 0.6)
    translate([0, 0, -arm_h + pivot_up])
        rotate([preview_angle, 0, 0])
            translate([0, 0, -tab_cz + tray_base + cam_pcb_t + lid_gap])
                cam_lid_final();

// ═════════════════════════════════════════════════════
// ★★★ 所需硬件 — 仅M3×8自攻螺丝 ★★★
// ═════════════════════════════════════════════════════
//
// 【全部只需 M3×8 自攻螺丝, 无螺栓/螺母!】
//
//  用途            数量  孔径说明
//  ─────────────  ────  ─────────────────
//  固定叉臂到顶板  2颗   顶板Ø3.4通孔 → 叉臂Ø2.5自攻
//  枢轴 (左+右)    2颗   叉壁Ø2.5自攻 → 凸耳Ø3.4通孔
//  角度锁定        1颗   叉壁Ø2.5自攻 → 凸耳Ø2.5自攻
//  ─────────────  ────  ─────────────────
//  合计            5颗   M3×8 自攻螺丝
//
// ═════════════════════════════════════════════════════
// ★★★ 装配步骤 ★★★
// ═════════════════════════════════════════════════════
//
// 1) 将托架放入叉臂两壁之间, 凸耳对准叉壁
// 2) 左侧: M3×8从叉壁外侧拧入 (Ø2.5自攻)
//    → 穿过凸耳 (Ø3.4通孔, 不咬合) → 螺丝固定在叉壁, 凸耳可转
// 3) 右侧: 同样操作
//    → 现在托架可绕两颗螺丝旋转!
// 4) 转到想要角度 (如45°), 在右侧叉壁对应角度的弧线孔
//    拧入1颗M3×8 → 穿过凸耳弧线孔 (Ø2.5自攻) → 锁死
// 5) PCB 从托架顶面下放入口袋 (三面坎 + 顶面开), 销定位 Y+ 角
//    ★ PCB 针脚侧 (Y=0 边) 对准 Y- 墙的线缆缺口
// 6) 滑盖从 Y- 方向推入 → 导轨锁住 → 压住 PCB 顶面
// 7) 叉臂用 2 颗 M3×8 自攻固定到顶板底面
//
// ★ 调角: 拧出锁定螺丝 → 转到新角度 → 重新拧入
// ★ 可选角度: 0°, 15°, 30°, 45°, 60°
// ★ 打印: cam_fork 连接板朝上, cam_tray 底板朝下
//
// ═════════════════════════════════════════════════════
// ★★★ v3 修复记录 ★★★
// ═════════════════════════════════════════════════════
//  • tab_w: 8 → 20  (凸耳宽容下锁定弧 Y=±8)
//  • tab_h: 10 → 16 (凸耳高容下锁定弧 Z=0..-7)
//  • arm_d: 12 → 24 (叉壁深度跟进)
//  • pivot_up: 6 → 9 (枢轴上移避锁定弧 Z 越叉壁底)
//  • 线缆缺口 / 滑盖入口 / 拉手: Y+ → Y- (匹配 PCB 排针 + 操作便利)
//  • 定位销高: cam_pcb_t+0.5 → cam_pcb_t (避免销顶压住滑盖底)
//  • 销位: PCB Y- 角 → Y+ 角 (远离滑盖入口)
//  • 叉壁侧锁定孔: Ø2.5 → Ø3.4 (避免与凸耳Ø2.5自攻双咬合)
//  • 滑盖: 移除中心镜头孔 (镜头朝下从托架底板拍, 滑盖是背面盖板)
