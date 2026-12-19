# ShiftLedger · 工时与收入账本

[English](README.md) · [应用架构](docs/architecture.md) · [数据模型](docs/database-design.md) · [验证与局限](docs/retrospective.md)

班次不同，时薪也可能不同。再加上餐补和停车扣费，只看月底总额很难核对每一天的收入。ShiftLedger 把每日工时、时薪和补扣款放在同一份本地账本里，可以从月历查看记录，再按时间区间核对收入构成。

**可运行的个人项目原型** · Python 3.13 · PyQt5 · SQLite · Matplotlib · 中文界面

## 界面预览

| 月历与工时汇总 | 每日工时与收入构成 |
| --- | --- |
| ![Calendar](docs/screenshots/calendar.png) | ![Report](docs/screenshots/reports.png) |
| ![Daily entry](docs/screenshots/entry.png) | ![Adjustments](docs/screenshots/adjustments.png) |

第二行展示单日编辑和补扣款模板。截图全部使用虚构数据。

## 在 Windows 上运行

安装 Python 3.13 和 Python 启动器，在仓库根目录打开 PowerShell，执行以下命令。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

1. 在「薪水」添加时薪 20 元的班次，在「补贴」添加 10 元餐补和 5 元停车扣款。
2. 在「首页」选一天，点「快捷打卡」，录入 8 小时并勾选上述两项，保存后应得到 **8 × 20 + 10 − 5 = 165 元**。
3. 在「统计」选择对应月份。如果仍显示旧数据，切换统计周期后再查看。

首次运行会创建本地文件 `data/baobaotimer.db`。请妥善保管，备份前先关闭程序。「清除数据库」经确认后会删除所有日期的记录和模板。农历标签依赖可选的 `zhdate`，缺少它仍可使用核心功能。

## 功能与实现

- 单日与批量打卡共用录入表单，可以按日期标记结算状态。
- 薪水和补扣款模板支持排序与隐藏，历史记录仍能关联原始条目。
- 统计支持周、月、年和自定义区间，展示每日工时、收入构成、最长连续记录天数，并与前一个等长区间比较。

| 代码入口 | 职责 |
| --- | --- |
| [main.py](main.py) 与 [主窗口](views/main_window.py) | 初始化数据库和 Qt，在四个页面之间切换 |
| [日历组件](views/components) 和 [对话框](views/dialogs) | 选择日期、收集表单输入 |
| [页面](views/pages) | 展示月历、统计图表与模板编辑器 |
| [数据库](database/db.py) 和 [配置服务](database/setup_service.py) | 建表、迁移和管理模板 |
| [WorkService](database/work_service.py) | 在同一事务内保存单日记录并替换补扣款明细 |
| [CalcService](database/calc_service.py) | 按打卡 ID 合并联表结果，避免多条明细重复计薪 |

## 使用边界与后续方向

每天手动录入一条记录。结算标记只用于跟踪状态，不会转账或锁定金额。编辑时薪或补扣款类型可能改变历史收入。批量打卡按天分别提交，覆盖时可能清空备注。

后续可优先为历史记录保存费率快照、改用整数分存储金额，并为批量操作增加回归测试。详见[验证与局限](docs/retrospective.md)。
