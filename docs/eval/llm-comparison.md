# LLM Comparison (DeepSeek vs Qwen-Max)

Generated: 2026-06-06T12:25:30.845415+00:00

## Retrieval baseline (provider-agnostic)
- Cross-lingual recall@25: **100.0%** (20/20)

## Provider metrics

| Provider | Cases | Answered | Avg citations | Avg figures |
|----------|-------|----------|---------------|-------------|
| DeepSeek-V3 | 10 | 10 | 2.2 | 1.2 |
| Qwen-Max | 10 | 6 | 1.5 | 1.2 |

## Sample answers

### DeepSeek-V3
- **xr-01**: Transformer 的核心结构是仅基于注意力机制的编码器-解码器架构，完全摒弃了循环和卷积。编码器和解码器均由堆叠的自注意力层和前馈全连接层组成，如图1所示。该模型通过多头注意力机制来捕获全局依赖关系，并支持高度并行化训练。…
- **xr-02**: 多头自注意力（Multi-Head Attention）通过并行使用多个注意力头（heads）来计算。具体地，论文中使用 h=8 个并行注意力层（头），每个头的维度为 d_k = d_v = d_model / h = 64。每个头独立计算注意力，然后将所有头的输出拼接并线性投影得到最终结果。多头机制允许模型在不同位置联合关注来自不同表示子空间的信息，弥补了单头注意力因平均而抑制不同位置信息的缺点…
- **xr-03**: 位置编码采用正弦和余弦函数，具体公式为：PE(pos, 2i) = sin(pos / 10000^(2i/d_model)) 和 PE(pos, 2i+1) = cos(pos / 10000^(2i/d_model))，其中 pos 是位置，i 是维度。这种编码方式使得模型能够利用序列的顺序信息，并且对于任意固定偏移 k，PE(pos+k) 可以表示为 PE(pos) 的线性函数，便于模型学习…

### Qwen-Max
- **xr-02**: 在本研究中，使用了8个并行的注意力层（或称为头）。对于每个头，使用的dk=dv=dmodel/h=64。由于每个头的维度减少，总的计算成本与全维度的单头注意力相似。…
- **xr-03**: 位置编码采用了一种基于正弦和余弦函数的方法。具体来说，每个位置编码的维度对应一个正弦波，这些正弦波的波长形成了从2π到10000·2π的几何级数。选择这种函数的原因是假设它可以让模型更容易地学习相对位置上的注意力机制。…

## Qualitative notes (fill manually)
- Grounding quality: …
- Citation accuracy: …
- **Recommendation**: …