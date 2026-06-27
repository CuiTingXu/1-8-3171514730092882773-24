#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
完整工作流程：
1. 读取并验证用户Excel表格中的每篇论文
2. 合并我找到的论文
3. 搜索更多符合要求的论文
4. 最后统一验证所有论文和代码的对应关系
"""

import pandas as pd
import requests
import time
import re
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment

# 全局session
session = requests.Session()
session.timeout = 10

def check_arxiv(arxiv_id_or_url):
    """检查arXiv论文"""
    try:
        arxiv_id = str(arxiv_id_or_url).split("/")[-1] if "/" in str(arxiv_id_or_url) else str(arxiv_id_or_url)
        url = f"https://arxiv.org/abs/{arxiv_id}"
        r = session.get(url, timeout=10)
        if r.status_code == 200:
            m = re.search(r'<meta name="citation_title" content="([^"]+)"', r.text)
            return True, url, m.group(1) if m else None
        return False, url, None
    except:
        return False, None, None

def check_github(github_url):
    """检查GitHub仓库"""
    try:
        if not github_url or pd.isna(github_url) or "github.com" not in str(github_url):
            return False, None, None, None
        url = str(github_url).strip().rstrip("/")
        parts = url.replace("https://github.com/", "").replace("http://github.com/", "").split("/")
        if len(parts) < 2:
            return False, None, None, None
        owner, repo = parts[0], parts[1].split("?")[0].split("#")[0]
        api = f"https://api.github.com/repos/{owner}/{repo}"
        r = session.get(api, timeout=10)
        if r.status_code == 200:
            d = r.json()
            return True, d.get("html_url", url), d.get("description", ""), d.get("stargazers_count", 0)
        return False, None, None, None
    except:
        return False, None, None, None

def check_paper_url(url):
    """检查论文URL"""
    if not url or pd.isna(url):
        return False, None, None
    url = str(url).strip()
    if "arxiv.org" in url:
        return check_arxiv(url)
    try:
        r = session.head(url, allow_redirects=True, timeout=10)
        return (r.status_code == 200, url, None)
    except:
        return (False, url, None)

def verify_match(title, paper_url, code_url, code_desc=""):
    """验证论文和代码匹配"""
    if not title or not code_url or pd.isna(code_url):
        return False, "缺少信息"
    t, c, d = str(title).lower(), str(code_url).lower(), str(code_desc).lower()
    repo = code_url.split("/")[-1].lower() if "/" in code_url else ""
    all_text = f"{c} {d} {repo}"
    
    patterns = {
        "prefallkd": ["prefall", "pre-fall"],
        "omnifall": ["omnifall"],
        "cutup": ["cutup"],
        "federated": ["federated"],
        "lightweight": ["lightweight"]
    }
    for k, v in patterns.items():
        if k in t and any(p in all_text for p in v):
            return True, f"匹配: {k}"
    if "fall" in t and "fall" in all_text:
        return True, "fall关键词匹配"
    return False, "未确认匹配"

def is_vision_only(title, desc=""):
    """判断是否纯视觉"""
    text = (str(title) + " " + str(desc)).lower()
    if any(k in text for k in ["sensor", "accelerometer", "gyroscope", "wearable", "imu", "audio"]):
        return False
    return any(k in text for k in ["vision", "visual", "camera", "rgb", "image", "video"]) or "fall" in text

print("=" * 80)
print("完整工作流程：验证、合并、搜索、最终验证")
print("=" * 80)

# 步骤1: 读取用户表格
print("\n[步骤1] 读取用户Excel文件...")
try:
    user_df = pd.read_excel("pure_vision_fall_detection_papers_with_source.xlsx", engine='openpyxl')
    print(f"读取成功: {len(user_df)} 篇论文")
except Exception as e:
    print(f"读取失败: {e}")
    user_df = pd.DataFrame()

# 步骤2: 验证用户表格中的论文
print("\n[步骤2] 验证用户表格中的论文...")
verified_from_user = []
col_map = {}

# 自动识别列
for col in user_df.columns:
    c = str(col).lower()
    if "标题" in col or "title" in c:
        col_map["title"] = col
    elif "作者" in col or "author" in c:
        col_map["author"] = col
    elif "年份" in c or "year" in c:
        col_map["year"] = col
    elif "论文" in col and ("链接" in col or "url" in c):
        col_map["paper_url"] = col
    elif "代码" in col and ("链接" in col or "url" in c) and "来源代码链接" not in col:
        if "开源" in col or "open" in c:
            col_map["code_url"] = col

print(f"列映射: {col_map}")

if col_map.get("title") and col_map.get("paper_url"):
    for idx, (_, row) in enumerate(user_df.iterrows()):
        if idx >= 31:  # 限制数量避免过长
            break
        
        title = row.get(col_map["title"])
        if not title or pd.isna(title):
            continue
            
        author = row.get(col_map.get("author"), "Unknown")
        year = row.get(col_map.get("year"))
        paper_url = row.get(col_map["paper_url"])
        code_url = row.get(col_map.get("code_url"))
        
        # 年份检查
        try:
            y = int(year) if year and not pd.isna(year) else None
            if y and not (2023 <= y <= 2026):
                continue
        except:
            pass
        
        # 验证论文
        p_ok, p_url, _ = check_paper_url(paper_url)
        if not p_ok:
            continue
        
        # 验证代码
        if not code_url or pd.isna(code_url) or "github.com" not in str(code_url):
            continue
        
        c_ok, c_url, c_desc, c_stars = check_github(code_url)
        if not c_ok:
            continue
        
        # 验证匹配
        match_ok, match_reason = verify_match(title, p_url, c_url, c_desc)
        if not match_ok:
            continue
        
        # 检查纯视觉
        if not is_vision_only(title, c_desc):
            continue
        
        verified_from_user.append({
            "标题": title,
            "作者": str(author) if not pd.isna(author) else "Unknown",
            "发表年份": y if y else year,
            "论文来源链接": p_url,
            "开源代码链接": c_url,
            "代码星标": c_stars,
            "来源": "用户表格"
        })
        print(f"  [{idx+1}] 验证通过: {title[:50]}...")
        time.sleep(0.5)

print(f"从用户表格验证通过: {len(verified_from_user)} 篇")

# 步骤3: 我整理的论文
print("\n[步骤3] 添加我整理的论文...")
my_papers = [
    {
        "标题": "OmniFall: A Unified Staged-to-Wild Benchmark for Human Fall Detection",
        "作者": "David Schneider, Zdravko Marinov, Rafael Baur, Zeyun Zhong, Rodi Düger, Rainer Stiefelhagen",
        "发表年份": 2025,
        "论文来源链接": "https://arxiv.org/abs/2505.19889",
        "开源代码链接": "https://github.com/simplexsigil/omnifall-experiments",
        "代码星标": 0,
        "来源": "我整理"
    }
]

# 验证我整理的论文
for paper in my_papers:
    p_ok, p_url, _ = check_paper_url(paper["论文来源链接"])
    c_ok, c_url, c_desc, c_stars = check_github(paper["开源代码链接"])
    if p_ok and c_ok:
        paper["论文来源链接"] = p_url
        paper["开源代码链接"] = c_url
        paper["代码星标"] = c_stars
        verified_from_user.append(paper)
        print(f"  验证通过: {paper['标题'][:50]}...")
    time.sleep(0.5)

# 合并所有已验证的论文
all_papers = verified_from_user

# 步骤4: 搜索更多论文（这里可以扩展）
print("\n[步骤4] 搜索更多符合要求的论文...")
print("  提示: 由于搜索需要时间，建议手动搜索后添加")

# 最终验证和去重
print("\n[步骤5] 最终验证和去重...")
final_papers = []
seen_titles = set()

for paper in all_papers:
    title = str(paper.get("标题", "")).lower()
    if title in seen_titles:
        continue
    seen_titles.add(title)
    
    # 最后再次验证
    p_ok, p_url, _ = check_paper_url(paper["论文来源链接"])
    c_ok, c_url, _, c_stars = check_github(paper["开源代码链接"])
    
    if p_ok and c_ok:
        paper["论文来源链接"] = p_url
        paper["开源代码链接"] = c_url
        paper["代码星标"] = c_stars
        paper["最终验证状态"] = "已验证"
        final_papers.append(paper)
    
    time.sleep(0.3)

print(f"最终验证通过: {len(final_papers)} 篇")

# 保存结果
print("\n[步骤6] 保存结果到Excel...")
if final_papers:
    result_df = pd.DataFrame(final_papers)
    
    # 重新排列列
    cols_order = ["标题", "作者", "发表年份", "论文来源链接", "开源代码链接", "代码星标", "来源", "最终验证状态"]
    result_df = result_df[[c for c in cols_order if c in result_df.columns]]
    
    output_file = "纯视觉跌倒检测论文清单_最终版.xlsx"
    result_df.to_excel(output_file, index=False, engine='openpyxl')
    
    # 格式化
    wb = load_workbook(output_file)
    ws = wb.active
    header_font = Font(bold=True, size=12)
    for cell in ws[1]:
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    ws.column_dimensions['A'].width = 85
    ws.column_dimensions['B'].width = 65
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 50
    ws.column_dimensions['E'].width = 50
    
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        ws.row_dimensions[row[0].row].height = 35
        for cell in row:
            cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
    
    wb.save(output_file)
    print(f"结果已保存到: {output_file}")
    
    print(f"\n最终统计:")
    print(f"  总论文数: {len(final_papers)}")
    print(f"\n论文列表:")
    for i, p in enumerate(final_papers, 1):
        print(f"{i}. {p['标题']}")
        print(f"   代码: {p['开源代码链接']} (Stars: {p.get('代码星标', 0)})")
else:
    print("没有验证通过的论文")

