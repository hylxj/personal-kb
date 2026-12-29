---
title: Chrome / Edge 本地 PDF 预览崩溃（Adobe Acrobat 扩展劫持）修复
category: 03-personal
tags: [Chrome, Edge, PDF, Adobe Acrobat, 浏览器排障]
summary: 解决 Chrome / Edge 打开本地大体积 PDF 文件时因 Adobe Acrobat 浏览器扩展劫持导致的灰底哭脸崩溃问题。
updated: 2026-12-29
sources: [8fcf5b16-7d0d-4995-86e4-8b1e1096cd84]
---

## 现象与根因

- **现象**：地址栏左侧显示 `Adobe Acrobat：PDF 编辑、转化、签名工具`，打开本地 `D:/...pdf`（尤其是 20MB+ 大图画册）时显示灰底哭脸图标。
- **根因**：Adobe Acrobat 浏览器扩展劫持了浏览器原生 PDF 阅读器，缺少「允许访问文件网址」权限或在渲染本地大文件时进程崩溃。

## 解决方法

- **推荐**：地址栏打开 `chrome://extensions/`（或 `edge://extensions/`），**关闭或移除 `Adobe Acrobat` 扩展**，刷新页面即可由浏览器原生阅读器秒开。
- **备选**（必须保留扩展时）：点进扩展「详细信息」→ 打开 **「允许访问文件网址」**。
