# 个人知识库总索引（INDEX）

> 自动生成于 `2026-12-31 17:32` · 共收录 **39** 篇知识卡片。
> 维护原则：**新增前必先查重；同主题直接更新合并，绝不新建冗余副本。**

## 公司项目 (`01-company/`) — 25 篇

| 文档 | 标签 | 摘要 | 更新日期 |
| :--- | :--- | :--- | :--- |
| [老 YIMS（日本 YIJ/YRJ、泰国 YSC）性能调优、运维排障与业务改造集锦](01-company/legacy-yims-jp-th-ops-and-dev.md) | legacy-yims / yij / yrj / ysc / mysql8 / performance | 整合老 YIMS（yims_cloud + ytc-web-applications）海外线上与国内实战主题：YIJ 2.47 亿大表索引治理与僵尸索引清理、泰国 YSC 单核 VM + my.cnf 777 故障、YRJ/YIJ 电力看板导入与区域拆分规则、LuckyExcel 日文注音乱码修复、多 Sheet 导入与 MTBF/点检改造，以及工厂日历批设置清空周末 Bug 溯源与 Jenkins 发版核验。 | 2026-12-31 |
| [压铸稼动率异常偏低（队列积压）与合模数台账漏算排查及根治](01-company/yims-dc-sync-info-backlog-and-rate-recalc.md) | yims / die-casting / mq-backlog / DailyRateHistoryTask / mould-close | 排查压铸机正常生产却稼动率暴跌（qaDataWarnAlarmMsgTrigger 同步重查询拖死 dc_sync_info 队列）及补排班漏算合模台账（rebuildMouldClose 排末尾超时），并固化重算与兜底机制。 | 2026-12-31 |
| [YIMs+（LCP）平台发版机制与典型隐藏坑避坑手册](01-company/yims-lcp-release-table-ddl-pitfalls.md) | yims / lcp / release / system_menu / layout / spreadjs | 总结 YIMs+ 146→147 发版自动 DDL 机制、system_menu 写 NULL 导入 147 变空串致顶部导航塌陷、发版漏非主键索引、业务配置表不同步、MasterTableSource 重复 id 与分页返回值坑、SpreadJS 19.2.1 按钮失效、base_code 并发撞号、MySQL 8.0 year_month 保留字及字段超长引发 Vue 假报错的根因与解法。 | 2026-12-31 |
| [YIMs+ 复杂表格表单与 StarRocks 数据中心视图开发避坑](01-company/yims-plus-complex-form-and-sr-view.md) | yims-plus / spreadjs / starrocks / data-center-view / snowflake-id / html5 | 沉淀 YIMs+ 复杂 Excel 风格计划书模块（CT 削减推进计划）、StarRocks 通用视图 view_process_device 开发，以及 GoView 看板空壳直挂原生 HTML5+Canvas 2D 微应用（设备数据倾向分析）的核心模式与典型坑点。 | 2026-12-31 |
| [YIMs+ 报修联动变化点「外部流转」跳过节点校验与字段被覆盖排查（repairChangePushState）](01-company/yims-change-point-bpm-validation-pitfalls.md) | yims-plus / change-point / equipment-repair / bpm / validation / repairChangePushState | 定位 YIMs+ 变化点流转到「检技确认（节点5）」时因缺必填项（如「修了/换了什么?」）卡死且无法补填的根因，还原历史归档表追踪覆盖真相，并确立外部流转前置校验与自动兜底修复方案。 | 2026-12-30 |
| [YIMs+ 能源周期报表全套体系（配置联动 + 7 张报表 + 人工总结 + PPT 投屏改版）](01-company/yims-energy-reports-and-configs.md) | yims-plus / energy-report / spreadjs / starrocks / ai-report / ppt-report | 记录 YIMs+ 周期报告→能源报告模块从 0 到 1 全套架构（Phase 1 能源生产线/期基准/期目标/市政电量/计划产量 4 大前置配置、Phase 2 全厂与分 5 课 7 张能源报表及年度月度总调度）、仪表台账去「占比」+ 1表多线按当日报工产量动态均摊电量，及生产性管理报告与计划书改版。 | 2026-12-30 |
| [YIMs+ 四大核心指标（稼动率/不良率/直行率/达成率）规则统一与 20 项源码改造（sql/78）](01-company/yims-four-core-kpi-rules-and-alignment.md) | yims-plus / kpi-formula / DailyRateHistoryTask / active-rate / ng-rate / straight-rate | YIMs+ 稼动率/不良率/直行率/达成率四大核心指标对标 2026-12-16 确认版 F 列全量核对与 20 项平台函数/看板改造（sql/78），以及 MySQL 元组 IN 雪花 ID 丢精度等 4 个核心避坑点。 | 2026-12-30 |
| [基恩士 KEYENCE SR-G100 无线扫码枪断连排查与重新配对 SOP](01-company/keyence-sr-g100-scanner-pairing.md) | 基恩士 / KEYENCE / SR-G100 / SR-UB1 / 扫码枪 / 车间硬件 | 记录公司车间产线基恩士 SR-G100 + SR-UB1 无线扫码枪现场扫不出字的完整排查步骤、指示灯前后对比及标准重新配对流程。 | 2026-12-29 |
| [YIMs+ 后台定时任务调用 Agno 智能体 4 个底层 Bug 与闲时错峰调度体系](01-company/yims-agno-ai-report-graalvm-restapi.md) | yims / agno / graalvm / restapi / ai-report / scheduler | 定位 YIMs+ 后台定时任务调 Agno 的 4 个非鉴权底层 Bug（OkHttp multipart 正则不匹配、RestManager 顶层数组返 null、GraalVM LinkedHashMap 调 JSON.stringify 得 "{}"、/c-session-detail-new 对非流式后台任务 15s 误判僵尸 CANCELLED），确立纯只读 /agno/c-sessions/{sid} 轮询与全厂 8 类 AI 报告闲时错峰调度体系。 | 2026-12-29 |
| [服务器宕机应急——品质/设备点检离线 Excel 共享盘双向同步架构](01-company/yims-emergency-offline-excel-sync.md) | yims / disaster-recovery / excel / smb / docker / python | 记录将现场点检与 YIMs+ 服务器物理解耦的应急方案：基于 192.168.0.85 共享盘 + 146/147 Python Docker 服务实现防呆模板自动生成、简化命名离线填报、恢复后 Dry-Run 预检 + 逐文件事务入库 + 原生 BPM 推送。 | 2026-12-29 |
| [YIMs+（146/147）慢查询索引治理、点检性能埋点、平板排行与磁盘存储审计](01-company/yims-plus-perf-optimization-and-trace-log.md) | yims-plus / mysql-index / performance / observability / spot-check / quality-record | 全面记录 146/147 生产库严重卡顿治理（千兆网卡满载、错误日志轮询、11 个在线索引、点检脚本去 N+1/加缓存）、端到端性能埋点与平板实测排行、以及 147 磁盘与 MySQL 大表存储审计。 | 2026-12-29 |
| [YIMs+ 品质特性/点检导入导出、空行/全0单据防呆与作业标准书隔离修复](01-company/yims-quality-checklist-spot-import-export-and-blank-row-fixes.md) | yims-plus / quality-checklist / spot-equipment / excel-import-export / adverse-disposal / work-instruction | 沉淀 YIMs+ 品质特性管理/点检项目老模板双向导入导出与百万行流式导出方案、SpreadJS 空行与不良品全 0 单据防呆漏洞修复、以及作业标准书/作业手顺共表串数据与审批不落库 Bug 根治经验。 | 2026-12-29 |
| [YIMs+ 直行率（新老系统/多机种/月度口径）与产出工程倍率计算规则全解](01-company/yims-straight-rate-and-output-rate-formulas.md) | yims / straight-rate / fpy / output-rate / ct / kpi-formula | 厘清工位/设备/工程/产线四级直行率在新老 YIMS 间的关键口径差异、多机种合并与前端请求竞态错线问题，以及产出工程倍率对实际产量与最频 CT 的收敛改法。 | 2026-12-29 |
| [压检机二维码「漏采集」争议三层取证排查法](01-company/yims-scada-leak-test-false-missing-audit.md) | yims / scada / plc / mongodb / poka-yoke / troubleshooting | 总结通过网关日志、MongoDB 信号链与 PLC 物理运行状态 D7001 精准定责压检机漏采集的方法，并揭示 mode=2 手动模式不发握手信号与 stationQrReady 返回码 2 误导现场的两大盲区。 | 2026-12-28 |
| [压铸智能体平台（agent_engine + biz_agent_workspace）架构解析与超时诊断](01-company/biz-agent-platform-architecture-and-diagnostics.md) | ai-agent / agent-engine / biz-agent-workspace / agno / gitlab-140 / diagnostics | 总结公司内网 192.168.0.140 GitLab 只读拉取机制、agent_engine (0.8.41) + biz_agent_workspace 的单主循环+三层解耦生产架构与短板，以及 146 PG 会话 616 秒超时的实战拆解方法。 | 2026-12-25 |
| [SCADA 网关（lcp-gateway-go）工位防呆写回 2 排查与仓库治理](01-company/scada-gateway-ch22240-and-repo-audit.md) | scada / lcp-gateway-go / plc / postgres / mongodb / git-audit | 记录 172.168.13.251 AI 检查设备 CH22240/CH22241 持续向 PLC 写回 2 的双根因全链路排查法、给电气/PLC 的 4 组硬证据模式，以及 lcp_scada_gateway 线上版本核验与合分支前审计。 | 2026-12-25 |
| [YIMs+ 保全/技术报修列表 20 秒超时排查与覆盖索引+延迟关联优化](01-company/yims-bpm-repair-list-sql-optimization.md) | yims / mysql / bpm_process_instance / sql-optimization / covering-index / deferred-join | 解决 repairRecordDataSource（27 个报修菜单共用）因 bpm_process_instance 3.4GB 聚簇索引回表与 9 表 JOIN 分页 COUNT 导致的 20 秒 JDBC 超时，响应降至 20~300ms。 | 2026-12-25 |
| [三坐标（CMM）多夹具漏导 & 扫码枪故障缺码入库修复与隔离规范](01-company/yims-cmm-three-coordinate-import-bugs.md) | yims / cmm / three-coordinate / go / file_oper_plugin | 定位 147:8066 Go 解析服务 file_oper_plugin 未推 Git 被覆盖导致多夹具回退、**扫码 占位符误判真码及 0 命中静默进 success/ 的缺陷，确立有码必扫真码、不匹配进 unmatched/ 规范。 | 2026-12-25 |
| [车间新购工业一体机（Intel J1900 + 基恩士 SRX100）扫码失焦与整机死机软硬件排查](01-company/yims-industrial-pc-scanner-freeze-diag.md) | yims / pad-report / industrial-pc / j1900 / keyence / chrome | 排查并解决上汽产线新一体机「扫不上 + 持续扫整机僵死」问题，覆盖前端自动保焦/音频单例/版本弹窗去重、中文输入法干扰及 Intel J1900 + Win10 1909 三项硬件系统优化。 | 2026-12-25 |
| [加工线刀具更换实绩寿命归零/负数 & 长寿命分析缺失排查与修复](01-company/yims-knife-life-and-longlife-bugs.md) | yims / knife / tool-life / brother-cnc / sql-window-function | 定位自动采集换刀清零旧刀寿命、延迟登记覆盖峰值、Brother 兄弟机剩余倒数模式出现负数、以及 tableSourceknifeLonglifeAnalysis 窗口函数缺分组维度导致多机台记录消失的根因与修复。 | 2026-12-25 |
| [YIMs+ 模具报修→装模→生产确认→待送检关联断裂排查（repair_ids 误清空）](01-company/yims-mould-repair-flow-bugs.md) | yims / mould / bpm / repair_ids / bug-fix | 定位旧送检单终审通过时将模具 yims_mould_info.repair_ids 一刀切置 NULL、误清在途新维保单导致后续无法进入待送检列表的 Bug，并给出精准剔除修复。 | 2026-12-25 |
| [一体机误报「上序跳工程 NG」根因（共用异步池拥堵）与三线程池舱壁隔离改造](01-company/yims-pad-report-async-threadpool-isolation.md) | yims / pad-report / java / thread-pool / bulkhead / kingdee | 定位 T260 一检扫完变绿但二检连续 6~7 分钟报「上序跳工程 NG」的跨产线队列阻塞根因，通过 yims_record_finish 同步写入 + 扫码/打印/ERP 三线程池隔离根治。 | 2026-12-25 |
| [千万级 yims_record_finish（MySQL + StarRocks + 双中台映射）零锁表加列与历史回填实战](01-company/yims-record-finish-is-high-speed-backfill.md) | yims / mysql / starrocks / ddl / backfill / is_high_speed | 记录为 1,283 万行 yims_record_finish 在线追加 is_high_speed 字段、同步两张平台映射表与 5 个采集函数、以及百万级历史数据在 StarRocks 3.5 与 MySQL 147 平滑回填的完整规范与语法避坑。 | 2026-12-25 |
| [一体机报工与 PDA 联动金蝶 ERP 排障手册（重码、删单吞错、重复下推、大箱票差异）](01-company/yims-report-pad-pda-kingdee-troubleshooting.md) | report / pad-report / pda / kingdee-erp / box-ticket / yims-plus | 汇总一体机 D:\工作项目\report、yims_pda 与金蝶 ERP（192.168.0.158:10005 / 8182）联动的四大高频线上问题：二检重码拦截、删单吞错与反审核死循环、PDA 委外收料超时重复下推、有工序汇报无生产入库大箱票差异。 | 2026-12-25 |
| [YIMS+ 数据存储全景与 71GB 大表 bpm_execution_log 零侵入列裁剪同步到 StarRocks](01-company/yims-starrocks-bigtable-narrow-sync.md) | yims / starrocks / mysql / data-sync / bpm_execution_log / architecture | 梳理 YIMS+ MySQL/StarRocks/智能体视图 3 层分工全景，并总结 71.3GB bpm_execution_log 不改原表、按主键水位裁剪 4 个大 JSON 列增量同步至 StarRocks（压缩后仅 15MB）的标准架构。 | 2026-12-25 |

## 外贸相关 (`02-foreign-trade/`) — 7 篇

| 文档 | 标签 | 摘要 | 更新日期 |
| :--- | :--- | :--- | :--- |
| [工业外贸短视频（Facebook Reels / TikTok / YouTube）自然流打法与长短协同](02-foreign-trade/b2b-social-video-organic-traffic-playbook.md) | FacebookReels / TikTok / YouTubeShorts / 自然流 / 外贸获客 / 经销商爽剧模板 | 针对高客单工业品在海外社媒的自然流冷启动排错、0-2 秒强钩子公式、发电机冷启动实拍暗号、4 拍经销商爽剧模板（含 Promo Studio 系统化落地）及长短协同打法。 | 2026-12-31 |
| [鼎钢外贸独立站门户（dinggang_site）架构、多语言逻辑与线上运维加固](02-foreign-trade/dinggang-company-site.md) | foreign-trade / independent-site / nginx / certbot / deployment / dinggang | 记录外贸独立站 dinggang_site 的仓库位置、多语言切换优先级、阿里云 8.220.89.60 部署拓扑、HTTPS 自动续期、跨服 SMTP/IMAP 中转，以及面向海外经销商/OEM/SKD 组装厂的 B2B 渠道定位改版。 | 2026-12-31 |
| [发电机外贸客户订单与全套单证系统（GenTrade Pro）架构、实战功能与合同风控](02-foreign-trade/generator-trade-web-system.md) | foreign-trade / generator / trade-docs / email-automation / imap-sync / sqlite | 总结成都鼎钢卓越科技发电机外贸系统 GenTrade Pro 的架构、P0-P2 全量单证功能、合同风控，以及西非拓客自动打标、定时智能发信、IMAP 回信/退信同步与数据分析闭环。 | 2026-12-31 |
| [外贸独立站 Google SEO / GSC 排障与阿里云域名备案规则](02-foreign-trade/google-seo-gsc-and-aliyun-icp.md) | Google SEO / GSC / 独立站 / dinggangpower / 阿里云备案 / 结构化数据 | 总结外贸独立站（dinggangpower.com）Google 收录提速、GSC 常见报错（Sitemap 裸 IP、Merchant offers、canonical 重复页）修复及阿里云个人/企业备案与海外免备案规则。 | 2026-12-31 |
| [外贸双向实时同声传译系统（DINGGANG Live Interpreter）云端+本地双模架构与运维](02-foreign-trade/live-interpreter-simultaneous-translation.md) | 同声传译 / Gemini Live API / WebAudio / WASAPI / VB-Cable / 8.156.40.186 | 记录自研双向实时同声传译系统 live-interpreter 在 8.156.40.186:8771/live/ 统一工作台的云端 WebAudio 部署拓扑、Voxis 级 Windows 全局声卡一键接管（免配置微信/WhatsApp）、海外 10808 隧道复用及排坑实录。 | 2026-12-31 |
| [发电机外贸赛道 AI 降维打法与加纳（Ghana）市场实战攻略](02-foreign-trade/ghana-and-ai-generator-export-playbook.md) | foreign-trade / generator / ghana / ai-workflow / gsa-coc / dumsor | 总结全球柴油发电机出口趋势与高利润甜点区、基于独立站+单证系统+AI工作流的 5 大降维获客打法，以及西非首站加纳（Ghana）的市场优势、5 大强制清关/技术/收汇硬坑与落地打法。 | 2026-12-30 |
| [Meta 生态（WhatsApp / Facebook）风控封号排查与多号运营规范](02-foreign-trade/meta-whatsapp-facebook-risk-control.md) | WhatsApp / Facebook / Meta / 封号排查 / 公共主页 / 外贸社媒 | 总结 WhatsApp 解封后邮箱验证消失/安全锁处理、Facebook 导出日志定位封号根因、Meta 设备/IP 定位原理及公共主页多号授权规范。 | 2026-12-25 |

## 个人沉淀 (`03-personal/`) — 7 篇

| 文档 | 标签 | 摘要 | 更新日期 |
| :--- | :--- | :--- | :--- |
| [AI 视频生成（Veo 3 / 图生视频）提示词工程与穿帮修复实战](03-personal/ai-video-generation-prompt-and-artifact-fixes.md) | Veo3 / Gemini / GoogleFlow / AI视频 / PromptEngineering / 穿帮修复 | 总结 Google Veo 3 / 图生视频在商业写实与工业大片中的工具选型、垫图规范、高成功率提示词防穿帮规则，以及零消耗额度的后期手术修补方案。 | 2026-12-31 |
| [Cursor 到 Antigravity 技能/规则迁移、跨机同步与日常使用备忘](03-personal/antigravity-cursor-migration-and-sync.md) | antigravity / cursor / skills / sync / privacy / proxy | 记录 Cursor 本地与云端技能/规则迁移至 Antigravity 的标准路径、GitHub 私有库跨机同步方案、Google 家庭组隐私隔离结论、Antigravity 模型选型速查及常用 UI/额度/代理排查备忘。 | 2026-12-31 |
| [MoneyPrinterTurbo / Promo Studio 视频生成智能体架构与部署运维指南](03-personal/moneyprinterturbo-promo-studio-architecture.md) | MoneyPrinterTurbo / PromoStudio / HyperFrames / HeyGen / MiniMax / SenseVoice | 基于开源 MoneyPrinterTurbo 二次开发的 B2B 视频生成智能体（promo_agent）完整架构、四大制片引擎（含爆款经销商 4 拍爽剧）、素材库来源分类/标签/MD5 去重规范、HyperFrames 网页版式、音视频母带、HeyGen 隧道中转、SenseVoice 离线语音录入与低流量服务器部署避坑方案。 | 2026-12-31 |
| [AI 视频自媒体多平台起号与四层变现策略（抖音/视频号/小红书）](03-personal/ai-video-self-media-and-promo-studio.md) | ai-video / self-media / 抖音 / 视频号 / 小红书 / monetization | 总结基于自研 AI 视频系统（详见 moneyprinterturbo-promo-studio-architecture.md）在抖音、视频号、小红书的赛道选择、差异化打法、微信视频号分成与采集规则，以及四层变现金字塔。 | 2026-12-29 |
| [Chrome / Edge 本地 PDF 预览崩溃（Adobe Acrobat 扩展劫持）修复](03-personal/browser-pdf-preview-fix.md) | Chrome / Edge / PDF / Adobe Acrobat / 浏览器排障 | 解决 Chrome / Edge 打开本地大体积 PDF 文件时因 Adobe Acrobat 浏览器扩展劫持导致的灰底哭脸崩溃问题。 | 2026-12-29 |
| [每日菜谱项目（family-menu）极简轻量架构重构实践（Go + SQLite 单二进制）](03-personal/family-menu-lite-refactor.md) | personal-project / go / sqlite / vue3 / lightweight / deployment | 记录个人家庭饭桌决策系统 family-menu 从 Spring Boot + MySQL（~700MB-1GB 内存）重构为 Go + SQLite + go:embed 单二进制（仅 9.6MB 内存）的瘦身范式与部署信息。 | 2026-12-25 |
| [Visa 外币卡线上/境外使用避坑与 CVV 防盗刷指南](03-personal/visa-card-usage-and-security.md) | visa / payment / security / overseas / personal-finance | 整理 Visa 卡在海外线上支付、国内绑卡、出国刷卡的实用规则，以及 DCC 汇率避坑、大陆卡段 AI 拒付说明和零成本防盗刷措施。 | 2026-12-25 |

## 其它 (`04-other/`) — 0 篇

_暂无记录_
