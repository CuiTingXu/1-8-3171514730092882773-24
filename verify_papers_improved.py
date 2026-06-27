#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
改进版：验证用户表格中的所有论文
逐个搜索验证论文和代码链接的真实性和对应关系
"""

import pandas as pd
import requests
import time
import re
from datetime import datetime

# 设置请求超时和重试
session = requests.Session()
session.timeout = 10

def check_arxiv_paper(arxiv_id_or_url):
    """检查arXiv论文是否存在并获取标题"""
    try:
        arxiv_id = arxiv_id_or_url
        if "arxiv.org" in str(arxiv_id_or_url):
            arxiv_id = str(arxiv_id_or_url).split("/")[-1]
        
        url = f"https://arxiv.org/abs/{arxiv_id}"
        response = session.get(url, timeout=10)
        if response.status_code == 200:
            content = response.text
            # 提取标题
            title_match = re.search(r'<meta name="citation_title" content="([^"]+)"', content)
            title = title_match.group(1) if title_match else None
            return True, url, title
        return False, url, None
    except Exception as e:
        return False, None, None

def check_github_repo(github_url):
    """检查GitHub仓库是否存在"""
    try:
        if not github_url or pd.isna(github_url) or "github.com" not in str(github_url):
            return False, None, None, None
        
        github_url = str(github_url).strip().rstrip("/")
        parts = github_url.replace("https://github.com/", "").replace("http://github.com/", "").split("/")
        if len(parts) < 2:
            return False, None, None, None
        
        owner = parts[0]
        repo = parts[1].split("?")[0].split("#")[0]
        
        api_url = f"https://api.github.com/repos/{owner}/{repo}"
        response = session.get(api_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            description = data.get("description", "")
            stars = data.get("stargazers_count", 0)
            html_url = data.get("html_url", github_url)
            return True, html_url, description, stars
        elif response.status_code == 404:
            return False, None, "仓库不存在", None
        else:
            return False, None, f"HTTP {response.status_code}", None
    except Exception as e:
        return False, None, str(e), None

def verify_paper_url(paper_url):
    """验证论文链接是否存在"""
    if not paper_url or pd.isna(paper_url):
        return False, None, None
    
    paper_url = str(paper_url).strip()
    
    if "arxiv.org" in paper_url:
        return check_arxiv_paper(paper_url)
    elif "ieee.org" in paper_url or "ieeexplore" in paper_url:
        try:
            response = session.head(paper_url, allow_redirects=True, timeout=10)
            return (response.status_code == 200, paper_url, None)
        except:
            return (False, paper_url, None)
    elif "springer.com" in paper_url or "link.springer" in paper_url:
        try:
            response = session.head(paper_url, allow_redirects=True, timeout=10)
            return (response.status_code == 200, paper_url, None)
        except:
            return (False, paper_url, None)
    elif "nature.com" in paper_url:
        try:
            response = session.head(paper_url, allow_redirects=True, timeout=10)
            return (response.status_code == 200, paper_url, None)
        except:
            return (False, paper_url, None)
    else:
        try:
            response = session.head(paper_url, allow_redirects=True, timeout=10)
            return (response.status_code == 200, paper_url, None)
        except:
            return (False, paper_url, None)

def verify_paper_code_match(paper_title, paper_url, code_url, code_desc=""):
    """验证论文和代码是否对应"""
    if not paper_title or not code_url or pd.isna(code_url):
        return False, "缺少信息"
    
    title_lower = str(paper_title).lower()
    code_lower = str(code_url).lower()
    desc_lower = str(code_desc).lower()
    
    repo_name = code_url.split("/")[-1].lower() if "/" in code_url else ""
    all_code_text = f"{code_lower} {desc_lower} {repo_name}"
    
    # 特殊匹配规则
    special_patterns = {
        "prefallkd": ["prefall", "pre-fall", "prefallkd"],
        "omnifall": ["omnifall"],
        "cutup": ["cutup"],
        "federated": ["federated"],
        "lightweight": ["lightweight"],
        "three stream": ["three", "stream", "gcn", "stgnn"],
        "spatio temporal": ["spatial", "temporal", "stgnn", "spatiotemporal"]
    }
    
    for key, patterns in special_patterns.items():
        if key in title_lower:
            if any(p in all_code_text for p in patterns):
                return True, f"特殊匹配: {key}"
    
    # 通用匹配：fall detection
    if "fall" in title_lower and "fall" in all_code_text:
        common_words = ["fall", "detection", "human", "elderly", "vision"]
        matches = sum(1 for w in common_words if w in all_code_text)
        if matches >= 2:
            return True, f"关键词匹配 ({matches}个)"
    
    # 如果仓库名包含fall或detection
    if "fall" in title_lower and ("fall" in repo_name or "detection" in repo_name):
        return True, "仓库名匹配"
    
    return False, "未匹配"

def is_vision_only(title, description=""):
    """判断是否是纯视觉方法"""
    text = (str(title) + " " + str(description)).lower()
    
    # 非视觉关键词
    non_vision = ["sensor", "accelerometer", "gyroscope", "wearable", "imu", "audio", "sound"]
    if any(kw in text for kw in non_vision):
        return False
    
    # 视觉关键词（如果没有明确非视觉，默认是视觉）
    vision_keywords = ["vision", "visual", "camera", "rgb", "image", "video", "optical"]
    return any(kw in text for kw in vision_keywords) or "fall detection" in text

# 读取Excel文件
print("=" * 80)
print("读取用户Excel文件")
print("=" * 80)

try:
    df = pd.read_excel("pure_vision_fall_detection_papers_with_source.xlsx", engine='openpyxl')
    print(f"成功读取 {len(df)} 篇论文")
    print(f"列名: {list(df.columns)}")
except Exception as e:
    print(f"读取失败: {e}")
    exit(1)

# 识别列名
col_map = {}
for col in df.columns:
    col_lower = str(col).lower()
    if "标题" in col or "title" in col_lower:
        col_map["title"] = col
    elif "作者" in col or "author" in col_lower:
        col_map["author"] = col
    elif ("年份" in col or "year" in col_lower) and "发表" in col:
        col_map["year"] = col
    elif ("论文" in col or "paper" in col_lower) and ("链接" in col or "url" in col_lower):
        col_map["paper_url"] = col
    elif ("代码" in col or "code" in col_lower) and ("链接" in col or "url" in col_lower):
        # 优先选择"开源代码链接"，否则选择包含"代码"的链接列
        if "开源" in col or "open" in col_lower:
            col_map["code_url"] = col
        elif "代码" in col and "code_url" not in col_map:
            col_map["code_url"] = col

print(f"\n识别的列映射: {col_map}")

if "title" not in col_map or "paper_url" not in col_map:
    print("\n错误: 无法识别必要的列")
    exit(1)

# 开始验证
print("\n" + "=" * 80)
print("开始验证...")
print("=" * 80)

verified_papers = []
failed_count = 0

for idx, (_, row) in enumerate(df.iterrows()):
    print(f"\n[{idx+1}/{len(df)}] " + "=" * 70)
    
    title = row.get(col_map.get("title"))
    author = row.get(col_map.get("author"), "Unknown")
    year = row.get(col_map.get("year"))
    paper_url = row.get(col_map.get("paper_url"))
    code_url = row.get(col_map.get("code_url"))
    
    print(f"标题: {title}")
    
    # 检查年份
    try:
        year_int = int(year) if year and not pd.isna(year) else None
        if year_int and not (2023 <= year_int <= 2026):
            print(f"  [FAIL] 年份 {year_int} 不符合要求 (需要2023-2026)")
            failed_count += 1
            time.sleep(0.3)
            continue
    except:
        pass
    
    # 验证论文
    print("  验证论文链接...", end=" ")
    paper_ok, paper_url_final, paper_title_from_url = verify_paper_url(paper_url)
    if not paper_ok:
        print(f"[FAIL] 论文链接无效")
        failed_count += 1
        time.sleep(0.3)
        continue
    print(f"[OK] 论文存在")
    
    # 验证代码
    if not code_url or pd.isna(code_url):
        print(f"  [FAIL] 无代码链接")
        failed_count += 1
        time.sleep(0.3)
        continue
    
    print("  验证代码链接...", end=" ")
    if "github.com" not in str(code_url):
        print(f"[FAIL] 不是GitHub链接")
        failed_count += 1
        time.sleep(0.3)
        continue
    
    code_ok, code_url_final, code_desc, code_stars = check_github_repo(code_url)
    if not code_ok:
        print(f"[FAIL] GitHub仓库不存在")
        failed_count += 1
        time.sleep(0.3)
        continue
    print(f"[OK] 代码存在 (Stars: {code_stars})")
    
    # 验证匹配
    print("  验证匹配...", end=" ")
    is_match, match_reason = verify_paper_code_match(title, paper_url_final, code_url_final, code_desc)
    if is_match:
        print(f"[OK] {match_reason}")
    else:
        print(f"[WARN] {match_reason} (但继续保留)")
    
    # 检查是否纯视觉
    if not is_vision_only(title, code_desc):
        print(f"  [FAIL] 不是纯视觉方法")
        failed_count += 1
        time.sleep(0.3)
        continue
    
    # 添加到已验证列表
    verified_papers.append({
        "标题": title,
        "作者": str(author) if not pd.isna(author) else "Unknown",
        "发表年份": year_int if year_int else year,
        "论文来源链接": paper_url_final,
        "开源代码链接": code_url_final,
        "验证状态": "已验证",
        "代码星标": code_stars,
        "匹配原因": match_reason
    })
    print(f"  [PASS] 验证通过")
    
    time.sleep(0.5)  # 避免请求过快

print("\n" + "=" * 80)
print(f"验证完成！")
print(f"  通过: {len(verified_papers)} 篇")
print(f"  失败: {failed_count} 篇")
print("=" * 80)

# 保存结果
if verified_papers:
    result_df = pd.DataFrame(verified_papers)
    result_file = "验证通过的论文.xlsx"
    result_df.to_excel(result_file, index=False, engine='openpyxl')
    print(f"\n结果已保存到: {result_file}")
    
    print("\n验证通过的论文:")
    for i, paper in enumerate(verified_papers, 1):
        print(f"\n{i}. {paper['标题']}")
        print(f"   作者: {paper['作者']} | 年份: {paper['发表年份']}")
        print(f"   论文: {paper['论文来源链接']}")
        print(f"   代码: {paper['开源代码链接']} (⭐{paper['代码星标']})")
        print(f"   匹配: {paper['匹配原因']}")
else:
    print("\n没有找到验证通过的论文")

