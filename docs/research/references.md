# Scientific References

Every major design choice in AdTestPro — persona specificity, observation-vs-interpretation extraction, within-subject A/B testing, position-swap debiasing, hybrid pointwise + pairwise scoring, and exact non-parametric testing — is grounded in published peer-reviewed literature and classic statistical foundations.

---

## 1. Synthetic Personas & Representation

1. **Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P., & Bernstein, M. S. (2023).** *Generative Agents: Interactive Simulacra of Human Behavior.* UIST 2023.  
   [https://arxiv.org/abs/2304.03442](https://arxiv.org/abs/2304.03442)  
   *How it shapes AdTestPro:* Foundational architecture for grounded, memory-anchored persona simulation rather than generic single-turn roleplay.

2. **Park, J. S., Zou, C. Q., Shaw, A., Hill, B. M., Cai, C., Morris, M. R., Willer, R., Liang, P., & Bernstein, M. S. (2024).** *Generative Agent Simulations of 1,000 People.* Stanford University.  
   [https://arxiv.org/abs/2411.10109](https://arxiv.org/abs/2411.10109)  
   *How it shapes AdTestPro:* Agents conditioned on rich self-reports achieve **82–86%** of participants' own test–retest consistency vs. **74%** for demographics-only, with diminishing returns beyond sufficient in-domain evidence. Motivates AdTestPro's **decision-relevant persona fields** (`situation`, `job_to_be_done`, `current_solution`, `objections`, `proof_needs`, `switching_cost`).

3. **Argyle, L. P., Busby, E. C., Fulda, N., Gubler, J. R., Rytting, C., & Wingate, D. (2022/23).** *Out of One, Many: Using Language Models to Simulate Human Samples.* Political Analysis / arXiv.  
   [https://arxiv.org/abs/2209.06899](https://arxiv.org/abs/2209.06899)  
   *How it shapes AdTestPro:* Conditioning on detailed context reproduces subgroup response distributions, while ungrounded trivia amplifies stereotypes. AdTestPro constrains personas strictly to brief-supplied facts and rejects sensitive attributes deterministically.

---

## 2. Ad Understanding, Persuasion & Virtual Focus Groups

4. **Hussain, Z., Zhang, M., Zhang, X., Ye, K., Thomas, C., Agha, Z., Ong, N., & Kovashka, A. (2017).** *Automatic Understanding of Image and Video Advertisements.* CVPR 2017.  
   [https://people.cs.pitt.edu/~kovashka/ads/](https://people.cs.pitt.edu/~kovashka/ads/)  
   *How it shapes AdTestPro:* Demonstrates the gap between literal visual objects/text and implicit persuasive intent — inspiring AdTestPro's strict separation between **`observations`** (visible quoted facts) and **`interpretations`** (evidence-linked inferences).

5. **Persuasion Strategies in Ads (2023).** *AAAI 2023.*  
   [https://doi.org/10.1609/aaai.v37i1.25076](https://doi.org/10.1609/aaai.v37i1.25076)  
   *How it shapes AdTestPro:* Grounds the controlled multilabel `PersuasionStrategy` taxonomy (`emotional_appeal`, `logical_evidence`, `authority`, `social_proof`, `scarcity_urgency`, `value_price`, `identity_aspiration`, `humor`, `fear_loss_avoidance`, `other`, `unclear`).

6. **Focus Agent (2024).** *LLM Virtual Focus Group.*  
   [https://arxiv.org/html/2409.01907](https://arxiv.org/html/2409.01907)  
   *How it shapes AdTestPro:* Explores multi-persona qualitative feedback dynamics while highlighting the need for independent answering (AdTestPro keeps personas isolated during scoring to prevent groupthink/herding).

7. **ADVI-SOR (2026).** *ACL Industry Track 2026.*  
   [https://aclanthology.org/2026.acl-industry.28.pdf](https://aclanthology.org/2026.acl-industry.28.pdf)  
   *How it shapes AdTestPro:* Industry evaluation lessons on structured, rubric-anchored ad creative assessment.

8. **TRADE (2024).** *ACL 2024 Short Papers.*  
   [https://aclanthology.org/2024.acl-short.77.pdf](https://aclanthology.org/2024.acl-short.77.pdf)  
   *How it shapes AdTestPro:* Methodological reference on reliability and tradeoff evaluation in automated creative judgment.

---

## 3. Synthetic A/B Testing & LLM Judge Debiasing

9. **Rieder et al. (ETH Zurich & Adobe Research).** *SimAB: Persona-Conditioned Synthetic A/B Testing.*  
   *How it shapes AdTestPro:* Empirically evaluated across **47 real-world A/B tests**, achieving **67% overall accuracy** and **83% high-confidence accuracy** when using diverse persona panels and counterbalanced presentation. Directly inspires AdTestPro's **within-subject shared-panel design**, confidence tiering (`clear_leader` vs. `directional_lean` vs. `inconclusive`), and counterbalanced single-pass option (`swap_debias=False`).

10. **Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D., Xing, E. P., Zhang, H., Gonzalez, J. E., & Stoica, I. (2023).** *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.* NeurIPS 2023.  
    [https://arxiv.org/abs/2306.05685](https://arxiv.org/abs/2306.05685)  
    *How it shapes AdTestPro:* Documents systematic **position bias**, **verbosity bias**, and **self-enhancement bias** in LLM judges. Motivates AdTestPro's neutral `"Option 1"` / `"Option 2"` blinding, explicit anti-verbosity instruction, and **dual-pass position-swap debiasing** (order-flipping judgments forced to `tie`).

11. **Wang, P., Li, L., Chen, L., Cai, Z., Zhu, D., Lin, B., Cao, Y., Liu, Q., Liu, T., & Sui, Z. (2023/24).** *Large Language Models are not Fair Evaluators.* ACL 2024.  
    [https://arxiv.org/abs/2305.17926](https://arxiv.org/abs/2305.17926)  
    *How it shapes AdTestPro:* Further quantifies sensitivity to candidate ordering and motivates reporting **`position_consistency_rate`** explicitly rather than silently averaging flipped judgments.

12. **Tripathi et al. (2025).** *Pairwise or Pointwise? Evaluating Robustness of LLM Evaluators.* COLM 2025.  
    *How it shapes AdTestPro:* Shows pure pairwise judges flip roughly **~35%** of the time under superficial distractors vs. **~9%** for independent pointwise scoring. Directly justifies AdTestPro's **hybrid protocol** — running independent pointwise rubric scoring on A and B *plus* position-swapped head-to-head choice, and requiring sign agreement for a `clear_leader` verdict.

---

## 4. Exact Small-Sample Statistical Foundations

13. **Wilcoxon, F. (1945).** *Individual Comparisons by Ranking Methods.* Biometrics Bulletin, 1(6), 80–83.  
    *Used in:* `exact_wilcoxon_signed_rank()` (implemented via exact 0/1 integer subset-sum DP over doubled mid-ranks in `app/core/stats.py`).

14. **Wilson, E. B. (1927).** *Probable Inference, the Law of Succession, and Statistical Inference.* Journal of the American Statistical Association, 22(158), 209–212.  
    *Used in:* `wilson_ci()` for accurate small-sample 95% preference-share intervals (`W_B / n_dec`).

15. **Holm, S. (1979).** *A Simple Sequentially Rejective Multiple Test Procedure.* Scandinavian Journal of Statistics, 6(2), 65–70.  
    *Used in:* `holm_bonferroni()` to control Family-Wise Error Rate (`α = 0.05`) across up to 5 simultaneously tested rubric dimensions.

16. **Efron, B. (1979).** *Bootstrap Methods: Another Look at the Jackknife.* The Annals of Statistics, 7(1), 1–26.  
    *Used in:* `paired_bootstrap_ci()` (deterministic SHA-256 seeded resampling, 2,000 draws) on mean paired rubric deltas `B − A`.

17. **Cureton, E. E. (1956).** *Rank-Biserial Correlation.* Psychometrika, 21(3), 287–290.  
    *Used in:* `effect_size_r = (W+ − W−) / (W+ + W−) ∈ [−1, +1]` measuring magnitude and direction of paired dominance.

---

## 5. Industry & Open-Source Context

18. **Microsoft TinyTroupe** — [https://github.com/microsoft/TinyTroupe](https://github.com/microsoft/TinyTroupe)
19. **I Asked 100 AI Agents to Judge an Ad (Every.to, 2025)** — [https://every.to/also-true-for-humans/how-i-made-ai-think-like-a-focus-group](https://every.to/also-true-for-humans/how-i-made-ai-think-like-a-focus-group)
20. **Evidenza / Toluna Instant / SyntheticUsers** — [https://www.evidenza.ai/](https://www.evidenza.ai/)
21. **your-ai-focus-group** — [https://github.com/shagghiesuperstar/your-ai-focus-group](https://github.com/shagghiesuperstar/your-ai-focus-group)
