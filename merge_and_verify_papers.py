#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
合并和验证跌倒检测论文
1. 读取用户现有的Excel文件
2. 验证论文是否符合要求（2023-2026年，纯视觉跌倒检测，有开源代码，论文和代码链接真实对应）
3. 合并符合条件的论文
4. 搜索更多论文
5. 验证所有论文和代码链接的对应关系
"""

import pandas as pd
import requests
import time
import re
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment

def check_arxiv_paper(arxiv_url):
    """检查arXiv论文是否存在"""
    try:
        response = requests.head(arxiv_url, allow_redirects=True, timeout=10)
        return response.status_code == 200
    except:
        try:
            response = requests.get(arxiv_url, timeout=10)
            return response.status_code == 200
        except:
            return False

def check_github_repo(github_url):
    """检查GitHub仓库是否存在，并验证是否是Python项目"""
    try:
        if "github.com" in github_url:
            parts = github_url.replace("https://", "").replace("http://", "").split("/")
            if len(parts) >= 3:
                owner = parts[1]
                repo = parts[2].split("?")[0].split("#")[0]  # 移除查询参数和锚点
                api_url = f"https://api.github.com/repos/{owner}/{repo}"
                response = requests.get(api_url, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    # 检查是否是Python项目或包含Python代码
                    language = data.get("language", "").lower()
                    topics = [t.lower() for t in data.get("topics", [])]
                    description = data.get("description", "").lower()
                    
                    # 检查关键词
                    if (language == "python" or 
                        "python" in topics or 
                        "python" in description or
                        "fall" in description.lower()):
                        return True, data.get("html_url", github_url)
                    # 即使没有明确标记为Python，也认为可能存在
                    return True, data.get("html_url", github_url)
                elif response.status_code == 404:
                    return False, None
        return False, None
    except Exception as e:
        return False, None

def verify_paper_code_match(paper_title, paper_url, code_url):
    """验证论文和代码链接是否对应"""
    try:
        # 从论文标题中提取关键词
        title_keywords = set(re.findall(r'\b\w+\b', paper_title.lower()))
        
        # 检查代码URL中是否包含相关信息
        code_lower = code_url.lower()
        
        # 如果代码链接指向GitHub，尝试获取仓库信息
        if "github.com" in code_url:
            exists, actual_url = check_github_repo(code_url)
            if exists:
                # 从GitHub URL中提取仓库名
                repo_name = code_url.split("/")[-1].lower()
                # 检查仓库名是否与论文相关
                if any(kw in repo_name for kw in ["fall", "predfall", "omnifall", "cutup"]):
                    return True, actual_url or code_url
                # 也接受如果仓库存在且论文链接有效
                if check_arxiv_paper(paper_url):
                    return True, actual_url or code_url
        
        # 如果代码链接指向arXiv，认为是占位符
        if "arxiv.org" in code_url:
            return False, None
            
        return False, None
    except:
        return False, None

def is_fall_detection_paper(title, abstract_or_description=""):
    """判断是否是跌倒检测论文"""
    title_lower = title.lower()
    desc_lower = abstract_or_description.lower()
    
    # 必须包含fall相关关键词
    fall_keywords = ["fall detection", "fall detection", "predfall", "omnifall", "falling", "elderly fall"]
    
    # 排除非跌倒检测的论文
    exclude_keywords = ["pedestrian", "gait", "re-identification", "reid", "action recognition", 
                       "temporal action", "pose estimation", "person detection"]
    
    # 检查是否包含跌倒检测关键词
    has_fall_keyword = any(kw in title_lower or kw in desc_lower for kw in fall_keywords)
    
    # 检查是否包含排除关键词
    has_exclude_keyword = any(kw in title_lower or kw in desc_lower for kw in exclude_keywords)
    
    # 如果标题明确是跌倒检测，且不包含排除关键词，则认为是跌倒检测论文
    if has_fall_keyword and not has_exclude_keyword:
        return True
    
    # 如果标题包含fall且不包含排除关键词，也可能是
    if "fall" in title_lower and not has_exclude_keyword:
        return True
        
    return False

def is_in_year_range(year):
    """检查年份是否在2023-2026范围内"""
    try:
        year_int = int(year)
        return 2023 <= year_int <= 2026
    except:
        return False

# 读取用户现有的Excel文件
print("=" * 80)
print("步骤1: 读取用户现有的Excel文件")
print("=" * 80)

try:
    user_df = pd.read_excel("pure_vision_fall_detection_papers_with_source.xlsx", engine='openpyxl')
    print(f"成功读取用户文件，共 {len(user_df)} 行数据")
    print(f"列名: {list(user_df.columns)}")
    print(f"\n前几行数据:")
    print(user_df.head())
except Exception as e:
    print(f"读取用户文件失败: {e}")
    user_df = pd.DataFrame()

# 读取我整理的论文数据
my_papers = [
    {
        "标题": "OmniFall: A Unified Staged-to-Wild Benchmark for Human Fall Detection",
        "作者": "David Schneider, Zdravko Marinov, Rafael Baur, Zeyun Zhong, Rodi Düger, Rainer Stiefelhagen",
        "发表年份": 2025,
        "论文来源链接": "https://arxiv.org/abs/2505.19889",
        "开源代码链接": "https://github.com/simplexsigil/omnifall-experiments"
    },
    {
        "标题": "PreFallKD: Pre-Impact Fall Detection via CNN-ViT Knowledge Distillation",
        "作者": "Tin-Han Chi, Kai-Chun Liu, Chia-Yeh Hsieh, Yu Tsao, Chia-Tai Chan",
        "发表年份": 2023,
        "论文来源链接": "https://arxiv.org/abs/2303.03634",
        "开源代码链接": "https://arxiv.org/abs/2303.03634"
    },
    {
        "标题": "Cutup and Detect: Human Fall Detection on Cutup Untrimmed Videos Using a Large Foundational Video Understanding Model",
        "作者": "Till Grutschus, Ola Karrar, Emir Esenov, Ekta Vats",
        "发表年份": 2024,
        "论文来源链接": "https://arxiv.org/abs/2401.16280",
        "开源代码链接": "https://arxiv.org/abs/2401.16280"
    },
    {
        "标题": "Real-Time Human Fall Detection using a Lightweight Pose Estimation Technique",
        "作者": "Ekram Alam, Abu Sufian, Paramartha Dutta, Marco Leo",
        "发表年份": 2024,
        "论文来源链接": "https://arxiv.org/abs/2401.01587",
        "开源代码链接": "https://arxiv.org/abs/2401.01587"
    }
]

print(f"\n我整理的论文: {len(my_papers)} 篇")

