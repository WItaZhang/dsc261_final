# JudgeBench 实验（DeepSeek judge）

设计：3 种 prompt（direct / reasoning_first / concise）× 2 种顺序（orig / swap）× 620 对
= 3,720 次调用；另外每种 prompt 的原始顺序再跑一遍（1,860 次）作为 rerun 噪声基线。共 5,580 次。

```bash
pip install openai numpy pandas
export DEEPSEEK_API_KEY=sk-...

python run_judge.py --limit 20     # 先小规模试跑（120 次调用，约几分钱）
python analyze.py results/deepseek-flash

python run_judge.py                # 全量；中断后重跑同一命令会自动续跑
python analyze.py results/deepseek-flash
```

换模型：`--model deepseek-v4-pro`。不需要 key 的离线自测：`python run_judge.py --mock && python test_pipeline.py`。

## 文件

| 文件 | 作用 |
|---|---|
| `common.py` | 数据加载、三个 prompt 的原文、verdict 解析 |
| `run_judge.py` | 调 API，原始输出逐条写入 `results/<tag>/judgments.jsonl`，配置和 prompt 存 `config.json` |
| `analyze.py` | 生成 `summary.md` 和 4 张 CSV 表 |
| `estimate_cost.py` / `pricing.py` | 开销预估；价格表 |
| `data/` | JudgeBench 官方 repo 的 620 对（GPT-4o 350 + Claude 270） |

## 输出的表

1. **Accuracy**（RQ1）：按 prompt × 领域（knowledge / reasoning / mathematics / coding）和 response model；含 JudgeBench 式的"两种顺序都对"严格分数。
2. **Position**：选第一个位置的比例（无偏应为 50%）、交换后结论是否一致。
3. **Prompt sensitivity**：两两 prompt 的配对准确率差、verdict 一致率。
4. **Noise floor**：交换顺序 / 换 prompt 引起的 verdict 变化率，减去同一请求重跑的变化率。

所有区间为 95% bootstrap CI，按 question 聚类重采样（同一道题可能同时对应 GPT-4o 和 Claude 两对）。

## 默认设置

- thinking 关闭：DeepSeek 默认开启 thinking，开着的话 direct prompt 实际上也在推理，direct vs. reasoning-first 的对比就失效了。
- temperature 0。
- 解析不出 verdict 的记为错误、记为不一致，数量在 summary 第 5 节单独报告。
