#!/usr/bin/env python3
"""飞书多维表格数据拉取脚本（使用ssl bypass）"""
import json
import urllib.request
import urllib.parse
import ssl
import os
import sys

TOKEN = "t-g1044g9oJONQC7F5DLXZ5MEOAE4R53KMW2UGPITL"
APP_TOKEN = "Trf1b2Ou9aEyjPssOIOcFh57nac"

TABLES = {
    "线上整体分渠道ByMonth": "tblbWqKXFwVmGhUp",
    "线上整体汇总ByDay": "tblQUu7osfaj8xnI",
    "线上整体分城市数据ByDay": "tbldT0EsjVAFxVNm",
    "线上整体分城市数据ByMonth": "tblDmqtkRB7FFtdP",
    "线上整体分城市分渠道ByDay": "tbllWFyN1MFSGYu4",
}

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

# 忽略SSL证书验证
SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

def fetch_table_records(table_id, table_name):
    """分页拉取表格所有记录"""
    all_records = []
    page_token = None
    page = 0
    
    while True:
        url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{table_id}/records?page_size=500"
        if page_token:
            url += f"&page_token={urllib.parse.quote(page_token)}"
        
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"  ERROR fetching {table_name} page {page}: {e}", file=sys.stderr)
            break
        
        if data.get("code") != 0:
            print(f"  API Error for {table_name}: code={data.get('code')} msg={data.get('msg')}", file=sys.stderr)
            break
        
        items = data.get("data", {}).get("items", [])
        all_records.extend(items)
        page += 1
        
        has_more = data.get("data", {}).get("has_more", False)
        page_token = data.get("data", {}).get("page_token")
        
        if not has_more or not page_token:
            break
    
    return all_records

def main():
    output_dir = os.path.dirname(os.path.abspath(__file__))
    cache_dir = os.path.join(output_dir, "cache")
    os.makedirs(cache_dir, exist_ok=True)
    
    summary = {}
    all_data = {}
    
    for name, table_id in TABLES.items():
        print(f"正在拉取: {name} ({table_id})...")
        records = fetch_table_records(table_id, name)
        count = len(records)
        summary[name] = count
        all_data[name] = records
        print(f"  -> {count} 条记录")
        
        # 保存单表缓存
        cache_file = os.path.join(cache_dir, f"{table_id}.json")
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump({"table_name": name, "table_id": table_id, "count": count, "records": records}, f, ensure_ascii=False, indent=2)
    
    # 保存汇总缓存
    summary_file = os.path.join(cache_dir, "summary.json")
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    # 同时输出JSON供HTML生成脚本读取
    all_data_file = os.path.join(cache_dir, "all_data.json")
    with open(all_data_file, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
    
    # 输出摘要
    print("\n=== 数据更新成功 ===")
    for name, count in summary.items():
        print(f"  {name}: {count} 条")
    total = sum(summary.values())
    print(f"  合计: {total} 条")
    
    return summary

if __name__ == "__main__":
    main()
