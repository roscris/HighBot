// ============================================================
// 直线样品滑台 - 零件 #9: 低位导轨端部支座 Rail End Block v6
// v6修正:
//   - 配合02号v9托盘齿条延长段(两端各+14mm): 托盘压到机械挡块时, 延长段
//     (装配后全局Y=41..49, Z=14..22)会伸到+Y侧支座内侧上方约1mm。
//   - 沿全长把两条Y向顶棱各切1.6mm深、Z(local)=9..19的通长让位槽;
//     与光轴孔(Y≈5.9..14.2)、夹紧缝(Z≥20)、侧压螺丝孔(Z=27)均无交集。
//   - 两侧对称切槽, 四个支座仍完全同件, 装配方向不受影响。
// v5修正:
//   - 光轴中心抬高到全局Z≈24; 02号托盘随光轴抬高, 避免与电机支撑座底脚摩擦
//   - 端部支座只放在移动托盘完整行程外侧, 不进入紫色托盘运动包络
//   - 保留夹紧缝和M3夹紧孔
// 打印: 平放, 建议50%填充; 两根光轴共4个
// ============================================================
$fn = 32;

block_x = 28;
block_y = 20;
block_z = 35.0;               // 四角光轴固定座再增高2.5mm(30→32.5→35.0), 光轴中心高度不变
rail_d = 8.3;
rail_center_z = 20;            // 配合4mm底座后, 全局光轴中心Z≈24; 托盘底面约Z=14, 高于电机座底脚顶面
clamp_gap = 1.2;
mount_d = 2.6;                // M3×10自攻pilot孔, 底座Ø3.4通孔穿过
clamp_screw_d = 2.6;          // M3×10自攻侧向压紧pilot孔, 不再做22mm贯穿孔
clamp_screw_depth = 9.0;      // 从两侧各钻约9mm, 螺丝尖端压紧Ø8光轴
bore_depth = 15;              // 盲孔深度: 光轴从开口侧插入, 背面保留实体挡肩防止轴滑出
rack_notch_d = 1.6;           // 齿条延长段让位槽Y向深度(延长段越过支座面1mm+0.6余量)
rack_notch_z0 = 9;            // 让位槽Z范围(local): 全局13..23, 覆盖延长段全局Z=14..22
rack_notch_z1 = 19;

module rail_end_block(open_to_positive_x=false) {
    bore_x0 = open_to_positive_x ? block_x - bore_depth : -1;
    slot_x0 = open_to_positive_x ? block_x - bore_depth : 0;
    difference() {
        union() {
            cube([block_x, block_y, block_z]);
        }
        // 光轴盲孔: 只朝两支座中间开口, 外侧保留实体挡肩, 防止光轴轴向滑出
        translate([bore_x0, block_y/2, rail_center_z]) rotate([0,90,0])
            cylinder(d=rail_d, h=bore_depth+1, $fn=32);
        // 夹紧缝沿Y方向切开上半部, 形成左右夹耳; 与光轴轴线垂直, 拧紧后能收紧孔径
        translate([slot_x0, block_y/2 - clamp_gap/2, rail_center_z])
            cube([bore_depth+1, clamp_gap, block_z-rail_center_z+2]);
        for (x=[7, block_x-7])
            translate([x, block_y/2, -1]) cylinder(d=mount_d, h=10, $fn=16);
        // M3×10自攻侧向压紧孔: 从支座左右两侧各拧入, 螺丝尖端压住Ø8光轴;
        // 避免旧版22mm横穿孔需要过长螺丝/螺母。
        for (side_y=[-1, block_y + 1])
            translate([slot_x0 + bore_depth/2, side_y, rail_center_z+7])
                rotate([side_y < block_y/2 ? -90 : 90, 0, 0])
                    cylinder(d=clamp_screw_d, h=clamp_screw_depth, $fn=16);
        // 齿条延长段让位槽(v6): 沿全长切两条Y向顶棱, 让02号v9托盘的齿条
        // 延长段在挡块位置从支座内侧上方通过。
        for (ny = [-1, block_y - rack_notch_d])
            translate([-1, ny, rack_notch_z0])
                cube([block_x + 2, rack_notch_d + 1, rack_notch_z1 - rack_notch_z0]);
    }
}

rail_end_block();

// 说明:
// - 光轴中心抬高到全局Z≈24; 02号托盘半开放孔装配时托盘底面Z≈14。
// - 左端支座打印/装配时用 open_to_positive_x=true, 让孔朝+X中间开口、-X外端闭合。
// - 右端支座用默认 open_to_positive_x=false, 让孔朝-X中间开口、+X外端闭合。
// - 夹紧缝沿Y方向开, 两侧M3×10自攻螺丝从Y向短盲孔拧入, 螺丝尖端压住光轴。
// - 不再使用22mm贯穿夹紧孔, 避免M3×10太短、M3×50过长的问题。
// - v6让位槽为通长槽, 不存在延长段"顶死"支座的可能; 托盘限位仍由06号挡块
//   与托盘耳片定义, 0/240坐标基准不变。
