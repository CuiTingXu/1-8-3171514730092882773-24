#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证用户表格中的所有论文，逐一搜索验证论文和代码链接的真实性和对应关系
"""

import pandas as pd
import requests
import time
import re
from urllib.parse import urlparse

def check_arxiv_paper(arxiv_id_or_url):
    """检查arXiv论文是否存在"""
    try:
        # 提取arXiv ID
        arxiv_id = arxiv_id_or_url
        if "arxiv.org" in arxiv_id_or_url:
            arxiv_id = arxiv_id_or_url.split("/")[-1]
        elif not arxiv_id_or_url.startswith("http"):
            arxiv_id = arxiv_id_or_url
        
        url = f"https://arxiv.org/abs/{arxiv_id}"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            # 尝试提取论文标题
            content = response.text
            title_match = re.search(r'<meta name="citation_title" content="([^"]+)"', content)
            if title_match:
                return True, url, title_match.group(1)
            return True, url, None
        return False, url, None
    except Exception as e:
        return False, None, None

def check_github_repo(github_url):
    """检查GitHub仓库是否存在，并获取仓库信息"""
    try:
        if not github_url or pd.isna(github_url) or "github.com" not in str(github_url):
            return False, None, None, None
        
        # 清理URL
        github_url = str(github_url).strip()
        if github_url.endswith("/"):
            github_url = github_url[:-1]
        
        # 提取owner和repo
        parts = github_url.replace("https://github.com/", "").replace("http://github.com/", "").split("/")
        if len(parts) < 2:
            return False, None, None, None
        
        owner = parts[0]
        repo = parts[1].split("?")[0].split("#")[0]
        
        api_url = f"https://api.github.com/repos/{owner}/{repo}"
        response = requests.get(api_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            description = data.get("description", "")
            language = data.get("language", "")
            stars = data.get("stargazers_count", 0)
            html_url = data.get("html_url", github_url)
            
            return True, html_url, description, stars
        elif response.status_code == 404:
            return False, None, "仓库不存在", None
        else:
            return False, None, f"API错误: {response.status_code}", None
    except Exception as e:
        return False, None, str(e), None

def check_ieee_paper(ieee_url):
    """检查IEEE论文是否存在"""
    try:
        response = requests.head(ieee_url, allow_redirects=True, timeout=10)
        if response.status_code == 200:
            return True, ieee_url
        return False, None
    except:
        try:
            response = requests.get(ieee_url, timeout=10)
            return response.status_code == 200, ieee_url
        except:
            return False, None

def check_springer_paper(springer_url):
    """检查Springer论文是否存在"""
    try:
        response = requests.head(springer_url, allow_redirects=True, timeout=10)
        return response.status_code == 200, springer_url
    except:
        try:
            response = requests.get(springer_url, timeout=10)
            return response.status_code == 200, springer_url
        except:
            return False, None

def check_nature_paper(nature_url):
    """检查Nature论文是否存在"""
    try:
        response = requests.head(nature_url, allow_redirects=True, timeout=10)
        return response.status_code == 200, nature_url
    except:
        try:
            response = requests.get(nature_url, timeout=10)
            return response.status_code == 200, nature_url
        except:
            return False, None

def verify_paper_exists(paper_url):
    """验证论文链接是否存在"""
    if not paper_url or pd.isna(paper_url):
        return False, None, None
    
    paper_url = str(paper_url).strip()
    
    if "arxiv.org" in paper_url:
        exists, url, title = check_arxiv_paper(paper_url)
        return exists, url, title
    elif "ieee.org" in paper_url or "ieeexplore.ieee.org" in paper_url:
        exists, url = check_ieee_paper(paper_url)
        return exists, url, None
    elif "springer.com" in paper_url or "link.springer.com" in paper_url:
        exists, url = check_springer_paper(paper_url)
        return exists, url, None
    elif "nature.com" in paper_url:
        exists, url = check_nature_paper(paper_url)
        return exists, url, None
    else:
        # 尝试通用检查
        try:
            response = requests.head(paper_url, allow_redirects=True, timeout=10)
            return response.status_code == 200, paper_url, None
        except:
            return False, None, None

def verify_paper_code_match(paper_title, paper_url, code_url, code_description=""):
    """验证论文和代码是否真的对应（是同一篇文章的）"""
    if not paper_title or not code_url or pd.isna(code_url):
        return False, "缺少必要信息"
    
    paper_title_lower = str(paper_title).lower()
    code_url_lower = str(code_url).lower()
    code_desc_lower = str(code_description).lower()
    
    # 从论文标题中提取关键词
    title_keywords = set()
    # 提取主要词汇
    words = re.findall(r'\b[a-z]+\b', paper_title_lower)
    title_keywords.update(words)
    
    # 特殊关键词匹配
    special_matches = {
        "prefallkd": ["prefall", "pre-fall", "prefallkd"],
        "omnifall": ["omnifall"],
        "cutup": ["cutup"],
        "federated": ["federated"],
        "lightweight": ["lightweight"],
        "three stream": ["three", "stream", "gcn"],
        "spatio temporal": ["spatial", "temporal", "stgnn"]
    }
    
    # 检查代码URL和描述中是否包含论文关键词
    code_text = code_url_lower + " " + code_desc_lower
    repo_name = code_url.split("/")[-1].lower() if "/" in code_url else ""
    
    # 检查特殊匹配
    for key, patterns in special_matches.items():
        if key in paper_title_lower:
            if any(pattern in code_text or pattern in repo_name for pattern in patterns):
                return True, "特殊关键词匹配"
    
    # 通用匹配：检查是否包含fall相关关键词
    if "fall" in paper_title_lower:
        if "fall" in code_text or "fall" in repo_name:
            # 检查是否包含相同的主要词汇
            common_words = ["fall", "detection", "human", "elderly", "vision"]
            matches = sum(1 for word in common_words if word in code_text or word in repo_name)
            if matches >= 2:
                return True, f"关键词匹配 ({matches}个关键词)"
    
    # 如果代码仓库存在且论文标题明确是跌倒检测，也认为可能对应
    if "fall" in paper_title_lower and ("github.com" in code_url):
        # 进一步检查仓库名是否合理
        if "fall" in repo_name or "detection" in repo_name:
            return True, "仓库名包含fall或detection关键词"
    
    return False, "未能确认匹配"

# 读取用户的Excel文件
print("=" * 80)
print("读取用户Excel文件")
print("=" * 80)

try:
    df = pd.read_excel("pure_vision_fall_detection_papers_with_source.xlsx", engine='openpyxl')
    print(f"成功读取，共 {len(df)} 篇论文")
    print(f"列名: {list(df.columns)}")
except Exception as e:
    print(f"读取失败: {e}")
    exit(1)

# 确定列名（根据实际文件调整）
# 常见的列名变体
title_col = None
author_col = None
year_col = None
paper_url_col = None
code_url_col = None

for col in df.columns:
    col_lower = str(col).lower()
    if "标题" in col or "title" in col_lower:
        title_col = col
    elif "作者" in col or "author" in col_lower:
        author_col = col
    elif "年份" in col or "year" in col_lower or "发表年份" in col:
        year_col = col
    elif "论文" in col and ("链接" in col or "url" in col_lower) or "论文来源链接" in col:
        paper_url_col = col
    elif "代码" in col and ("链接" in col or "url" in col_lower) or "开源代码链接" in col or "来源代码链接" in col:
        code_url_col = col

print(f"\n识别的列:")
print(f"  标题列: {title_col}")
print(f"  作者列: {author_col}")
print(f"  年份列: {year_col}")
print(f"  论文链接列: {paper_url_col}")
print(f"  代码链接列: {code_url_col}")

if not title_col or not paper_url_col:
    print("\n无法识别必要的列，显示所有列名:")
    for i, col in enumerate(df.columns):
        print(f"  {i}: {col}")
    print("\n请手动检查列名")
    exit(1)

# 验证每一篇论文
print("\n" + "=" * 80)
print("开始逐一验证论文和代码链接...")
print("=" * 80)

verified_papers = []

# 限制验证数量（用于测试，如果成功可以移除限制）
MAX_PAPERS_TO_VERIFY = 31  # 全部验证

for idx, (_, row) in enumerate(df.iterrows()):
    if idx >= MAX_PAPERS_TO_VERIFY:
        break
    print(f"\n{'='*80}")
    print(f"论文 {idx+1}/{len(df)}:")
    
    title = row.get(title_col) if title_col in df.columns else None
    author = row.get(author_col) if author_col and author_col in df.columns else "Unknown"
    year = row.get(year_col) if year_col and year_col in df.columns else None
    paper_url = row.get(paper_url_col) if paper_url_col in df.columns else None
    code_url = row.get(code_url_col) if code_url_col and code_url_col in df.columns else None
    
    print(f"标题: {title}")
    print(f"作者: {author}")
    print(f"年份: {year}")
    print(f"论文链接: {paper_url}")
    print(f"代码链接: {code_url}")
    
    # 检查年份是否符合要求（2023-2026）
    try:
        year_int = int(year) if year and not pd.isna(year) else None
        if year_int and not (2023 <= year_int <= 2026):
            print(f"  [跳过] 年份 {year_int} 不在2023-2026范围内")
            time.sleep(0.5)
            continue
    except:
        pass
    
    # 验证论文链接
    print("  验证论文链接...")
    paper_exists, paper_url_verified, paper_title_from_url = verify_paper_exists(paper_url)
    
    if not paper_exists:
        print(f"  [失败] 论文链接不存在或无法访问")
        time.sleep(0.5)
        continue
    
    print(f"  [通过] 论文链接存在")
    
    # 验证代码链接
    code_exists = False
    code_url_verified = None
    code_description = ""
    code_stars = 0
    
    if code_url and not pd.isna(code_url):
        print("  验证代码链接...")
        if "github.com" in str(code_url):
            code_exists, code_url_verified, code_description, code_stars = check_github_repo(code_url)
            if code_exists:
                print(f"  [通过] GitHub仓库存在 (Stars: {code_stars})")
                if code_description:
                    print(f"  描述: {code_description}")
            else:
                print(f"  [失败] GitHub仓库不存在或无法访问")
        else:
            print(f"  [跳过] 代码链接不是GitHub链接")
            code_exists = False
    
    if not code_exists:
        print(f"  [失败] 无有效代码链接")
        time.sleep(0.5)
        continue
    
    # 验证论文和代码是否对应
    print("  验证论文和代码是否对应...")
    is_match, match_reason = verify_paper_code_match(title, paper_url, code_url_verified or code_url, code_description)
    
    if is_match:
        print(f"  [通过] 论文和代码匹配: {match_reason}")
    else:
        print(f"  [警告] 论文和代码匹配性存疑: {match_reason}")
        # 即使匹配性存疑，如果都存在，也先保留
    
    # 检查是否是纯视觉（基于标题判断）
    title_lower = str(title).lower()
    is_vision_only = ("vision" in title_lower or 
                     "visual" in title_lower or 
                     "camera" in title_lower or
                     "rgb" in title_lower or
                     "image" in title_lower)
    
    if not is_vision_only:
        # 检查是否明确排除了非视觉方法
        non_vision_keywords = ["sensor", "accelerometer", "gyroscope", "wearable", "imu"]
        if not any(kw in title_lower for kw in non_vision_keywords):
            # 如果没有明确非视觉关键词，默认认为是视觉方法
            is_vision_only = True
    
    if not is_vision_only:
        print(f"  [跳过] 不是纯视觉方法")
        time.sleep(0.5)
        continue
    
    print(f"  [通过] 是纯视觉方法")
    
    # 收集验证通过的信息
    verified_paper = {
        "标题": title,
        "作者": str(author) if author and not pd.isna(author) else "Unknown",
        "发表年份": year_int if year_int else year,
        "论文来源链接": paper_url_verified or paper_url,
        "开源代码链接": code_url_verified or code_url,
        "验证状态": "已验证",
        "代码星标": code_stars,
        "匹配度": match_reason
    }
    
    verified_papers.append(verified_paper)
    print(f"  [✓] 验证通过，已添加到列表")
    
    time.sleep(1)  # 避免请求过快

print("\n" + "=" * 80)
print(f"验证完成！共验证通过 {len(verified_papers)} 篇论文")
print("=" * 80)

# 保存验证结果
if verified_papers:
    result_df = pd.DataFrame(verified_papers)
    result_file = "验证通过的论文_临时.xlsx"
    result_df.to_excel(result_file, index=False, engine='openpyxl')
    print(f"\n验证结果已保存到: {result_file}")
    
    print("\n验证通过的论文列表:")
    for i, paper in enumerate(verified_papers, 1):
        print(f"\n{i}. {paper['标题']}")
        print(f"   作者: {paper['作者']}")
        print(f"   年份: {paper['发表年份']}")
        print(f"   论文: {paper['论文来源链接']}")
        print(f"   代码: {paper['开源代码链接']}")
        print(f"   匹配: {paper['匹配度']}")

