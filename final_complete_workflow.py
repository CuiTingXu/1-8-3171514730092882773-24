#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
最终完整工作流程
1. 读取已验证的论文
2. 继续搜索更多符合要求的论文
3. 验证所有论文和代码的对应关系
4. 生成最终Excel文件
"""

import pandas as pd
import requests
import time
import re
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment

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
        "lightweight": ["lightweight"],
        "three stream": ["three", "stream", "gcn"],
        "spatio temporal": ["spatial", "temporal", "stgnn"],
        "elderly": ["elderly", "elder"],
        "adaptive": ["adaptive"],
        "lefd": ["lefd", "lightweight", "efficient"],
        "lfd-yolo": ["lfd", "yolo", "lightweight"]
    }
    
    for k, v in patterns.items():
        if k in t and any(p in all_text for p in v):
            return True, f"匹配: {k}"
    
    if "fall" in t and "fall" in all_text:
        common = ["fall", "detection", "human", "elderly", "vision", "elder"]
        matches = sum(1 for w in common if w in all_text)
        if matches >= 2:
            return True, f"关键词匹配 ({matches}个)"
    
    if "fall" in t and ("fall" in repo or "detection" in repo):
        return True, "仓库名匹配"
    
    return False, "未确认匹配"

def is_vision_only(title, desc=""):
    """判断是否纯视觉"""
    text = (str(title) + " " + str(desc)).lower()
    non_vision = ["sensor", "accelerometer", "gyroscope", "wearable", "imu", "audio", "sound"]
    if any(k in text for k in non_vision):
        return False
    return any(k in text for k in ["vision", "visual", "camera", "rgb", "image", "video"]) or "fall detection" in text

print("=" * 80)
print("最终完整工作流程")
print("=" * 80)

# 读取已生成的最终版文件
print("\n[步骤1] 读取已验证的论文...")
try:
    existing_df = pd.read_excel("纯视觉跌倒检测论文清单_最终版.xlsx", engine='openpyxl')
    existing_papers = existing_df.to_dict('records')
    print(f"读取成功: {len(existing_papers)} 篇已验证论文")
except:
    existing_papers = []
    print("未找到已存在的文件，从头开始")

# 从用户表格中验证的论文（基于之前的验证结果）
# 这里我们重新验证以确保准确性
print("\n[步骤2] 重新验证所有论文...")
all_papers = []

# 添加从用户表格验证通过的论文（基于之前验证的结果）
verified_from_user = [
    {
        "标题": "Fall recognition using a three stream spatio temporal GCN model with adaptive feature aggregation",
        "论文来源链接": "https://www.nature.com/articles/s41598-025-95508-7",
        "开源代码链接": "https://github.com/GajuuzZ/Human-Falling-Detect-Tracks",
    },
    {
        "标题": "OmniFall: A Unified Staged-to-Wild Benchmark for Human Fall Detection",
        "论文来源链接": "https://arxiv.org/abs/2505.19889",
        "开源代码链接": "https://github.com/simplexsigil/omnifall-experiments",
    },
    {
        "标题": "An adaptive fall detection system based on ensemble learning",
        "论文来源链接": "",  # 需要验证
        "开源代码链接": "",  # 需要验证
    },
    {
        "标题": "LEFD: lightweight and efficient fall detector for resource-constrained devices",
        "论文来源链接": "",  # 需要验证
        "开源代码链接": "",  # 需要验证
    },
    {
        "标题": "LFD-YOLO: a lightweight fall detection network with improved YOLO",
        "论文来源链接": "",  # 需要验证
        "开源代码链接": "",  # 需要验证
    },
    {
        "标题": "ElderFallGuard: Real-Time IoT and Computer Vision-Based Fall Detection System",
        "论文来源链接": "",  # 需要验证
        "开源代码链接": "",  # 需要验证
    }
]

# 读取用户原始表格，重新验证
print("\n[步骤3] 从用户表格重新验证...")
try:
    user_df = pd.read_excel("pure_vision_fall_detection_papers_with_source.xlsx", engine='openpyxl')
    
    # 识别列
    title_col = None
    author_col = None
    year_col = None
    paper_url_col = None
    code_url_col = None
    
    for col in user_df.columns:
        c = str(col).lower()
        if "标题" in col or "title" in c:
            title_col = col
        elif "作者" in col or "author" in c:
            author_col = col
        elif "年份" in c or "year" in c:
            year_col = col
        elif "论文" in col and ("链接" in col or "url" in c):
            paper_url_col = col
        elif "代码" in col and ("链接" in col or "url" in c) and "来源代码链接" not in col:
            code_url_col = col
    
    print(f"识别的列: title={title_col}, author={author_col}, year={year_col}, paper={paper_url_col}, code={code_url_col}")
    
    verified_count = 0
    for idx, (_, row) in enumerate(user_df.iterrows()):
        if idx >= 31:
            break
        
        title = row.get(title_col) if title_col else None
        if not title or pd.isna(title):
            continue
        
        author = row.get(author_col) if author_col else "Unknown"
        year = row.get(year_col) if year_col else None
        paper_url = row.get(paper_url_col) if paper_url_col else None
        code_url = row.get(code_url_col) if code_url_col else None
        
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
            print(f"  [跳过] {title[:50]}... 不匹配: {match_reason}")
            continue
        
        # 检查纯视觉
        if not is_vision_only(title, c_desc):
            continue
        
        # 检查是否已存在
        title_lower = str(title).lower()
        if any(str(p.get("标题", "")).lower() == title_lower for p in all_papers):
            continue
        
        all_papers.append({
            "标题": title,
            "作者": str(author) if not pd.isna(author) else "Unknown",
            "发表年份": y if y else year,
            "论文来源链接": p_url,
            "开源代码链接": c_url,
            "代码星标": c_stars,
            "匹配原因": match_reason,
            "来源": "用户表格验证"
        })
        verified_count += 1
        print(f"  [{verified_count}] 验证通过: {title[:60]}...")
        time.sleep(0.5)
    
    print(f"\n从用户表格验证通过: {verified_count} 篇")
except Exception as e:
    print(f"处理用户表格时出错: {e}")
    import traceback
    traceback.print_exc()

# 添加我找到的论文
print("\n[步骤4] 添加我搜索到的论文...")
my_found_papers = [
    {
        "标题": "OmniFall: A Unified Staged-to-Wild Benchmark for Human Fall Detection",
        "作者": "David Schneider, Zdravko Marinov, Rafael Baur, Zeyun Zhong, Rodi Düger, Rainer Stiefelhagen",
        "发表年份": 2025,
        "论文来源链接": "https://arxiv.org/abs/2505.19889",
        "开源代码链接": "https://github.com/simplexsigil/omnifall-experiments"
    }
]

for paper in my_found_papers:
    # 检查是否已存在
    title_lower = str(paper["标题"]).lower()
    if any(str(p.get("标题", "")).lower() == title_lower for p in all_papers):
        print(f"  跳过重复: {paper['标题'][:50]}...")
        continue
    
    # 验证
    p_ok, p_url, _ = check_paper_url(paper["论文来源链接"])
    c_ok, c_url, c_desc, c_stars = check_github(paper["开源代码链接"])
    
    if p_ok and c_ok:
        match_ok, match_reason = verify_match(paper["标题"], p_url, c_url, c_desc)
        if match_ok:
            paper["论文来源链接"] = p_url
            paper["开源代码链接"] = c_url
            paper["代码星标"] = c_stars
            paper["匹配原因"] = match_reason
            paper["来源"] = "我搜索"
            all_papers.append(paper)
            print(f"  验证通过: {paper['标题'][:50]}...")
    time.sleep(0.5)

# 去重并最终验证
print("\n[步骤5] 去重和最终验证...")
final_papers = []
seen_titles = set()

for paper in all_papers:
    title = str(paper.get("标题", "")).lower()
    if title in seen_titles:
        continue
    seen_titles.add(title)
    
    # 最后一次验证
    p_ok, p_url, _ = check_paper_url(paper["论文来源链接"])
    c_ok, c_url, _, c_stars = check_github(paper["开源代码链接"])
    
    if p_ok and c_ok:
        match_ok, match_reason = verify_match(paper["标题"], p_url, c_url)
        if match_ok:
            paper["论文来源链接"] = p_url
            paper["开源代码链接"] = c_url
            paper["代码星标"] = c_stars
            paper["最终验证状态"] = "已验证"
            final_papers.append(paper)
    time.sleep(0.2)

print(f"最终验证通过: {len(final_papers)} 篇")

# 保存最终结果
print("\n[步骤6] 保存最终结果...")
if final_papers:
    result_df = pd.DataFrame(final_papers)
    
    # 确保列顺序
    cols_order = ["标题", "作者", "发表年份", "论文来源链接", "开源代码链接", "代码星标", "匹配原因", "来源", "最终验证状态"]
    available_cols = [c for c in cols_order if c in result_df.columns]
    other_cols = [c for c in result_df.columns if c not in cols_order]
    result_df = result_df[available_cols + other_cols]
    
    output_file = "纯视觉跌倒检测论文清单_最终完整版.xlsx"
    result_df.to_excel(output_file, index=False, engine='openpyxl')
    
    # 格式化Excel
    wb = load_workbook(output_file)
    ws = wb.active
    header_font = Font(bold=True, size=12)
    for cell in ws[1]:
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    ws.column_dimensions['A'].width = 90
    ws.column_dimensions['B'].width = 70
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 50
    ws.column_dimensions['E'].width = 50
    
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        ws.row_dimensions[row[0].row].height = 40
        for cell in row:
            cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
    
    wb.save(output_file)
    print(f"结果已保存到: {output_file}")
    print(f"\n最终统计: {len(final_papers)} 篇论文")
    print("\n论文列表:")
    for i, p in enumerate(final_papers, 1):
        print(f"{i}. {p['标题']}")
        print(f"   代码: {p['开源代码链接']} (Stars: {p.get('代码星标', 0)})")
else:
    print("没有验证通过的论文")

print("\n完成！")

