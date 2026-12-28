# leo-bikes-ci

Leo's bike forecast with a robot that checks, builds and releases every change. The practice project of a course chapter about CI/CD.

| I want to | Command |
|---|---|
| run the tests | `python -m pytest -q` |
| get the data | `git worktree add team-store data-store`, then `dvc pull` |
| make the model | `python steps.py check`, `python steps.py rehearse`, `python steps.py train` |
| compare with main | `git worktree add main main`, then `python compare.py main` |
| try the running service | `python smoke.py http://127.0.0.1:8000` |
| go back to an earlier version | `gh workflow run rollback.yml -f commit=abc1234 -f why="..."` |

- `main` is always releasable: changes come in as pull requests, and `.github/workflows/pipeline.yml` checks them.
- The data file is not in Git. Its note is `data/bike_hour.csv.dvc`, the file itself is in the branch `data-store`.
- Every image is called `ghcr.io/<owner>/leo-bikes-ci:<commit>`. The label `live` says which one the server should run.

Data: [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset), Fanaee-T and Gama, 2013, UCI Machine Learning Repository, CC BY 4.0. Rows until 13 May 2012, unchanged.
