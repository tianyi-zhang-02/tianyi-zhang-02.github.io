---
title: Notes from a closed study: rollout mismatch in a small hybrid model
date: 2026-12-08
---

# Notes from a closed study: rollout mismatch in a small hybrid model

*One model, one task, one seed. Parts of this are already published, and those parts are marked.*

In RL for language models, the rollouts come from an inference engine and the gradients come from a trainer. The two compute slightly different token probabilities. Call the engine's distribution q and the trainer's p, and measure the gap as D: the mean over response tokens of the full-vocabulary KL(q‖p), in nats per token. Uncorrected training treats q's samples as if they came from p.

Hybrid models such as Qwen3.5 have a source of mismatch that plain full-attention models do not. Their Gated DeltaNet (GDN) layers keep a recurrent state, and an engine can save time by rebuilding that state approximately instead of recomputing it over the whole prompt. Tail-Replay ([2608.30310](https://arxiv.org/abs/2608.30310)), a published prefix-caching method, does this: on a cache hit it keeps the exact attention KV cache and rebuilds the GDN states by replaying a short, recent suffix of the cached prompt. I wanted to know whether this kind of mismatch hurts RL differently from the spread-out perturbations that published tolerance studies use. I did not get an answer to that question. This post is about what I found instead, and why I stopped.

## Setup

Qwen3.5-0.8B-Base on GSM8K, GRPO with no mismatch correction, 200 steps, on one RTX 4090. The three arms that ran start from the same weights:

- **(a) exact:** the engine computes what the trainer computes.
- **(b) tail replay:** my emulation of Tail-Replay in HF Transformers, not the paper's code. For each group, the GDN states at the end of the prompt are rebuilt by running only the last 10% of the prompt from a zero state; the paper's replay budget is 5–10%. The attention KV cache stays exact.
- **(f) weight offset:** the engine adds a fixed random offset to the weights, the perturbation used in [2611.11450](https://arxiv.org/abs/2611.11450). That paper keeps the offset's size fixed. Here the size was adjusted during training, so that (f)'s mismatch tracked what tail replay gives on (f)'s current weights.

(b) and (f) both start at D ≈ 0.035. The plan was 15 runs: these three arms and two with random noise on the prompt state, three seeds each. On seed 0, (f)'s matching held through step 180. At step 190 the tail-replay error on (f)'s weights jumped about elevenfold, and the offset, which could change by at most 1.4× per check, could not follow. That failed a pre-registered check and left only outcomes that could not answer the main question, so I stopped after three runs.

## Both mismatched runs broke the model

Accuracy is mean@4 on the 1,319 GSM8K test problems. The last row was measured after the runs stopped, as an extra check; (f) was scored at its final offset size.

| | (a) exact | (b) tail replay | (f) weight offset |
|---|---|---|---|
| Step 0 | 0.175 | 0.175 | 0.175 |
| Step 200, exact model | 0.560 | 0.0002 | 0.000 |
| Step 200, through its own engine | – | 0.0011 | 0.192 |

(b)'s training reward rose from 0.27 to 0.75 by step 30, then fell to 0 by step 100. Its mismatch on the training batch grew from the first step: D was 0.035 at step 0, 0.098 at step 30, 0.39 at step 70 and 3.9 at step 90. The run met the collapse rule at step 93. For (f), the tail-replay error on its weights stayed near its start for about 130 steps and then grew, and the offset was scaled up to follow it. (f)'s exact model rose to 0.550 by step 50 and then fell: 0.472 at step 100 and 0.379 at step 150, on a 500-problem subset.

That the mismatch grows during uncorrected training is reported in several places, including the FP16 paper ([2510.26788](https://arxiv.org/abs/2510.26788)) and GRACE ([2612.02058](https://arxiv.org/abs/2612.02058)). That the growth is a feedback loop is proved under assumptions in Ring-1T ([2510.18855](https://arxiv.org/abs/2510.18855)), argued in Score Centering ([2609.20807](https://arxiv.org/abs/2609.20807)) and measured in GRACE. Corrections that stop it are published too. What I spent the rest of the time on was narrower. In a hybrid model, what in the weights changes when tail-replay mismatch grows?

## The reuse I could run added no mismatch

First, a side result that may be useful to anyone running RL engines. One GitHub report ([vLLM #64584](https://github.com/vllm-project/vllm/issues/64584)) found that an approximate-reuse feature on DeepSeek-V4.1 raised the number of tokens above 1 nat 3.7× while the mean barely moved. I looked for anything similar in the features I could run: Qwen3.5-0.8B-Base in bf16 on vLLM 0.34.0 and SGLang 0.5.23, with prefix caching on and off, and with MTP (multi-token prediction, a form of speculative decoding) on vLLM. This was at the initial weights, not during training. Each run scored 512 problems × 8 samples, about 460k tokens, and each condition ran twice. The measure here is |log q − log p| on each sampled token.

- In every run, the mean was 0.0138–0.0143. None of about 5.5M tokens was above 1 nat. For comparison, tail replay put 1.5% of the probe's tokens above 1 nat at step 0.
- vLLM's prefix cache cut the time for one batch of 4,096 samples from 179 s to 87–90 s. It changed the engine's own log-probs by about as much as the engine–trainer gap, but it did not change the gap. MTP made the batch slower.

FP8, which is not reuse, raised the mean about 4.6× on either engine, to 0.064–0.065. Its tail was only 1.4–1.8× heavier than bf16's shape scaled to that mean, and none of its tokens above 1 nat was the first response token.

So, at least here, prefix caching and MTP left the engine–trainer mismatch where it was. Arm (b)'s mismatch comes from approximate reuse, which none of these features does.

## Where the growth sits

To follow the growth I used a fixed probe: the same 32 problems × 8 samples, scored through tail replay on each run's current weights, every 10 steps. Published growth curves read the mismatch on each step's training batch, so the problems change from step to step. The probe keeps them fixed. Run on a clean model as well, it tells training on mismatched rollouts apart from learning in general.

On (a)'s final weights the probe gave 0.020, against 0.036 at the start, while the policy's entropy on the probe fell from 1.17 to 0.32–0.33. Clean training sharpened the policy and lowered the replay error. GRACE attributes the growth to the trainer sharpening; here, sharpening alone did not grow it. This is one checkpoint of one seed, and (a)'s earlier steps were not measured.

The probe's samples still change as the weights change. So I split the change in the probe's ln D into three parts, which add up exactly:

- **text:** the engine's samples move to text where replay does worse;
- **state:** the rebuild loses more of the state;
- **sensitivity:** the same state loss costs more KL.

The state part is read through E, the squared error of the rebuilt GDN states at the end of the prompt, summed over layers and heads. In a GDN layer, each token scales a head's state by a decay α between 0 and 1, and its delta-rule update cannot enlarge what is left. So the part of the earlier state that survives the replay window is at most the product of α over the window times its size. (The rebuild also restarts a short convolution from zeros, which adds a second error term.) E therefore sits in the slow heads, whose window carry Σ log α is close to 0. It rises when their memory lengthens or when the state entering the window grows.

Clean training and tail-replay training moved the same heads in opposite directions, though over different spans:

| | E at the start | E later | Carry of one slow head (layer 4, head 5) |
|---|---|---|---|
| (a) exact, at step 200 | 909 | 217 | −0.28 → −1.76 |
| (b) tail replay, re-run, at step 30 | 909 | 1,731 | −0.28 → −0.09 |

For (a), a reading rule fixed before the data assigned the change to "state". For (b), I re-ran it with checkpoints, and step 30 read "state + sensitivity". A carry test, the E-weighted mean change in carry over the heads holding 90% of E, read "lengthened": +0.14 over 26 heads, against a bar of 0.05. The bar is low because a carry cannot rise above 0; in (a)'s heads, the largest possible value was about +0.15. Most of the state part was in place by step 10. After that E stayed flat (1,742 at step 60), and the further growth was in the sensitivity part. The sensitivity part also rose under clean training, and I did not explain it.

## A term the lengthening needs

Why would training on tail-replay rollouts lengthen the slow heads' memory, when clean training shortens it?

In expectation, the uncorrected GRPO update splits into two parts. One is the gradient of the engine's own reward with the error held fixed; this form is in EPRO ([2611.32810](https://arxiv.org/abs/2611.32810)). The other comes from GRPO's group-mean baseline. It is minus the gradient of a mismatch weighted by each prefix's value relative to the prompt's, a term Han and Hu give in [2610.22263](https://arxiv.org/abs/2610.22263) (Prop. 15). I'll call it the c part. With no mismatch it is zero, so the exact arm does not have it.

Take the direction that moves the trainer away from the engine: an interpolation of the boundary state that only the trainer sees. On (b)'s step-0 batch, the update's component along it was +1.37, with a 90% bootstrap interval over groups of [+0.76, +1.98]. The c part contributed +0.84 [+0.36, +1.31]. Only the signs carry meaning; the scale depends on how the direction is measured. The c part is positive mainly because, within a group, responses that scored below the group mean carried more mismatch per token (0.035 against 0.028 nats), and partly because they were longer (113 against 89 tokens). So at step 0 the c part pushes the trainer away from the engine, which raises D. (This uses one approximation: the Jeffreys divergence taken as twice the KL.)

That says nothing about which weights move. To test whether the c part is needed for the memory lengthening, I removed it and retrained (b) for 10 steps, from the same weights and the same first batch. Write the engine's logits as z_q = z_p + e, where z_p are the trainer's logits and e is the error. Removing the c part exactly means replacing each token's score ∇log p(y_t) with the score of the family softmax(z_p + e), with e frozen at its value at the start of the step. The loss value is unchanged bit for bit; only the gradient differs. This is the score-centering correction of [2609.20807](https://arxiv.org/abs/2609.20807).

Two runs with the c part gave the run-to-run spread. The reading rule was written before the run. In the table, x = ln(E at step 10 / E at step 0), and k is the carry test's statistic.

| Run | x | k | Carry test |
|---|---|---|---|
| with c, run 1 | +0.517 | +0.118 | lengthened |
| with c, run 2 | +0.468 | +0.106 | lengthened |
| without c | +0.153 | +0.034 | unchanged |

By the rule, the reading is "c needed". Without the c part, E still rose 17%, but the carry test read "unchanged" (+0.034, below the 0.05 bar). The training batch's D stayed flat without c (0.0346 → 0.0362 over steps 0–9) and rose with it (to 0.047 and 0.052). Batch accuracy rose alike in all three runs, from 0.273 at step 0 to 0.42–0.57 at steps 8 and 9. These last numbers are descriptive and noisy.

## What this does not show

- Anything beyond one seed, one small model, and 10 steps for the intervention.
- That the c part is enough. The other part was never removed, so its role is untested.
- Anything about the growth after step 10, which sat in the sensitivity part.
- That removing the c part prevents the collapse. I did not rerun the 200 steps without it.
- Why the c part's push lands on the slow heads. The mechanism per head is open.
- That Tail-Replay in a real engine behaves the same. Mine is an emulation, and the reuse features I could run on vLLM and SGLang did not include it. I know of no RL setup that uses it for rollouts.

What is not mine: removing the c part is score centering, and that score centering stops the drift is that paper's result. The growth and the feedback loop are published too. What this study adds is narrow: in a hybrid model, the early growth of a state-rebuild mismatch goes through the slow GDN heads' memory, and it needs the c part; clean training moves the same heads the other way. It is measured on a fixed probe, with one seed.

## Why I stopped

Before the last run I had set a stop-loss: if the c part turned out to be needed, write one more protocol on a mismatch that real stacks have; otherwise close. The natural candidate was an FP8 engine, emulated in the same setup. An independent review of that protocol showed that a 10-step test was close to decided by arithmetic. If the engine is re-quantized from the trainer's weights at every rollout, its error changes only by the part of an update that does not cross a rounding boundary. Over 10 steps at lr 2e-6, with two AdamW updates per step, a weight moves by at most about 4e-5. The spacing between FP8 (E4M3) values near a weight is 6–12% of the weight's own size. So growth by this route was close to ruled out in advance, though a change in sensitivity could still have shown. This is an argument, not a measurement. A fair test would need about 30 steps and more than two GPU-hours for its first stage, and its best outcome would add little to what is published. I closed the study there.

## What I would keep

If you run RL on a hybrid model: at the starting weights of this small model, in bf16, prefix caching and MTP did not change the engine–trainer mismatch, and a token-level count like the one above is a cheap way to check your own. My emulation of Tail-Replay behaved differently. Without a correction, its mismatch on the training batch rose from 0.035 to 3.9 nats per token by step 90, and the run collapsed at step 93. One seed does not show that the first caused the second.

On method: the most useful measurement here was a fixed probe at the current weights, with a clean run as the control. Batch metrics alone would have shown the growth, but not that clean training moves the same error the other way.

## Papers and reports cited

- Qi et al., [Defeating the Training-Inference Mismatch via FP16](https://arxiv.org/abs/2510.26788), arXiv 2510.26788, 2025.
- Ring-1T, [Every Step Evolves](https://arxiv.org/abs/2510.18855), arXiv 2510.18855, 2025.
- Liu, Qi, Wu, Liu and Chen, [Tail-Replay: Escaping the Curse of Linear Attention in Prefix Caching for Hybrid LLMs](https://arxiv.org/abs/2608.30310), arXiv 2608.30310, 2026.
- Marek and Ryabinin, [Score Centering Stabilizes Off-policy Reinforcement Learning](https://arxiv.org/abs/2609.20807), arXiv 2609.20807, 2026.
- Han and Hu, [Baselines and Score Centering in Policy Gradient Estimation](https://arxiv.org/abs/2610.22263), arXiv 2610.22263, 2026.
- [How Much Training-Inference Mismatch Can On-Policy Distillation Tolerate?](https://arxiv.org/abs/2611.11450), arXiv 2611.11450, 2026.
- [EPRO: Robust Policy Optimization Through an Imperfect Execution-Policy Predictor](https://arxiv.org/abs/2611.32810), arXiv 2611.32810, 2026.
- Li, Lu and Gao, [Refresh or Reweight? Two Kinds of Training-Inference Mismatch in LLM RL](https://arxiv.org/abs/2612.02058) (GRACE), arXiv 2612.02058, 2026.
- [vLLM issue #64584](https://github.com/vllm-project/vllm/issues/64584).
