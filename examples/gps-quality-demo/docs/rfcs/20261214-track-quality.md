# GPS 采样质量统计 · 第一版

## 目标
用 Python 3.10+ 标准库实现一条本地命令，按行统计 CSV 样本，输出可读摘要或 JSON。样本为合成数据，阈值仅用于演示协作流程。所有命令在 gps-quality-demo 根目录执行。

## 三个模块的约定

- ingest 只写 `gps_report/reader.py`。提供 `read_rows(path)`，输入 str 或 Path，返回可迭代的字典行。使用 UTF-8，兼容 BOM。表头必须包含 fix、satellites、hdop 三列，缺列或空文件抛 ValueError，其他列允许存在。只含表头合法。忽略物理空行，字段缺值仍传给下游。打开失败保留 OSError。
- quality 只写 `gps_report/quality.py`。提供 `classify(row)` 和 `summarize(rows)`。有效行要求 fix 为去空白后的文本 1，satellites 能解析成非负整数，hdop 能解析成有限非负浮点数。缺字段、空值、无定位或其他不合要求的行计入 invalid。有效行同时满足 satellites >= 6 且 hdop <= 2.0 计 good，其余计 weak。读入和汇总各单次遍历即可。
- cli 只写 `gps_report/__main__.py`。以相对导入调用前两个模块。`python -B -m gps_report data/track.csv` 默认输出一行 `total=8 good=4 weak=2 invalid=2 good_rate_pct=50.00`。支持 `--format json` 和 `--format text`。文件、编码和表头错误返回退出码 2，标准错误说明原因，不输出堆栈。gps_report 用 Python 命名空间包，无需 __init__.py。
- 结果由 summarize 以 dict 返回，键为 total、good、weak、invalid、good_rate_pct。前四项是整数，最后一项为 100 * good / total 四舍五入到两位小数，分母含无效样本，空数据为 0.0。JSON 直接序列化该字典。
- qa 只写 `tests/test_report.py`，使用 unittest。覆盖边界、缺失值、非有限值、空输入、表头、样例 CLI 两种输出以及输入错误。测试使用当前 Python，临时数据放在临时目录。

## 交付
接口确定后可并行开发三个模块和验收用例。测试人员在模块到齐后做集成验收。主 Agent 统一更新账本、写入各组反馈和实测结果。全局文件检查应覆盖 gps_report、data、tests 三个目录，不允许遗漏、冲突、缺文件或缺文档。
