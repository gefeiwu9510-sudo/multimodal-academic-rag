# MultiModeRAG 技术手册

## 文档一览

| 文件 | 说明 |
|------|------|
| `MultiModeRAG-Technical-Documentation.html` / `.pdf` | 技术文档：架构、流程图、数据模型、API、评测、核心概念解析 |
| `handbook-styles.css` | 排版样式 |

## 内容概要

1. 项目概述与评测基线（2026-06-06）
2. 技术栈与混合开发架构
3. 端到端流程图（上传 → 索引 → 检索 → 生成 → 高亮）
4. 各步骤输入/输出与技术细节
5. 数据模型、API、配置
6. 评测体系与 CLIP ablation
7. 核心概念深度解析（RAG、SiliconFlow、bge-m3、Qdrant、CLIP Ablation、解析器、Grounded 生成、RAGAS）

## 导出 PDF

```powershell
C:\Python314\python.exe scripts\export_handbook_pdf.py
```

若脚本失败，用浏览器打开 HTML → 打印 → 另存为 PDF。
