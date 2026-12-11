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
