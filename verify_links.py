#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证论文和代码链接的真实性
"""

import requests
import time

def check_url_exists(url):
    """检查URL是否存在"""
    try:
        response = requests.head(url, allow_redirects=True, timeout=10)
        return response.status_code == 200
    except:
        try:
            response = requests.get(url, timeout=10)
            return response.status_code == 200
        except:
            return False

# 待验证的论文链接
papers_to_verify = [
    {
        "title": "PreFallKD: Pre-Impact Fall Detection via CNN-ViT Knowledge Distillation",
        "paper_url": "https://arxiv.org/abs/2303.03634",
        "code_urls": [
            "https://github.com/Tinhan96/PreFallKD",
            "https://github.com/TinHanChi/PreFallKD",
            "https://github.com/ChiTin-Han/PreFallKD",
            "https://github.com/chi-th/PreFallKD"
        ]
    },
    {
        "title": "Cutup and Detect: Human Fall Detection on Cutup Untrimmed Videos Using a Large Foundational Video Understanding Model",
        "paper_url": "https://arxiv.org/abs/2401.16280",
        "code_urls": [
            "https://github.com/tillgrutschus/Cutup-and-Detect",
            "https://github.com/Grutschus/Cutup-and-Detect"
        ]
    },
    {
        "title": "Real-Time Human Fall Detection using a Lightweight Pose Estimation Technique",
        "paper_url": "https://arxiv.org/abs/2401.01587",
        "code_urls": [
            "https://github.com/ekramalam/movenet_fall_detection"
        ]
    },
    {
        "title": "OmniFall: A Unified Staged-to-Wild Benchmark for Human Fall Detection",
        "paper_url": "https://arxiv.org/abs/2505.19889",
        "code_urls": [
            "https://github.com/simplexsigil/omnifall-experiments"
        ]
    }
]

print("正在验证链接...\n")
for paper in papers_to_verify:
    print(f"论文: {paper['title']}")
    print(f"  论文链接: {paper['paper_url']}")
    paper_exists = check_url_exists(paper['paper_url'])
    print(f"  论文链接状态: {'✓ 存在' if paper_exists else '✗ 不存在'}")
    
    valid_code_url = None
    for code_url in paper['code_urls']:
        code_exists = check_url_exists(code_url)
        print(f"  代码链接: {code_url} - {'✓ 存在' if code_exists else '✗ 不存在'}")
        if code_exists and valid_code_url is None:
            valid_code_url = code_url
        time.sleep(0.5)  # 避免请求过快
    
    print()

