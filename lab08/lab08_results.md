# Результати фактичного запуску Alloy Analyzer

`SAT` для `run` означає знайдений екземпляр; для `check` — знайдений контрприклад. `UNSAT` для `check` означає відсутність контрприкладу лише в зазначених межах.

| № | Модель | Команда | Межа | Int | Кроки | Результат | expect | Збіг |
|---|---|---|---|---|---|---|---|---|
| 1 | static | `run ReservationWithNotification` | 4 | 5 | — | SAT | 1 | так |
| 2 | static | `run HistoryOfSameCopy` | 5 | 5 | — | SAT | 1 | так |
| 3 | static | `check CardsAreNotShared` | 5 | 5 | — | UNSAT | 0 | так |
| 4 | static | `check NotificationsAreNotShared` | 5 | 5 | — | UNSAT | 0 | так |
| 5 | static | `check NoDoubleActiveReservation` | 5 | 5 | — | SAT | 1 | так |
| 6 | static | `run StaffAlsoReader` | 3 | 5 | — | UNSAT | 0 | так |
| 7 | static_fixed | `check NoDoubleActiveReservation` | 5 | 5 | — | UNSAT | 0 | так |
| 8 | static_fixed | `run FixedHistory` | 5 | 5 | — | SAT | 1 | так |
| 9 | dynamic | `check Safety` | 2 | 4 | 12 | UNSAT | 0 | так |
| 10 | dynamic | `run ReachQueued` | 2 | 4 | 8 | SAT | 1 | так |
| 11 | dynamic | `run ReachReady` | 2 | 4 | 8 | SAT | 1 | так |
| 12 | dynamic | `run ReachPaused` | 2 | 4 | 8 | SAT | 1 | так |
| 13 | dynamic | `run ReachWaitingResult` | 2 | 4 | 8 | SAT | 1 | так |
| 14 | dynamic | `run ReachRetryWait` | 2 | 4 | 8 | SAT | 1 | так |
| 15 | dynamic | `run ReachSent` | 2 | 4 | 8 | SAT | 1 | так |
| 16 | dynamic | `run RestoreQueued` | 2 | 4 | 8 | SAT | 1 | так |
| 17 | dynamic | `run RestoreReady` | 2 | 4 | 8 | SAT | 1 | так |
| 18 | dynamic | `run FullScenario` | 2 | 4 | 14 | SAT | 1 | так |
| 19 | dynamic | `check SentIsTerminal` | 2 | 4 | 10 | UNSAT | 0 | так |
| 20 | dynamic | `check RetryRespectsDeadline` | 2 | 4 | 10 | UNSAT | 0 | так |
| 21 | dynamic | `check HistoryIsRestored` | 2 | 4 | 10 | UNSAT | 0 | так |
| 22 | dynamic | `check ReservationPersists` | 2 | 4 | 10 | UNSAT | 0 | так |
| 23 | dynamic | `check DeliveryWithoutAssumptions` | 1 | 4 | 8 | SAT | 1 | так |
| 24 | dynamic | `check DeliveryWithWorkers` | 1 | 4 | 10 | SAT | 1 | так |
| 25 | dynamic | `check DeliveryAfterRecovery` | 2 | 4 | 12 | UNSAT | 0 | так |
| 26 | dynamic | `run FairSuccessfulRun` | 2 | 4 | 12 | SAT | 1 | так |
| 27 | mutant | `check Safety` | 2 | 4 | 8 | SAT | 1 | так |

Точні області команд (зокрема `exactly`):

- `run ReservationWithNotification for 4 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 1 Reservation, exactly 1 Notification`; `expect 1`.
- `run HistoryOfSameCopy for 5 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 2 Reservation, exactly 2 Notification`; `expect 1`.
- `check CardsAreNotShared for 5 but 5 Int`; `expect 0`.
- `check NotificationsAreNotShared for 5 but 5 Int`; `expect 0`.
- `check NoDoubleActiveReservation for 5 but 5 Int`; `expect 1`.
- `run StaffAlsoReader { some Reader & Librarian } for 3 but 5 Int`; `expect 0`.
- `check NoDoubleActiveReservation for 5 but 5 Int`; `expect 0`.
- `run FixedHistory { HistoryOfSameCopy } for 5 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 2 Reservation, exactly 2 Notification`; `expect 1`.
- `check Safety for 2 but 4 Int, 12 steps`; `expect 0`.
- `run ReachQueued { eventually some n: Notification | n.phase = Queued } for 2 but 4 Int, 8 steps`; `expect 1`.
- `run ReachReady { eventually some n: Notification | n.phase = Ready } for 2 but 4 Int, 8 steps`; `expect 1`.
- `run ReachPaused { eventually some n: Notification | n.phase = Paused } for 2 but 4 Int, 8 steps`; `expect 1`.
- `run ReachWaitingResult { eventually some n: Notification | n.phase = WaitingResult } for 2 but 4 Int, 8 steps`; `expect 1`.
- `run ReachRetryWait { eventually some n: Notification | n.phase = RetryWait } for 2 but 4 Int, 8 steps`; `expect 1`.
- `run ReachSent { eventually some n: Notification | n.phase = Sent } for 2 but 4 Int, 8 steps`; `expect 1`.
- `run RestoreQueued {
  some n: Notification | eventually (
    n.phase = Paused and n.resumeTo = Queued and n.phase' = Queued)
} for 2 but 4 Int, 8 steps`; `expect 1`.
- `run RestoreReady {
  some n: Notification | eventually (
    n.phase = Paused and n.resumeTo = Ready and n.phase' = Ready)
} for 2 but 4 Int, 8 steps`; `expect 1`.
- `run FullScenario for 2 but 4 Int, 14 steps`; `expect 1`.
- `check SentIsTerminal for 2 but 4 Int, 10 steps`; `expect 0`.
- `check RetryRespectsDeadline for 2 but 4 Int, 10 steps`; `expect 0`.
- `check HistoryIsRestored for 2 but 4 Int, 10 steps`; `expect 0`.
- `check ReservationPersists for 2 but 4 Int, 10 steps`; `expect 0`.
- `check DeliveryWithoutAssumptions for 1 but 4 Int, 8 steps`; `expect 1`.
- `check DeliveryWithWorkers for 1 but 4 Int, 10 steps`; `expect 1`.
- `check DeliveryAfterRecovery for 2 but 4 Int, 12 steps`; `expect 0`.
- `run FairSuccessfulRun {
  WorkerFairness and ServiceRecovers and
  eventually (some n: Registered | n.payload = Valid and n.phase = Sent)
} for 2 but 4 Int, 12 steps`; `expect 1`.
- `check Safety for 2 but 4 Int, 8 steps`; `expect 1`.

Збіг очікувань: **27/27**.
