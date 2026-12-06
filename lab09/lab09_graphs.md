# Графи для підрахунку V(G)

Позначення збережені з відповідних моделей; правила нормалізації описані у звіті.

## Діяльність UC03

Вершини: `Start`, `M0`, `A01`, `A02`, `A03`, `A04`, `A05`, `A06`, `A07`, `A08`, `A09`, `A10`, `A11`, `A12`, `A13`, `A14`, `A15`, `A16`, `A17`, `A18`, `D1`, `D2`, `D3`, `D4`, `D5`, `M1`, `F1`, `J1`, `End`.

N = 29; E = 36; P = 1; V за графом = 9; V за виборами = 8.

| № | Звідки | Куди | Пояснення |
|---|---|---|---|
| 1 | `Start` | `M0` |  |
| 2 | `M0` | `A01` |  |
| 3 | `A01` | `A02` |  |
| 4 | `A02` | `A03` |  |
| 5 | `A03` | `A04` |  |
| 6 | `A04` | `D1` |  |
| 7 | `D1` | `A06` |  |
| 8 | `D1` | `M1` |  |
| 9 | `M1` | `A05` |  |
| 10 | `A05` | `End` |  |
| 11 | `A06` | `D2` |  |
| 12 | `D2` | `A07` |  |
| 13 | `D2` | `M1` |  |
| 14 | `A07` | `A08` |  |
| 15 | `A08` | `D3` |  |
| 16 | `D3` | `A09` |  |
| 17 | `D3` | `End` |  |
| 18 | `A09` | `D4` |  |
| 19 | `D4` | `F1` |  |
| 20 | `D4` | `A10` |  |
| 21 | `D4` | `A12` |  |
| 22 | `D4` | `A13` |  |
| 23 | `A10` | `A11` |  |
| 24 | `A11` | `D5` |  |
| 25 | `D5` | `M0` |  |
| 26 | `D5` | `End` |  |
| 27 | `A12` | `End` |  |
| 28 | `A13` | `End` |  |
| 29 | `F1` | `A14` |  |
| 30 | `F1` | `A16` |  |
| 31 | `A14` | `A15` |  |
| 32 | `A15` | `J1` |  |
| 33 | `A16` | `A17` |  |
| 34 | `A17` | `J1` |  |
| 35 | `J1` | `A18` |  |
| 36 | `A18` | `End` |  |

## Сповіщення: плоскі конфігурації історії

Вершини: `Start`, `Queued`, `Ready`, `PausedQueued`, `PausedReady`, `WaitingResult`, `RetryWait`, `Sent`, `End`.

N = 9; E = 13; P = 1; V за графом = 6; V за виборами = 6.

| № | Звідки | Куди | Пояснення |
|---|---|---|---|
| 1 | `Start` | `Queued` | T01: initial/default Queued |
| 2 | `Queued` | `Ready` | T02: prepare |
| 3 | `Ready` | `WaitingResult` | T03: send |
| 4 | `Queued` | `PausedQueued` | T04: pause from Queued |
| 5 | `Ready` | `PausedReady` | T04: pause from Ready |
| 6 | `PausedQueued` | `Queued` | T05: resume Queued history |
| 7 | `PausedReady` | `Ready` | T05: resume Ready history |
| 8 | `WaitingResult` | `Sent` | T07: current success |
| 9 | `WaitingResult` | `RetryWait` | T08: current failure |
| 10 | `WaitingResult` | `WaitingResult` | T09: stale callback |
| 11 | `RetryWait` | `RetryWait` | T10: reschedule |
| 12 | `RetryWait` | `WaitingResult` | T11: retry due |
| 13 | `Sent` | `End` | T12: completion |
