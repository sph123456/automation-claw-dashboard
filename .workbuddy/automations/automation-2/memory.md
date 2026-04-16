# Automation-2 执行历史

## 2026-04-16 09:41 首次执行

**状态**: 成功

**数据拉取结果**:
- 线上整体分渠道ByMonth (tblbWqKXFwVmGhUp): 38 条
- 线上整体汇总ByDay (tblQUu7osfaj8xnI): 106 条
- 线上整体分城市数据ByDay (tbldT0EsjVAFxVNm): 641 条
- 线上整体分城市数据ByMonth (tblDmqtkRB7FFtdP): 13 条
- 线上整体分城市分渠道ByDay (tbllWFyN1MFSGYu4): 4632 条
- **合计**: 5430 条

**生成文件**:
- `dashboard-tools/cache/*.json` - 各表原始数据缓存
- `dashboard-tools/dashboard.html` - 静态可视化看板（~34KB）

**注意事项**:
- 飞书API需绕过SSL证书验证（已在 fetch_data.py 中处理）
- Token 有效期约6000秒，每次执行需重新获取
- gen_dashboard.py 使用模板文件方式规避 Python f-string 与 JS 语法冲突
