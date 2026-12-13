# Production AI Agents for Generative Media: Homework

My homework for the DataTalksClub course [Production AI Agents for Generative Media](https://github.com/DataTalksClub/production-ai-agents-for-media-generation) (2026 cohort).

## Homework 1: GPU Media Worker

**Idea:** Captain Pip Marlow, an original anime-style young sea captain with a cat first mate, in 10 adventure scenes. The point was to see how well a fast open model keeps one character the same across very different scenes.

| | |
|---|---|
| Model | Sana 1.6B (`Efficient-Large-Model/Sana_1600M_1024px_diffusers`), 512×512, 20 steps, seeds 101–110 |
| Modality | Text → image |
| Run as | Nebius Serverless AI Endpoint, created and deleted by the script |
| GPU | 1× L40S, preemptible |
| Startup (create → RUNNING) | 143.8 s |
| Model load (RUNNING → ready) | 37.2 s |
| Median generation | **2.98 s** per image (10 images) |
| Cost per image at N = 1000 | **$0.00066** |

Cost at $0.75/h, the preemptible L40S price the course listed on 2026-11-16 (the run followed the spot price):

- fixed cost per run F = (143.8 + 37.2) s × $0.75 / 3600 ≈ $0.0377
- variable cost per image c = 2.98 s × $0.75 / 3600 ≈ $0.00062
- cost per image = F / N + c → $0.038 at N = 1, $0.0044 at N = 10, $0.00066 at N = 1000

![Captain Pip at the bow](homework-1/output/pip-01.png)
![Captain Pip in the storm](homework-1/output/pip-02.png)

All 10 images, `metrics.json` and the run log are in [homework-1/output](homework-1/output).

### Reproduce

Needs Python 3.10+ (standard library only) and the [Nebius CLI](https://docs.nebius.com/cli), logged in to a project with credits.

```bash
cd homework-1
python hw1_run.py          # creates the Endpoint, generates 10 images, always deletes the Endpoint
python hw1_run.py --cost   # recomputes the cost numbers from output/metrics.json
```

The script makes a fresh Endpoint token for each run and never writes it to disk. Check `nebius ai endpoint list` afterwards to confirm nothing is left running.

## Homework 2: Media Agent

The media agent from Module 2 with Leo's birthday-card idea (a red bicycle with a bow): first the agent starts and stops its own Sana Endpoint, then it makes keyframe options in one GPU Job; after that, an image judge is tested and put in the review loop.

| Question | Answer |
|---|---|
| Q1. Tool calls with an Endpoint | 3: `start_endpoint` → `generate_image` → `stop_endpoint` |
| Q2. Images from a Job (6 prompts asked) | 4: the 6-prompt call was refused, the retry with 4 ran one Job |
| Q3. Cost per image with a Job | $0.03 (219 s × $2.07/h ÷ 4 images = $0.031) |
| Q4. PASS with the shorter brief | 2 of 3: the signature isn't against the brief any more |
| Q5. Judge consistency | 15 of 15 verdicts match the reference |
| Q6. Reviews with one batch | 2, both RETRY; no second batch, no video |

Details and evidence: [homework-2/answers.md](homework-2/answers.md). The notebooks with their outputs: [03-gpu-tools.ipynb](homework-2/03-gpu-tools.ipynb) (Q1–Q3) and [04-judge-loop.ipynb](homework-2/04-judge-loop.ipynb) (Q4–Q6).

### Reproduce

Needs [uv](https://docs.astral.sh/uv/), the [Nebius CLI](https://docs.nebius.com/cli) logged in, an Object Storage bucket with an AWS CLI profile for it, and a `.env` with `NEBIUS_API_KEY`, `BUCKET` and `AWS_PROFILE`.

```bash
cd homework-2
uv sync
uv run jupyter lab   # run 03-gpu-tools.ipynb, then 04-judge-loop.ipynb; run the Clean up cell at the end
```
