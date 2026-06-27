#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证论文和代码链接，并搜索更多跌倒检测论文
"""

import requests
import time
import json

def check_arxiv_paper(arxiv_id):
    """检查arXiv论文是否存在"""
    url = f"https://arxiv.org/abs/{arxiv_id}"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except:
        return False

def check_github_repo(repo_url):
    """检查GitHub仓库是否存在"""
    try:
        # 转换GitHub URL为API URL
        if "github.com" in repo_url:
            parts = repo_url.replace("https://", "").replace("http://", "").split("/")
            if len(parts) >= 3:
                owner = parts[1]
                repo = parts[2]
                api_url = f"https://api.github.com/repos/{owner}/{repo}"
                response = requests.get(api_url, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    # 检查是否是Python项目
                    if data.get("language") == "Python" or "python" in str(data.get("topics", [])).lower():
                        return True, data.get("html_url")
                elif response.status_code == 404:
                    # 可能仓库不存在或私有
                    return False, None
        return False, None
    except Exception as e:
        print(f"  错误: {str(e)}")
        return False, None

# 待验证的论文
papers_to_verify = [
    {
        "title": "PreFallKD: Pre-Impact Fall Detection via CNN-ViT Knowledge Distillation",
        "authors": "Tin-Han Chi, Kai-Chun Liu, Chia-Yeh Hsieh, Yu Tsao, Chia-Tai Chan",
        "year": 2023,
        "arxiv_id": "2303.03634",
        "github_urls": [
            "https://github.com/Tinhan96/PreFallKD",
            "https://github.com/TinHanChi/PreFallKD",
            "https://github.com/ChiTin-Han/PreFallKD",
            "https://github.com/chi-tin-han/PreFallKD",
            "https://github.com/chi-th/PreFallKD"
        ]
    },
    {
        "title": "Cutup and Detect: Human Fall Detection on Cutup Untrimmed Videos Using a Large Foundational Video Understanding Model",
        "authors": "Till Grutschus, Ola Karrar, Emir Esenov, Ekta Vats",
        "year": 2024,
        "arxiv_id": "2401.16280",
        "github_urls": [
            "https://github.com/tillgrutschus/Cutup-and-Detect",
            "https://github.com/Grutschus/Cutup-and-Detect"
        ]
    },
    {
        "title": "Real-Time Human Fall Detection using a Lightweight Pose Estimation Technique",
        "authors": "Ekram Alam, Abu Sufian, Paramartha Dutta, Marco Leo",
        "year": 2024,
        "arxiv_id": "2401.01587",
        "github_urls": [
            "https://github.com/ekramalam/movenet_fall_detection"
        ]
    },
    {
        "title": "OmniFall: A Unified Staged-to-Wild Benchmark for Human Fall Detection",
        "authors": "David Schneider, Zdravko Marinov, Rafael Baur, Zeyun Zhong, Rodi Düger, Rainer Stiefelhagen",
        "year": 2025,
        "arxiv_id": "2505.19889",
        "github_urls": [
            "https://github.com/simplexsigil/omnifall-experiments"
        ]
    }
]

print("=" * 80)
print("正在验证论文和代码链接...")
print("=" * 80)

validated_papers = []

for paper in papers_to_verify:
    print(f"\n论文: {paper['title']}")
    print(f"  年份: {paper['year']}")
    print(f"  作者: {paper['authors']}")
    
    # 验证arXiv论文
    arxiv_url = f"https://arxiv.org/abs/{paper['arxiv_id']}"
    arxiv_valid = check_arxiv_paper(paper['arxiv_id'])
    status_paper = "OK" if arxiv_valid else "FAIL"
    print(f"  论文链接: {arxiv_url} - {status_paper}")
    
    # 验证GitHub代码
    valid_code_url = None
    for github_url in paper['github_urls']:
        exists, actual_url = check_github_repo(github_url)
        if exists:
            print(f"  代码链接: {github_url} - OK (Python项目)")
            if valid_code_url is None:
                valid_code_url = actual_url or github_url
        else:
            print(f"  代码链接: {github_url} - FAIL")
        time.sleep(0.5)  # 避免请求过快
    
    if arxiv_valid and valid_code_url:
        validated_papers.append({
            "标题": paper['title'],
            "作者": paper['authors'],
            "发表年份": paper['year'],
            "论文来源链接": arxiv_url,
            "开源代码链接": valid_code_url
        })
        print(f"  验证结果: PASSED")
    else:
        print(f"  验证结果: FAILED")
    
    time.sleep(1)  # 避免请求过快

print("\n" + "=" * 80)
print(f"验证结果: {len(validated_papers)}/{len(papers_to_verify)} 篇论文验证通过")
print("=" * 80)

if validated_papers:
    print("\n已验证的论文列表:")
    for i, paper in enumerate(validated_papers, 1):
        print(f"\n{i}. {paper['标题']}")
        print(f"   代码: {paper['开源代码链接']}")

