# Homework 2: Media Agent — answers

Runs on 2026-12-13. Settings as in the course: spot H100, Sana, 832×480 keyframes, the seed in `gen.py`.
Token Factory model for the agents and the judge: `zai-org/GLM-5.3-Flash` (`MODEL_NAME`).

| Q | Answer | Evidence |
|---|---|---|
| Q1. Tool calls with an Endpoint | **3** | `start_endpoint` → `generate_image` → `stop_endpoint` ([03-gpu-tools.ipynb](03-gpu-tools.ipynb), section 1) |
| Q2. Images from a Job | **4** | the first call with 6 prompts was refused by `ModelRetry` (`MAX_OPTIONS = 4`) and started no Job; the agent called again with 4 prompts: 1 Job, `len(options) = 4` |
| Q3. Cost per image with a Job | **$0.03** | `seconds` = 219 s → 219 / 3600 × $2.07 = $0.126 for the Job → **$0.031 per image** (4 images). The Job itself: PROVISIONING → RUNNING at 146 s, COMPLETED at 208 s |
| Q4. Judging with a shorter brief | **2** | `02-first-image.png` PASS, `2b_gift_under_stars.webp` RETRY (Emma's face), `h100_k01_illustration.png` PASS: the signature in the corner no longer breaks the brief ([04-judge-loop.ipynb](04-judge-loop.ipynb)) |
| Q5. Judge consistency | **15** | 15 of 15 verdicts match the reference: PASS ×5, RETRY ×5, RETRY ×5 |
| Q6. Reviews with one batch | **2** | both images of the one batch reviewed, both RETRY (a face; the "ES 14" signature). The second `generate_keyframe_options` was refused ("no keyframe batches left"), so `card.clips` is `None`: no video |

## Notes

- Q4 shows that the judge only checks what the brief says: without "readable text or letters" in "Must not show", it passes the image with the signature.
- In section 2 of 2.4, `MiniMaxAI/MiniMax-M3.1-Flash` returned errors on all 3 images; GLM-5.3-Flash and Nemotron-3.5-Super-VL each got 3/3 right.
- Q1's Endpoint ran about 4 minutes (created 19:53, stopped 19:57) and was deleted by the Clean up cell.
- Cleanup: `nebius ai endpoint list` shows no Endpoint; `nebius ai job list` shows only the `COMPLETED` Job from Q2, which doesn't bill.
