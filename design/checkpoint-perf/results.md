| Workload | Strategy | Runs | Initial | Small | Small | Moderate | Rewrite | Folder after 5 | Branch, total | Branch, restore | Branch folder |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tiny | restic | 2 | 2.9 s / 0.0 MB | 3.4 s / 0.0 MB | 3.4 s / 0.0 MB | 3.4 s / 0.0 MB | 3.4 s / 0.0 MB | 0 MB | 10.5 s | 0.7 s | 0 MB |
| tiny | archive | 2 | 0.9 s / 0.0 MB | 0.9 s / 0.0 MB | 0.8 s / 0.0 MB | 0.8 s / 0.0 MB | 0.8 s / 0.0 MB | 0 MB | 7.3 s | 0.9 s | 0 MB |
| source | restic | 2 | 4.1 s / 9.1 MB | 4.0 s / 0.0 MB | 3.8 s / 0.0 MB | 3.9 s / 0.2 MB | 5.4 s / 4.3 MB | 14 MB | 10.6 s | 0.9 s | 14 MB |
| source | archive | 2 | 1.4 s / 8.6 MB | 1.4 s / 8.6 MB | 1.4 s / 8.6 MB | 1.4 s / 8.6 MB | 1.4 s / 8.6 MB | 52 MB | 7.9 s | 0.7 s | 35 MB |
| bigfile | restic | 2 | 11.1 s / 268.5 MB | 3.7 s / 1.1 MB | 3.7 s / 2.1 MB | 4.4 s / 15.8 MB | 11.9 s / 268.5 MB | 556 MB | 26.4 s | 8.3 s | 556 MB |
| bigfile | archive | 2 | 14.8 s / 268.5 MB | 16.2 s / 269.5 MB | 16.4 s / 270.6 MB | 18.0 s / 270.6 MB | 18.3 s / 270.6 MB | 1621 MB | 70.6 s | 3.9 s | 1079 MB |
