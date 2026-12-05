# Траси, прочитані з XML Alloy Analyzer

Назви атомів походять з аналізатора. Початок циклу = tracelength − looplength.

## Живучість без припущень

Станів: **2**. Після останнього стану траса повертається до стану **1**.

| Стан | Сповіщення | Фаза | Спроби | Строк повтору | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | Notification$0 | — | — | — | — | Down |
| 1 | Notification$0 | Queued | Zero | — | — | Down |

Зв'язки бронювань у кінцевому стані: `[["Reservation$0", "Notification$0"]]`.

## Живучість лише зі справедливістю воркера

Станів: **6**. Після останнього стану траса повертається до стану **3**.

| Стан | Сповіщення | Фаза | Спроби | Строк повтору | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | Notification$0 | — | — | — | — | Down |
| 1 | Notification$0 | Queued | Zero | — | — | Down |
| 2 | Notification$0 | Ready | Zero | — | — | Down |
| 3 | Notification$0 | WaitingResult | Positive | — | — | Down |
| 4 | Notification$0 | RetryWait | Positive | NotDue | — | Down |
| 5 | Notification$0 | RetryWait | Positive | Due | — | Down |

Зв'язки бронювань у кінцевому стані: `[["Reservation$0", "Notification$0"]]`.

## Повний сценарій із паузою й повтором

Станів: **11**. Після останнього стану траса повертається до стану **10**.

| Стан | Сповіщення | Фаза | Спроби | Строк повтору | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | Notification$0 | — | — | — | — | Down |
| 0 | Notification$1 | — | — | — | — | Down |
| 1 | Notification$0 | Queued | Zero | — | — | Down |
| 1 | Notification$1 | — | — | — | — | Down |
| 2 | Notification$0 | Ready | Zero | — | — | Down |
| 2 | Notification$1 | — | — | — | — | Down |
| 3 | Notification$0 | Paused | Zero | — | Ready | Down |
| 3 | Notification$1 | — | — | — | — | Down |
| 4 | Notification$0 | Ready | Zero | — | — | Down |
| 4 | Notification$1 | — | — | — | — | Down |
| 5 | Notification$0 | WaitingResult | Positive | — | — | Down |
| 5 | Notification$1 | — | — | — | — | Down |
| 6 | Notification$0 | RetryWait | Positive | NotDue | — | Down |
| 6 | Notification$1 | — | — | — | — | Down |
| 7 | Notification$0 | RetryWait | Positive | Due | — | Down |
| 7 | Notification$1 | — | — | — | — | Down |
| 8 | Notification$0 | WaitingResult | Positive | — | — | Down |
| 8 | Notification$1 | — | — | — | — | Down |
| 9 | Notification$0 | WaitingResult | Positive | — | — | Up |
| 9 | Notification$1 | — | — | — | — | Up |
| 10 | Notification$0 | Sent | Positive | — | — | Up |
| 10 | Notification$1 | — | — | — | — | Up |

Зв'язки бронювань у кінцевому стані: `[["Reservation$0", "Notification$0"]]`.

## Здійсненність припущень

Станів: **6**. Після останнього стану траса повертається до стану **5**.

| Стан | Сповіщення | Фаза | Спроби | Строк повтору | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | Notification$0 | — | — | — | — | Down |
| 0 | Notification$1 | — | — | — | — | Down |
| 1 | Notification$0 | — | — | — | — | Up |
| 1 | Notification$1 | — | — | — | — | Up |
| 2 | Notification$0 | — | — | — | — | Up |
| 2 | Notification$1 | Queued | Zero | — | — | Up |
| 3 | Notification$0 | — | — | — | — | Up |
| 3 | Notification$1 | Ready | Zero | — | — | Up |
| 4 | Notification$0 | — | — | — | — | Up |
| 4 | Notification$1 | WaitingResult | Positive | — | — | Up |
| 5 | Notification$0 | — | — | — | — | Up |
| 5 | Notification$1 | Sent | Positive | — | — | Up |

Зв'язки бронювань у кінцевому стані: `[["Reservation$1", "Notification$1"]]`.

## Мутація: вилучена передумова Pause

Станів: **5**. Після останнього стану траса повертається до стану **4**.

| Стан | Сповіщення | Фаза | Спроби | Строк повтору | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | Notification$0 | — | — | — | — | Down |
| 0 | Notification$1 | — | — | — | — | Down |
| 1 | Notification$0 | — | — | — | — | Down |
| 1 | Notification$1 | Queued | Zero | — | — | Down |
| 2 | Notification$0 | — | — | — | — | Down |
| 2 | Notification$1 | Ready | Zero | — | — | Down |
| 3 | Notification$0 | — | — | — | — | Down |
| 3 | Notification$1 | WaitingResult | Positive | — | — | Down |
| 4 | Notification$0 | — | — | — | — | Down |
| 4 | Notification$1 | Paused | Positive | — | Queued | Down |

Зв'язки бронювань у кінцевому стані: `[["Reservation$0", "Notification$1"]]`.

## Статичні екземпляри й контрприклад

### ReservationWithNotification, екземпляр 1

| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |
|---|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | ACTIVE | Notification$0 | SENT |

`card` = `[["Reader$0", "LibraryCard$0"]]`.

`editions` = `[]`.

`edition` = `[["Copy$0", "Edition$0"]]`.

`state` = `[["Copy$0", "RESERVED$0"], ["Reservation$0", "ACTIVE$0"], ["Notification$0", "SENT$0"]]`.

### ReservationWithNotification, екземпляр 2

| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |
|---|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | ACTIVE | Notification$0 | SENT |

`card` = `[["Reader$0", "LibraryCard$0"]]`.

`editions` = `[["Catalogue$0", "Edition$0"]]`.

`edition` = `[["Copy$0", "Edition$0"]]`.

`state` = `[["Copy$0", "RESERVED$0"], ["Reservation$0", "ACTIVE$0"], ["Notification$0", "SENT$0"]]`.

### ReservationWithNotification, екземпляр 3

| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |
|---|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | ACTIVE | Notification$0 | RETRY |

`card` = `[["Reader$0", "LibraryCard$0"]]`.

`editions` = `[["Catalogue$0", "Edition$0"]]`.

`edition` = `[["Copy$0", "Edition$0"]]`.

`state` = `[["Copy$0", "RESERVED$0"], ["Reservation$0", "ACTIVE$0"], ["Notification$0", "RETRY$0"]]`.

### HistoryOfSameCopy, екземпляр 1

| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |
|---|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | EXPIRED | Notification$0 | SENT |
| Reservation$1 | Reader$0 | Copy$0 | ACTIVE | Notification$1 | PENDING |

`card` = `[["Reader$0", "LibraryCard$0"]]`.

`editions` = `[]`.

`edition` = `[["Copy$0", "Edition$0"]]`.

`state` = `[["Copy$0", "RESERVED$0"], ["Reservation$0", "EXPIRED$0"], ["Reservation$1", "ACTIVE$0"], ["Notification$0", "SENT$0"], ["Notification$1", "PENDING$0"]]`.

### HistoryOfSameCopy, екземпляр 2

| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |
|---|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | EXPIRED | Notification$0 | SENT |
| Reservation$1 | Reader$0 | Copy$0 | ACTIVE | Notification$1 | SENT |

`card` = `[["Reader$0", "LibraryCard$0"]]`.

`editions` = `[]`.

`edition` = `[["Copy$0", "Edition$0"]]`.

`state` = `[["Copy$0", "RESERVED$0"], ["Reservation$0", "EXPIRED$0"], ["Reservation$1", "ACTIVE$0"], ["Notification$0", "SENT$0"], ["Notification$1", "SENT$0"]]`.

### HistoryOfSameCopy, екземпляр 3

| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |
|---|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | EXPIRED | Notification$0 | SENT |
| Reservation$1 | Reader$0 | Copy$0 | ACTIVE | Notification$1 | SENT |

`card` = `[["Reader$0", "LibraryCard$0"]]`.

`editions` = `[["Catalogue$0", "Edition$0"]]`.

`edition` = `[["Copy$0", "Edition$0"]]`.

`state` = `[["Copy$0", "RESERVED$0"], ["Reservation$0", "EXPIRED$0"], ["Reservation$1", "ACTIVE$0"], ["Notification$0", "SENT$0"], ["Notification$1", "SENT$0"]]`.

### NoDoubleActiveReservation, екземпляр 1

| Бронювання | Читач | Примірник | Стан резерву | Сповіщення | Статус сповіщення |
|---|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | ACTIVE | Notification$1 | SENT |
| Reservation$1 | Reader$0 | Copy$0 | ACTIVE | Notification$0 | SENT |

`card` = `[]`.

`editions` = `[]`.

`edition` = `[["Copy$0", "Edition$0"]]`.

`state` = `[["Copy$0", "RESERVED$0"], ["Reservation$0", "ACTIVE$0"], ["Reservation$1", "ACTIVE$0"], ["Notification$0", "SENT$0"], ["Notification$1", "SENT$0"]]`.
