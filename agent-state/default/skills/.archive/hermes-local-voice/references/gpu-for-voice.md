# 第二張 GPU 分流語音的評估結論（2026-11 查證）

分流架構本身很簡單：語音模型釘在第二張裝置（CUDA_VISIBLE_DEVICES／SYCL device）跑 sidecar，Hermes 走 command provider 接 localhost，主卡留給 Strata。瓶頸全在**平台時效**：

| 卡 | 結論 | 理由 |
|---|---|---|
| GTX 1070 8GB (Pascal) | ❌ 不買 | R580 是最後 driver 分支；CUDA 13 移除 Pascal；PyTorch ≥2.8 預設 build 已剔除；無 bf16、fp16 1/64 速 → 新 TTS 跑不動 |
| V100 16GB (Volta) | ⚠️ 過渡 | 今天 CUDA 12.x 全跑得動（fp16 快、HBM2 900GB/s），但 CUDA 13 同移除 Volta、R580 安更至 ~2028；要釘死舊 torch；無 bf16/flash-attn |
| Intel Arc Pro B50 16GB / B60 24GB | ✅ 首選 | 新平台正向支援；B50 70W 半高免外接供電、16GB 放得下最大 TTS；OpenVINO/IPEX 跑 whisper/TTS 有路；Strata 有實驗性 Arc SYCL 引擎可當 LLM 溢出；代價=軟體棧 DIY、WSL 要裝 Intel WSL GPU driver |

判斷順序（省錢優先）：
1. 只做 STT → CPU int8 就夠（本機 Breeze ASR 現況），不用買卡。
2. 要跑高擬真 TTS（Breeze TTS 2 級、VRAM 7.7~14.4GB）→ 才需要第二張卡 → Arc B50。
3. 二手舊 N 卡（Maxwell/Pascal/Volta）為軟性淘汰貨，2027 起軟體牆。
