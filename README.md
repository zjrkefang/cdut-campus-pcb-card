# 成都理工大学校园地图 PCB 纪念卡

以成都理工大学成都（二仙桥）校区地图为基础设计的双面 PCB 纪念卡，包含四版可编辑工程、生产 Gerber、预览、配件/装配资料及验证记录。

各版院名均按定制要求改为 **“机电工程学院”**，保留三行题字：

> 穷究于理，成就于工  
> 机甲恐龙战队  
> 客访.秋霁.暮梧

![三版正反面对照](三版对照.png)

## 下载与版本选择

[下载完整三版合集](https://github.com/zjrkefang/cdut-campus-pcb-card/releases/download/v1.0-college-update/CDUT-PCB-Three-Editions-College-Update.zip) · [浏览发布页](https://github.com/zjrkefang/cdut-campus-pcb-card/releases/tag/v1.0-college-update)

| 版本 | 功能 | 工程与说明 | 裸板打样文件 |
| --- | --- | --- | --- |
| V2 纯装饰版 | 无元器件、无需供电 | [进入 V2](01_纯装饰版_V2/) | [Gerber ZIP](01_纯装饰版_V2/CDUT-Gerber.zip) |
| V3 小灯 + NFC 版 | 8 颗彩灯、按键、USB 供电主控；需装配和灯效程序 | [进入 V3](02_小灯加NFC版_V3/) | [Gerber ZIP](02_小灯加NFC版_V3/CDUT-V3-Gerber.zip) |
| **V4 无灯 NFC 版（当前选择）** | 无需焊接；另贴空白 NFC 成品标签 | [进入 V4](03_无灯NFC版_V4_当前选择/) | [Gerber ZIP](03_无灯NFC版_V4_当前选择/CDUT-V4-NFC-Gerber.zip) |
| **V5 NFC 感应亮灯工程样板** | PCB 线圈取能，NTAG I²C plus 驱动一颗红灯；无电池/USB/主控 | [进入 V5](revision-v5/) | [工程样板 Gerber ZIP](revision-v5/02_工程样板打样/CDUT-V5-NFC-Light-ENGINEERING-Gerber.zip) |

## 打样

V2/V3/V4/V5 外形均为 **100 × 70 × 1.6 mm**，双层 FR-4，黑色阻焊、白色丝印。

1. 下载、解压完整合集，打开所选版本的中文说明。
2. 嘉立创 PCB 下单上传该版本的 **Gerber ZIP**。
3. 对照工厂预览确认正反面、挂绳孔、颜色和表面处理。V2/V4 裸板无需 SMT 或钢网。

V2/V3 预览为沉金示意；V4 默认展示银色喷锡，也提供沉金预览。V5 按工程样板说明选择工艺。工艺和价格以实际订单为准，屏幕配色仅供参考。

V3 是功能原型，`docs` 中提供 BOM、贴片参考坐标和装配图，`firmware` 中提供灯效程序。需装配方核对元件和方向，并完成主控安装及程序写入；单独打裸板不会得到完整功能成品。

V5 是新增工程样板，使用 PCB 外围线圈从手机 NFC 场取能，通过 NTAG I²C plus 让一颗红灯点亮。它仍需贴片装配、天线调谐和实物验证；请先少量打样，不要把几何检查当作射频实测。完整原生工程、BOM、坐标、工程样板 Gerber、原理图和检查记录见 [V5 目录](revision-v5/)。

## NFC 使用

V3/V4 使用**另购的完整 NFC 成品贴纸**，不是 PCB 自带 NFC 芯片或天线。V5 则把 NFC 芯片和外围 PCB 线圈做进板内，手机靠近时由 NFC 场取能点亮红灯。建议先按各版本说明打样；V5 的贴片和调谐不能用 V4 的裸板下单方式替代。

支持 NFC 标签写入的手机可用 NFC Tools 写入网址，之后碰一碰读取；若希望以后修改，不要执行永久锁定。NFC 标签无需电池。更详细的说明见 [V4 使用指南](03_无灯NFC版_V4_当前选择/README-下单与NFC使用.md)。

## 工程与验证

每版含嘉立创 EDA 专业版工程、实际导出的 Gerber、正反面预览、设计源文件与验证记录；V2 另附 KiCad 文件及裸板机械模型。

各版已通过原生格式检查、嘉立创 EDA 规则检查，以及生产 Gerber 回读比对。V3 还包含电气连通检查和固件主机模拟检查。**尚未实物打样**，没有实测 NFC 距离或灯效硬件表现；生产前应核对工厂审单和首件。文件完整性记录见 `SHA256SUMS.txt`。

## 地图依据

学校官网[《成理平面图》](https://www.cdut.edu.cn/files/mapcl.pdf)，读取日期为 2026-12-20。地图为艺术化示意，“机电工程学院”为本次用户要求的定制标注；不作精确测绘或导航用途。各版设计依据见相应说明及 `docs/Sources.md`。
