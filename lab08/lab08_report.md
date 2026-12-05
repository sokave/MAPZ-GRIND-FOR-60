# Лабораторна робота №8

## Формальна специфікація та верифікація моделі в Alloy

**Студент:** Некрасов Артур Дмитрович, ІПЗ-23-3.  
**Предметна область:** система університетської бібліотеки.  
**Обраний фрагмент:** бронювання примірника та життєвий цикл сповіщення про бронювання.  

## 1. Мета

Перенести структурні обмеження бібліотеки та протокол сповіщення в Alloy, перевірити здійсненність моделі, збереження інваріанта, досяжність станів і умовну живучість. На підставі реальних контрприкладів визначити, які обмеження треба уточнити, та перевірити чутливість аналізу до навмисно вилученої передумови.

## 2. Вихідні дані та межі фрагмента


| Робота | Використаний результат |
|---|---|
| №1 | UC03 «Забронювати примірник», UC12 «Сповістити читача», правила читача й бронювання. |
| №2 | `Person`, `Reader`, `Librarian`, `LibraryCard`, `Catalogue`, `Edition`, `Copy`, `Reservation`, `Notification`; множинності, ліміт трьох активних резервів і правило одного активного резерву на примірник. |
| №4 | Атомарне збереження бронювання та повідомлення; фонове опрацювання після збереження. |
| №5 | Переходи T01–T12 сповіщення, пауза з неглибокою історією, повтор після помилки. |
| №6 | `NotificationWorker`, `DeliveryAttempt`, `MessageGateway`; запит `snapshot()`; три спроби на один виклик `process()`, після яких повідомлення може бути відкладене. |
| №7 | Модуль VDM-SL `LibraryNotice` і схема Z `DeliveryState`: `noticeOf`, `phase`, `attempts`, `retryAt`, `resumeTo`, інваріанти та контракти операцій. |

Статична модель містить дев'ять предметних сигнатур. `Person` є абстрактною, а `Reader` і `Librarian` — її підсигнатурами. `Administrator`, `Loan` та інтерфейс `Renewable` не потрібні для вибраних перевірок. Динамічна модель виділяє з цього фрагмента реєстрацію пари `Reservation`–`Notification` та поведінку повідомлення.

Alloy-модель не є повною реалізацією бібліотеки. Текст повідомлення, UUID, дати дії квитка, строк резерву 48 годин, позички та електронні файли залишаються поза цим фрагментом.

### 2.1. Словник відповідності

| Елемент попередніх моделей | Подання у №8 | Пояснення |
|---|---|---|
| `Reader` — `LibraryCard`, `1 / 0..1` | `Reader.card: lone LibraryCard` і зворотна множинність у факті | Квиток має одного власника; читач може ще не мати квитка. |
| `Catalogue` — `Edition`, `0..1 / 0..*` | `editions: set Edition`; для видання не більше одного каталогу | Видання може бути поза активним каталогом. |
| `Copy.state` | `state: one CopyState` | Значення `AVAILABLE`, `RESERVED`, `LOANED`, `WITHDRAWN` збережено з №2. |
| `Reservation.state` | `state: one ReservationState` | Значення `ACTIVE`, `CANCELLED`, `EXPIRED`, `FULFILLED` збережено з №2. |
| `Notification.state` | `MessageState`; у динаміці — `StatusOf(n)` | `PENDING`, `RETRY`, `SENT` збережено. Технічна фаза не підміняє бізнес-статус. |
| Карти `phase`, `attempts` у №7 | Поля `Notification.phase`, `Notification.attempts` | Реєстр `Registered` задає домен збережених повідомлень. |
| `noticeOf : ReservationId ↣ NoticeId` | `Reservation.noticeOf: lone Notification` та ін'єктивність в інваріанті | Атоми до реєстрації — потенційні ідентифікатори. Для збереженої пари зв'язок залишається однозначним. |
| `attempts = 0` / `attempts > 0` | `Zero` / `Positive` | Точний номер спроби свідомо абстраговано. |
| `retryAt > now` / `retryAt <= now` | `NotDue` / `Due` | Поріг повтору збережено; точну різницю в п'ять хвилин ця модель не вимірює. |
| Історія складеного стану з №5 | `resumeTo: lone PrepPhase` | Зберігається `Queued` або `Ready`; після відновлення історія очищується. |

Однакова назва `state` у трьох класах є допустимим перевантаженням поля Alloy: власник визначає тип. При читанні XML однойменні поля об'єднуються за кортежами, а не перезаписуються.

## 3. Середовище й спосіб перевірки

Використано офіційний Alloy Analyzer **6.2.0**, SAT-розв'язувач **Glucose** та Java:

```text
openjdk version "21.0.13.1" 2026-11-17
OpenJDK Runtime Environment (build 21.0.13.1+2-1-deb13u1-Debian)
OpenJDK 64-Bit Server VM (build 21.0.13.1+2-1-deb13u1-Debian, mixed mode, sharing)
```

Аналізатор запущено через його CLI. Для кожної моделі збережено оригінальний `receipt.json`, журнал і XML знайдених екземплярів. Таблиці й траси сформовано з цих даних. Параметр `-n` вмикає заборону арифметичного переповнення. Статичні команди використовують `5 Int` — діапазон −16…15, достатній для кардинальностей у межі 5. У динамічній моделі зазначено `4 Int`, але зростаючих числових лічильників немає.

Межа `for 2` означає до двох атомів кожної довільної предметної сигнатури; `one sig` задає окремі фіксовані значення. Темпоральні команди перевіряють траси-ласо до зазначеної кількості станів. Відсутність контрприкладу в такій області не є доведенням для довільних розмірів системи.

Відтворення з каталогу `lab08`:

```bash
python3 lab08_verify.py /path/to/org.alloytools.alloy.dist.jar
```

Потрібні Python 3.9+ без сторонніх пакетів, Java 17+ і офіційний JAR Alloy 6.2.0. За відсутності нативного Glucose можна використати `--solver sat4j`; результати екземплярів і час пошуку можуть відрізнятися. Повторний запуск оновлює результати й докази, які належать цій роботі.

## 4. Статична модель

### 4.1. Склад та обмеження

Використано три різні множинності полів: `one`, `lone`, `set`. Перелічувані типи задаються абстрактними сигнатурами та `one sig`.

| Факт | Зміст |
|---|---|
| `ReaderCardMultiplicity` | Кожен квиток належить рівно одному читачеві. |
| `CatalogueMultiplicity` | Видання належить не більше ніж одному активному каталогу. |
| `ReservationNotificationMultiplicity` | Сповіщення належить рівно одному бронюванню; у кожного бронювання є одне сповіщення. |
| `ActiveReservationUsesReservedCopy` | Активний резерв посилається на примірник у стані `RESERVED`. |
| `ReaderReservationLimit` | Читач має не більше трьох активних бронювань. |

Початкова модель є **діагностичною проєкцією графічних множинностей і вибраних правил №2**. Правило одного активного резерву на примірник навмисно залишено твердженням, щоб перевірити, чи випливає воно з уже записаних обмежень. Це правило вже присутнє в тексті №2, с. 10; контрприклад не означає, що автор попередньої роботи його не сформулював.

Файл: [lab08_model_static.als](lab08_model_static.als).

```alloy
// Lab 08. University library: a diagnostic structural model of Lab 02.
// UTF-8. Identifiers follow the English aliases used in the earlier reports.
module lab08_model_static

abstract sig Person {}
sig Reader extends Person { card: lone LibraryCard }
sig Librarian extends Person {}

sig LibraryCard {}
sig Catalogue { editions: set Edition }
sig Edition {}

abstract sig CopyState {}
one sig AVAILABLE, RESERVED, LOANED, WITHDRAWN extends CopyState {}
sig Copy {
  edition: one Edition,
  state: one CopyState
}

abstract sig ReservationState {}
one sig ACTIVE, CANCELLED, EXPIRED, FULFILLED extends ReservationState {}
sig Reservation {
  reader: one Reader,
  copy: one Copy,
  state: one ReservationState,
  notice: one Notification
}

abstract sig MessageState {}
one sig PENDING, RETRY, SENT extends MessageState {}
sig Notification { state: one MessageState }

// Reverse end of Reader "1" *-- "0..1" LibraryCard from Lab 02.
fact ReaderCardMultiplicity {
  all c: LibraryCard | one card.c
}

// An edition can be absent from the active catalogue; it is in at most one.
fact CatalogueMultiplicity {
  all e: Edition | lone editions.e
}

// Reverse end of Reservation "1" -- "1" Notification.
fact ReservationNotificationMultiplicity {
  all n: Notification | one notice.n
}

// These are selected snapshot rules, not the complete business specification.
fact ActiveReservationUsesReservedCopy {
  all r: Reservation | r.state = ACTIVE implies r.copy.state = RESERVED
}

fact ReaderReservationLimit {
  all p: Reader | #{r: Reservation | r.reader = p and r.state = ACTIVE} <= 3
}

pred ReservationWithNotification {
  some r: Reservation |
    r.state = ACTIVE and some r.reader.card
}

pred HistoryOfSameCopy {
  some disj r1, r2: Reservation |
    r1.copy = r2.copy and r1.reader = r2.reader and
    r1.state = ACTIVE and r2.state = EXPIRED
}

assert CardsAreNotShared {
  all disj a, b: Reader | no a.card & b.card
}

assert NotificationsAreNotShared {
  all disj a, b: Reservation | a.notice != b.notice
}

// Deliberately a hypothesis, not a fact: association multiplicities alone
// do not encode the rule from the Lab 02 text about active reservations.
assert NoDoubleActiveReservation {
  all c: Copy | lone r: Reservation |
    r.copy = c and r.state = ACTIVE
}

// Five Int bits cover all cardinalities in scope 5 without wraparound.
run ReservationWithNotification for 4 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 1 Reservation, exactly 1 Notification expect 1
run HistoryOfSameCopy for 5 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 2 Reservation, exactly 2 Notification expect 1
check CardsAreNotShared for 5 but 5 Int expect 0
check NotificationsAreNotShared for 5 but 5 Int expect 0
check NoDoubleActiveReservation for 5 but 5 Int expect 1

// Validation question, not a consequence of UML inheritance in general:
// extends intentionally chooses disjoint person subclasses in this fragment.
run StaffAlsoReader { some Reader & Librarian } for 3 but 5 Int expect 0
```

### 4.2. Здійсненність і перегляд екземплярів

`ReservationWithNotification` містить активне бронювання, примірник, сповіщення та читача з квитком. `HistoryOfSameCopy` містить два резерви того самого читача на той самий примірник: один активний, другий прострочений. Для кожної команди перераховано та прочитано **три різні екземпляри** — разом шість. Використано фіксовані кількості основних об'єктів, щоб різниця між екземплярами стосувалася зв'язків і статусів, а не лише зайвих невикористаних осіб.

Розшифрування всіх шести екземплярів наведено у [lab08_traces.md](lab08_traces.md). Зворотні зв'язки квитка та повідомлення однозначні, активний примірник має `RESERVED`, ліміт читача дотримано. Зв'язок видання з каталогом може бути відсутнім, що відповідає множинності `0..1`.

### 4.3. Структурний контрприклад та виправлення

`CardsAreNotShared` і `NotificationsAreNotShared` не мають контрприкладів у межі 5. Для `NoDoubleActiveReservation` отримано такий знімок:

| Бронювання | Читач | Примірник | Стан | Сповіщення |
|---|---|---|---|---|
| Reservation$0 | Reader$0 | Copy$0 | ACTIVE | Notification$1 |
| Reservation$1 | Reader$0 | Copy$0 | ACTIVE | Notification$0 |

Обидва активні резерви посилаються на один примірник, але мають окремі повідомлення. Ліміт трьох бронювань на читача не порушено. Отже, він і множинність `Copy "1" — "0..*" Reservation` не виключають подвійне активне бронювання: `0..*` охоплює всю історію, а не лише активні записи.

**Рішення:** явно додати відсутнє в діагностичному коді обмеження. Виправлений модуль імпортує початкову модель, додає правило й повторно перевіряє твердження. У ньому `check` дає `UNSAT`, а сценарій з історичним і активним резервом залишається здійсненним. Виправлення не забороняє історію бронювань.

Файл: [lab08_model_static_fixed.als](lab08_model_static_fixed.als).

```alloy
// Refinement of the diagnostic model after its structural counterexample.
module lab08_model_static_fixed
open lab08_model_static

fact ExclusiveActiveReservation {
  all c: Copy | lone r: Reservation | r.copy = c and r.state = ACTIVE
}

check NoDoubleActiveReservation for 5 but 5 Int expect 0
run FixedHistory { HistoryOfSameCopy } for 5 but 5 Int,
  exactly 1 Reader, exactly 1 Librarian, exactly 1 LibraryCard,
  exactly 1 Catalogue, exactly 1 Edition, exactly 1 Copy,
  exactly 2 Reservation, exactly 2 Notification expect 1
```

У цьому модулі перевірка унікальності прямо підтверджує додане обмеження. Її не слід трактувати як індуктивне доведення коректності транзакцій створення бронювання: такі операції не входять до обраної динамічної моделі сповіщення. Для подальших робіт структурним джерелом є саме виправлений модуль разом з імпортованими визначеннями; діагностичний модуль збережено для відтворення знахідки.

`StaffAlsoReader` очікувано не має екземпляра, оскільки `extends` у цій моделі робить `Reader` і `Librarian` неперетинними. Аналізатор повідомляє про завжди порожній перетин. Саме по собі успадкування UML не вимагає неперетинності підкласів: це вибране обмеження Alloy, яке треба підтвердити для реального бібліотекаря з читацьким квитком. За дозволеної сумісності ролей потрібна модель користувача з ролями або інша явно погоджена схема класифікації.

## 5. Динамічна модель

### 5.1. Стан та абстракція

Змінюються сім компонентів: `Registered`, `noticeOf`, `phase`, `attempts`, `retryAt`, `resumeTo`, `Environment.gatewayUp`. Початковий стан має порожні домени карт, як у №7. Сигнатури `Reservation` і `Notification` задають потенційні ідентифікатори; лише реєстрація робить їх збереженою парою.

Модель містить шість конкретних фаз: `Queued`, `Ready`, `Paused`, `WaitingResult`, `RetryWait`, `Sent`. Складений стан «Підготовка» представлений абстрактним `PrepPhase`, що охоплює `Queued` та `Ready`. Початковий псевдостан, H і кінцевий псевдостан не є додатковими довготривалими станами. `Sent` зберігається як термінальний запис, відповідно до №5.

`StatusOf(n)` відтворює проєкцію з №7: `Sent → SENT`, `RetryWait → RETRY`, інші фази збереженого повідомлення → `PENDING`. Ця відповідність визначена функцією; вона не є незалежною перевіркою окремого змінного статусу.

Лічильник абстраговано як `Zero`/`Positive`, а строк повтору — як `NotDue`/`Due`. Тому нескінченна послідовність невдалих повторів залишається можливою. Обмежений числовий лічильник, який переповнюється або блокує наступні спроби, міг би штучно прибрати таку поведінку й дати оманливий результат живучості. Натомість точне збільшення номера спроби, порівняння числового callback та рівність `retryAt = now + 5 хв` у №8 не доводяться; вони залишаються контрактами №5–7.

`Environment` є допоміжною моделлю оточення. `Down` охоплює відмову, втрату відповіді й тайм-аут. `Up` означає здоровий канал і сервіс, що приймають поточний коректний запит. Це сильніше за просту наявність мережевого з'єднання.

### 5.2. Відповідність операцій

| Предикат Alloy | Джерело | Передумова й основний ефект |
|---|---|---|
| `Register` | Атомарне збереження №4; `Register` №7; вхід T01 | Нові ідентифікатори; однозначний зв'язок, `Queued`, `Zero`. |
| `Prepare` | T02; `Prepare` №7 | `Queued` і коректний вміст → `Ready`. |
| `Pause` | T04; `Pause` №7 | Лише підготовка → `Paused`; запам'ятовується підстан. |
| `Resume` | T05; `Resume` №7 | Пауза → збережений підстан; історія очищується. |
| `Send` | T03, T11; `Send` №7 | `Ready` або повтор зі строком `Due` → `WaitingResult`; лічильник стає позитивним, строк очищується. |
| `RecordSuccess` | T07, T12; успішна гілка `RecordResult` | Поточна відповідь здорового сервісу → `Sent`. |
| `RecordFailure` | T08; невдала гілка `RecordResult` | Очікування → `RetryWait`; установлюється майбутній строк. |
| `RecordStale` | T09; застаріла гілка `RecordResult` | Застарілий callback у `WaitingResult` не змінює стан. |
| `Reschedule` | T10; `Reschedule` №7 | У `RetryWait` установлюється новий майбутній строк. |
| `Elapse` | Перевірка `now >= retryAt`; `awaitDue()` №6 | У режимі повтору строк із майбутнього стає досягнутим. |
| `GatewayChange` | Оточення операції `RecordResult` | Зміна доступності, без зміни повідомлень і резервів. |
| `Stutter` | Порожній крок, ігнорування недопустимих подій | Жодна змінна не змінюється. |

Отже, є дев'ять операцій протоколу, дві події оточення та порожній крок. Вісім операцій після реєстрації безпосередньо відповідають переходам або гілкам діаграми станів; `Send` покриває два переходи. `RecordStale` і `Stutter` мають однакову проєкцію на стан, тому за одним лише XML-знімком їх не можна розрізнити.

Кожна операція задає нові значення змінених компонентів та явні рівності для решти. Предикати `KeepProtocol` і `KeepEnvironment` збирають повторювані умови рамки. Значення інших повідомлень зберігаються повними рівностями карт, а не лише записом нового значення обраного об'єкта.

### 5.3. Перевірюваний інваріант

`Invariant` містить вісім умов. Вони зіставляються з №7 так:

| № | Умова | Відповідність №7 |
|---|---|---|
| І1 | `Registered = Reservation.noticeOf` | Домен фаз дорівнює діапазону `noticeOf`. |
| І2 | Кожне зареєстроване повідомлення має одного власника-бронювання | Ін'єктивність `noticeOf : inmap`. |
| І3 | Домен `phase` дорівнює `Registered` | Частина інваріанта доменів. |
| І4 | Домен `attempts` дорівнює `Registered` | `dom attempts = dom phase`. |
| І5 | `retryAt` задано рівно для `RetryWait` | Умова домену строків повтору. |
| І6 | `resumeTo` задано рівно для `Paused` | Умова домену історії. |
| І7 | У `WaitingResult`, `RetryWait`, `Sent` спроби позитивні | Відповідна умова інваріанта №7. |
| І8 | У підготовці та паузі спроби дорівнюють нулю | Відповідна умова інваріанта №7. |

Скінченність множин із Z забезпечена областю Alloy. Інваріант записано предикатом і перевірено через `assert Safety`; його немає серед фактів, що обмежують траси. Тому аналізатор може знайти його порушення в мутаційному експерименті.

Файл: [lab08_model_dynamic.als](lab08_model_dynamic.als).

```alloy
// Lab 08. Finite abstraction of the Lab 07 LibraryNotice VDM-SL module.
// attempts: 0 / positive; retryAt: future / due. No bounded growing counter
// or absolute clock is used: a forever-failing retry cycle remains possible.
module lab08_model_dynamic

abstract sig Phase {}
abstract sig PrepPhase extends Phase {}
one sig Queued, Ready extends PrepPhase {}
one sig Paused, WaitingResult, RetryWait, Sent extends Phase {}
abstract sig MessageState {}
one sig PENDING, RETRY, SENT extends MessageState {}

abstract sig AttemptClass {}
one sig Zero, Positive extends AttemptClass {}
abstract sig DueState {}
one sig NotDue, Due extends DueState {}
abstract sig Payload {}
one sig Valid, Invalid extends Payload {}
abstract sig Availability {}
one sig Down, Up extends Availability {}

sig Reservation { var noticeOf: lone Notification }
sig Notification {
  payload: one Payload,
  var phase: lone Phase,
  var attempts: lone AttemptClass,
  var retryAt: lone DueState,
  var resumeTo: lone PrepPhase
}
var sig Registered in Notification {}
one sig Environment { var gatewayUp: one Availability }

// The business status is derived exactly as StatusOf in Lab 07.
fun StatusOf[n: Notification]: lone MessageState {
  n not in Registered => none else
    (n.phase = Sent => SENT else (n.phase = RetryWait => RETRY else PENDING))
}

pred KeepEnvironment { Environment.gatewayUp' = Environment.gatewayUp }
pred KeepProtocol {
  Registered' = Registered
  noticeOf' = noticeOf
  phase' = phase
  attempts' = attempts
  retryAt' = retryAt
  resumeTo' = resumeTo
}

fact Initial {
  no Registered
  no noticeOf
  no phase
  no attempts
  no retryAt
  no resumeTo
  Environment.gatewayUp = Down
}

pred Register[r: Reservation, n: Notification] {
  no r.noticeOf
  n not in Registered
  Registered' = Registered + n
  noticeOf' = noticeOf + r -> n
  phase' = phase + n -> Queued
  attempts' = attempts + n -> Zero
  retryAt' = retryAt
  resumeTo' = resumeTo
  KeepEnvironment
}

pred Prepare[n: Notification] {
  n in Registered
  n.phase = Queued
  n.payload = Valid
  phase' = phase ++ n -> Ready
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  resumeTo' = resumeTo
  KeepEnvironment
}

pred Pause[n: Notification] {
  n in Registered
  n.phase in PrepPhase // MUTATION_TARGET: pause is preparation-only.
  phase' = phase ++ n -> Paused
  resumeTo' = resumeTo ++ n -> (n.phase = Ready => Ready else Queued)
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  KeepEnvironment
}

pred Resume[n: Notification] {
  n in Registered
  n.phase = Paused
  some n.resumeTo
  phase' = phase ++ n -> n.resumeTo
  resumeTo' = resumeTo - n -> PrepPhase
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  KeepEnvironment
}

pred Send[n: Notification] {
  n in Registered
  n.phase = Ready or (n.phase = RetryWait and n.retryAt = Due)
  phase' = phase ++ n -> WaitingResult
  attempts' = attempts ++ n -> Positive
  retryAt' = retryAt - n -> DueState
  Registered' = Registered
  noticeOf' = noticeOf
  resumeTo' = resumeTo
  KeepEnvironment
}

// Up abstracts a healthy gateway that accepts the current valid request.
// Result processing is still subject to the worker fairness assumptions.
pred RecordSuccess[n: Notification] {
  n in Registered
  n.phase = WaitingResult
  Environment.gatewayUp = Up
  phase' = phase ++ n -> Sent
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  retryAt' = retryAt
  resumeTo' = resumeTo
  KeepEnvironment
}

// Down includes rejection, transport failure and a timeout from Lab 05.
pred RecordFailure[n: Notification] {
  n in Registered
  n.phase = WaitingResult
  Environment.gatewayUp = Down
  phase' = phase ++ n -> RetryWait
  retryAt' = retryAt ++ n -> NotDue
  Registered' = Registered
  noticeOf' = noticeOf
  attempts' = attempts
  resumeTo' = resumeTo
  KeepEnvironment
}

// The callback's equality/inequality to the current attempt is abstracted
// as an input event; numeric attempt identifiers are not checked here.
pred RecordStale[n: Notification] {
  n in Registered
  n.phase = WaitingResult
  KeepProtocol
  KeepEnvironment
}

pred Reschedule[n: Notification] {
  n in Registered
  n.phase = RetryWait
  retryAt' = retryAt ++ n -> NotDue
  Registered' = Registered
  noticeOf' = noticeOf
  phase' = phase
  attempts' = attempts
  resumeTo' = resumeTo
  KeepEnvironment
}

// Relative time abstraction: now < retryAt becomes now >= retryAt.
pred Elapse[n: Notification] {
  n in Registered
  n.phase = RetryWait
  n.retryAt = NotDue
  retryAt' = retryAt ++ n -> Due
  Registered' = Registered
  noticeOf' = noticeOf
  phase' = phase
  attempts' = attempts
  resumeTo' = resumeTo
  KeepEnvironment
}

pred GatewayChange {
  Environment.gatewayUp' = Availability - Environment.gatewayUp
  KeepProtocol
}

pred Stutter {
  KeepProtocol
  KeepEnvironment
}

fact Behavior {
  always (
    Stutter or GatewayChange or
    (some r: Reservation, n: Notification | Register[r, n]) or
    (some n: Notification |
      Prepare[n] or Pause[n] or Resume[n] or Send[n] or
      RecordSuccess[n] or RecordFailure[n] or RecordStale[n] or
      Reschedule[n] or Elapse[n])
  )
}

// These are assertions to be verified, never facts constraining the traces.
// They translate Lab 07's map domains, injection and zero/positive counts.
pred Invariant {
  Registered = Reservation.noticeOf
  all n: Registered | one noticeOf.n
  {n: Notification | some n.phase} = Registered
  {n: Notification | some n.attempts} = Registered
  {n: Notification | some n.retryAt} = {n: Registered | n.phase = RetryWait}
  {n: Notification | some n.resumeTo} = {n: Registered | n.phase = Paused}
  all n: Registered |
    n.phase in WaitingResult + RetryWait + Sent implies n.attempts = Positive
  all n: Registered |
    n.phase in PrepPhase + Paused implies n.attempts = Zero
}

pred EventuallySent {
  all n: Notification | always (
    n in Registered and n.payload = Valid implies eventually n.phase = Sent
  )
}

// Operational progress assumptions; none assumes Sent or successful delivery.
pred WorkerFairness {
  all n: Notification {
    always (n.phase = Queued and n.payload = Valid implies eventually n.phase = Ready)
    always (n.phase = Paused implies eventually n.phase in PrepPhase)
    always (n.phase = Ready implies eventually n.phase = WaitingResult)
    always (n.phase = RetryWait implies eventually n.phase = WaitingResult)
    always (n.phase = WaitingResult implies eventually n.phase != WaitingResult)
  }
}

// A separate assumption about the environment, independent of the target state.
pred ServiceRecovers { eventually always Environment.gatewayUp = Up }

pred FullScenario {
  some n: Notification | eventually (
    n.phase = Ready and eventually (
      n.phase = Paused and eventually (
        n.phase = Ready and eventually (
          n.phase = WaitingResult and eventually (
            n.phase = RetryWait and n.retryAt = NotDue and eventually (
              n.phase = RetryWait and n.retryAt = Due and eventually n.phase = Sent
            )
          )
        )
      )
    )
  )
}

assert Safety { always Invariant }
assert SentIsTerminal {
  always (all n: Notification | n.phase = Sent implies n.phase' = Sent)
}
assert RetryRespectsDeadline {
  always (all n: Notification |
    n.phase = RetryWait and n.phase' = WaitingResult implies n.retryAt = Due)
}
assert HistoryIsRestored {
  always (all n: Notification |
    n.phase = Paused and n.phase' in PrepPhase implies n.phase' = n.resumeTo)
}
assert ReservationPersists {
  always (all r: Reservation | some r.noticeOf implies r.noticeOf' = r.noticeOf)
}
assert DeliveryWithoutAssumptions { EventuallySent }
assert DeliveryWithWorkers { WorkerFairness implies EventuallySent }
assert DeliveryAfterRecovery { (WorkerFairness and ServiceRecovers) implies EventuallySent }

// COMMANDS
check Safety for 2 but 4 Int, 12 steps expect 0
run ReachQueued { eventually some n: Notification | n.phase = Queued } for 2 but 4 Int, 8 steps expect 1
run ReachReady { eventually some n: Notification | n.phase = Ready } for 2 but 4 Int, 8 steps expect 1
run ReachPaused { eventually some n: Notification | n.phase = Paused } for 2 but 4 Int, 8 steps expect 1
run ReachWaitingResult { eventually some n: Notification | n.phase = WaitingResult } for 2 but 4 Int, 8 steps expect 1
run ReachRetryWait { eventually some n: Notification | n.phase = RetryWait } for 2 but 4 Int, 8 steps expect 1
run ReachSent { eventually some n: Notification | n.phase = Sent } for 2 but 4 Int, 8 steps expect 1
run RestoreQueued {
  some n: Notification | eventually (
    n.phase = Paused and n.resumeTo = Queued and n.phase' = Queued)
} for 2 but 4 Int, 8 steps expect 1
run RestoreReady {
  some n: Notification | eventually (
    n.phase = Paused and n.resumeTo = Ready and n.phase' = Ready)
} for 2 but 4 Int, 8 steps expect 1
run FullScenario for 2 but 4 Int, 14 steps expect 1
check SentIsTerminal for 2 but 4 Int, 10 steps expect 0
check RetryRespectsDeadline for 2 but 4 Int, 10 steps expect 0
check HistoryIsRestored for 2 but 4 Int, 10 steps expect 0
check ReservationPersists for 2 but 4 Int, 10 steps expect 0
check DeliveryWithoutAssumptions for 1 but 4 Int, 8 steps expect 1
check DeliveryWithWorkers for 1 but 4 Int, 10 steps expect 1
check DeliveryAfterRecovery for 2 but 4 Int, 12 steps expect 0
run FairSuccessfulRun {
  WorkerFairness and ServiceRecovers and
  eventually (some n: Registered | n.payload = Valid and n.phase = Sent)
} for 2 but 4 Int, 12 steps expect 1
```

## 6. Результати перевірок

Нижче наведено фактичні результати всіх **27 команд**. `SAT` для `run` означає екземпляр, для `check` — контрприклад. `UNSAT` для `check` означає відсутність контрприкладу в указаній області. Значення `expect 1` у негативних експериментах є свідомо очікуваним результатом.

| № | Властивість | Вид | Команда | Межа | Результат | Висновок |
|---|---|---|---|---|---|---|
| 1 | Резерв зі сповіщенням | Здійсненність | `static: run ReservationWithNotification` | 4; 5 Int; exactly за кодом | SAT — екземпляр | Прочитано три екземпляри; модель непорожня. |
| 2 | Історія бронювань | Здійсненність | `static: run HistoryOfSameCopy` | 5; 5 Int; exactly за кодом | SAT — екземпляр | Активний і прострочений резерви сумісні. |
| 3 | Єдиний власник квитка | Структурна | `static: check CardsAreNotShared` | 5; 5 Int | UNSAT — контрприкладу немає | Спільного квитка не знайдено. |
| 4 | Однозначність сповіщення | Структурна | `static: check NotificationsAreNotShared` | 5; 5 Int | UNSAT — контрприкладу немає | Спільного повідомлення не знайдено. |
| 5 | Один активний резерв на примірник | Структурна | `static: check NoDoubleActiveReservation` | 5; 5 Int | SAT — контрприклад | Потрібне явне обмеження активних записів. |
| 6 | Сумісність ролей | Валідація | `static: run StaffAlsoReader` | 3; 5 Int | UNSAT — екземпляра немає | Обране extends виключає суміщення; потрібне рішення замовника. |
| 7 | Унікальність після уточнення | Структурна | `static_fixed: check NoDoubleActiveReservation` | 5; 5 Int | UNSAT — контрприкладу немає | Додане правило виключає дублювання. |
| 8 | Здійсненність уточнення | Здійсненність | `static_fixed: run FixedHistory` | 5; 5 Int; exactly за кодом | SAT — екземпляр | Виправлення зберегло історичний сценарій. |
| 9 | Збереження восьми умов інваріанта | Безпека | `dynamic: check Safety` | 2; 4 Int; до 12 станів | UNSAT — контрприкладу немає | Порушень у заданій області не знайдено. |
| 10 | Досяжність Queued | Досяжність | `dynamic: run ReachQueued` | 2; 4 Int; до 8 станів | SAT — екземпляр | Стан досяжний із порожнього реєстру. |
| 11 | Досяжність Ready | Досяжність | `dynamic: run ReachReady` | 2; 4 Int; до 8 станів | SAT — екземпляр | Стан досяжний із порожнього реєстру. |
| 12 | Досяжність Paused | Досяжність | `dynamic: run ReachPaused` | 2; 4 Int; до 8 станів | SAT — екземпляр | Стан досяжний із порожнього реєстру. |
| 13 | Досяжність WaitingResult | Досяжність | `dynamic: run ReachWaitingResult` | 2; 4 Int; до 8 станів | SAT — екземпляр | Стан досяжний із порожнього реєстру. |
| 14 | Досяжність RetryWait | Досяжність | `dynamic: run ReachRetryWait` | 2; 4 Int; до 8 станів | SAT — екземпляр | Стан досяжний із порожнього реєстру. |
| 15 | Досяжність Sent | Досяжність | `dynamic: run ReachSent` | 2; 4 Int; до 8 станів | SAT — екземпляр | Стан досяжний із порожнього реєстру. |
| 16 | Відновлення Queued через H | Досяжність | `dynamic: run RestoreQueued` | 2; 4 Int; до 8 станів | SAT — екземпляр | Історія черги відновлюється. |
| 17 | Відновлення Ready через H | Досяжність | `dynamic: run RestoreReady` | 2; 4 Int; до 8 станів | SAT — екземпляр | Історія готовності відновлюється. |
| 18 | Підготовка, пауза, невдача й успішний повтор | Сценарій | `dynamic: run FullScenario` | 2; 4 Int; до 14 станів | SAT — екземпляр | Повний сценарій здійсненний. |
| 19 | Термінальність Sent | Безпека | `dynamic: check SentIsTerminal` | 2; 4 Int; до 10 станів | UNSAT — контрприкладу немає | Завершене повідомлення не повертається в обробку. |
| 20 | Повтор лише після строку | Безпека | `dynamic: check RetryRespectsDeadline` | 2; 4 Int; до 10 станів | UNSAT — контрприкладу немає | Раннього повтору не знайдено. |
| 21 | Збереження історії паузи | Безпека | `dynamic: check HistoryIsRestored` | 2; 4 Int; до 10 станів | UNSAT — контрприкладу немає | Відновлюється саме збережений підстан. |
| 22 | Збереження зв’язку бронювання | Безпека | `dynamic: check ReservationPersists` | 2; 4 Int; до 10 станів | UNSAT — контрприкладу немає | Обробка повідомлення не видаляє пару. |
| 23 | Живучість без припущень | Живучість | `dynamic: check DeliveryWithoutAssumptions` | 1; 4 Int; до 8 станів | SAT — контрприклад | Контрприклад: вічна черга. |
| 24 | Живучість зі справедливим воркером | Живучість | `dynamic: check DeliveryWithWorkers` | 1; 4 Int; до 10 станів | SAT — контрприклад | Контрприклад: нескінченні відмови шлюзу. |
| 25 | Живучість після відновлення шлюзу | Умовна живучість | `dynamic: check DeliveryAfterRecovery` | 2; 4 Int; до 12 станів | UNSAT — контрприкладу немає | Контрприкладу в заданій області немає. |
| 26 | Сумісність припущень | Здійсненність | `dynamic: run FairSuccessfulRun` | 2; 4 Int; до 12 станів | SAT — екземпляр | Існує коректне повідомлення, яке досягає Sent. |
| 27 | Вилучена передумова Pause | Мутація / безпека | `mutant: check Safety` | 2; 4 Int; до 8 станів | SAT — контрприклад | Контрприклад: Paused із Positive; порушення І8. |

Точні області, включно з `exactly`, збережено у [lab08_results.md](lab08_results.md); машинні результати та SHA-256 моделей — у [lab08_results.json](lab08_results.json). У [lab08_evidence](lab08_evidence/) є журнали, оригінальні квитанції аналізатора та XML екземплярів.

### 6.1. Безпека, досяжність і повний сценарій

`Safety` не має контрприкладів для до двох бронювань і двох повідомлень у трасах до 12 станів. Окремо перевірено незмінність `Sent`, заборону раннього повтору, відновлення історії та збереження зв'язку з бронюванням.

Шість команд `Reach...` знаходять усі конкретні фази. Складений стан `PrepPhase` досяжний через обидва підстани. `RestoreQueued` і `RestoreReady` знаходять обидва варіанти повернення через H. Знайдено також повний сценарій підготовки, паузи, першої невдалої спроби, очікування строку й успішного повтору:

| Стан | Повідомлення | Фаза | Спроби | Строк | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | `Notification$0` | — | — | — | — | Down |
| 1 | `Notification$0` | Queued | Zero | — | — | Down |
| 2 | `Notification$0` | Ready | Zero | — | — | Down |
| 3 | `Notification$0` | Paused | Zero | — | Ready | Down |
| 4 | `Notification$0` | Ready | Zero | — | — | Down |
| 5 | `Notification$0` | WaitingResult | Positive | — | — | Down |
| 6 | `Notification$0` | RetryWait | Positive | NotDue | — | Down |
| 7 | `Notification$0` | RetryWait | Positive | Due | — | Down |
| 8 | `Notification$0` | WaitingResult | Positive | — | — | Down |
| 9 | `Notification$0` | WaitingResult | Positive | — | — | Up |
| 10 | `Notification$0` | Sent | Positive | — | — | Up |

Після стану 10 траса повертається до стану **10**.

Ці позитивні запуски перевіряють здійсненність; `FairSuccessfulRun` окремо показує, що припущення живучості сумісні з реєстрацією коректного повідомлення та його завершенням.

### 6.2. Живучість без припущень

Цільова властивість: **кожне зареєстроване повідомлення з коректним вмістом колись досягає `Sent`**. Вона не стосується повідомлень із некоректним вмістом, які `Prepare` відхиляє.

Без припущень отримано контрприклад:

| Стан | Повідомлення | Фаза | Спроби | Строк | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | `Notification$0` | — | — | — | — | Down |
| 1 | `Notification$0` | Queued | Zero | — | — | Down |

Після стану 1 траса повертається до стану **1**.

Після реєстрації дозволено нескінченно виконувати порожній крок. Сам сигнал на фонове опрацювання з №4 не є гарантією, що воркер його обробить.

### 6.3. Справедливість воркера

Предикат `WorkerFairness` вимагає таких властивостей прогресу для кожного повідомлення:

1. Коректне повідомлення в черзі зрештою готується.
2. Пауза зрештою закінчується поверненням у підготовку.
3. Готове повідомлення зрештою починає спробу.
4. Повідомлення в очікуванні повтору зрештою починає нову спробу: час спливає, перепланування не відкладає її без кінця, планувальник запускає воркер знову.
5. Поточна спроба зрештою отримує результат або тайм-аут і залишає `WaitingResult`.

Це припущення про реалізацію планувальника, керування паузами та обробку відповідей. Вони не випливають автоматично з безпеки протоколу. Жодне з них не містить `Sent` або твердження про успішну доставку.

Ліміт трьох спроб у №6 стосується одного виклику `process()`. Наступний виклик може продовжити повтори. Для справедливості потрібні повторні запуски після `DEFERRED`, а не збільшення цього локального бюджету.

Навіть за `WorkerFairness` живучість хибна:

| Стан | Повідомлення | Фаза | Спроби | Строк | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | `Notification$0` | — | — | — | — | Down |
| 1 | `Notification$0` | Queued | Zero | — | — | Down |
| 2 | `Notification$0` | Ready | Zero | — | — | Down |
| 3 | `Notification$0` | WaitingResult | Positive | — | — | Down |
| 4 | `Notification$0` | RetryWait | Positive | NotDue | — | Down |
| 5 | `Notification$0` | RetryWait | Positive | Due | — | Down |

Після стану 5 траса повертається до стану **3**.

Воркер діє, строки настають, але шлюз залишається несправним. Цикл містить повторні спроби, кожна з яких завершується відмовою. Збереження інваріанта при цьому не порушене.

### 6.4. Відновлення оточення

Додано окреме припущення:

```alloy
pred ServiceRecovers { eventually always Environment.gatewayUp = Up }
```

Воно означає, що після деякого моменту канал і шлюз стабільно приймають коректні запити. Це умовна гарантія для усувних технічних збоїв: потрібні справні налаштування, коректний адресат, доступність провайдера й відсутність постійної відмови. Для остаточно некоректного адресата чи довічно недоступного сервісу це припущення не виконується; таку політику має визначити замовник окремо.

`DeliveryAfterRecovery` перевіряє імплікацію `(WorkerFairness and ServiceRecovers) implies EventuallySent`. Для межі 2 та 12 станів контрприкладів немає. `FairSuccessfulRun` знаходить непорожній приклад із тими самими припущеннями. Отже, результат не пояснюється суперечливістю припущень.

Це не гарантія прочитання листа користувачем і не доказ фізичної одноразової доставки. `SENT` у №5–7 означає приймання шлюзом, а ідемпотентність транспорту залишається окремим контрактом.

## 7. Мутаційний експеримент

Із `Pause` вилучено лише перевірювану передумову:

```diff
-  n.phase in PrepPhase // MUTATION_TARGET: pause is preparation-only.
+  // MUTATED: the preparation-only Pause guard was removed.
```

Початковий стан, операції, інваріант і решта передумов збережені. Назву модуля змінено відповідно до нового файла; у мутанті залишено одну команду `check Safety ... expect 1`. Файл [lab08_model_mutant.als](lab08_model_mutant.als) автоматично відтворюється скриптом, що перевіряє наявність рівно одного маркера мутації.

Отримано фактичну трасу:

| Стан | Повідомлення | Фаза | Спроби | Строк | Історія | Шлюз |
|---|---|---|---|---|---|---|
| 0 | `Notification$1` | — | — | — | — | Down |
| 1 | `Notification$1` | Queued | Zero | — | — | Down |
| 2 | `Notification$1` | Ready | Zero | — | — | Down |
| 3 | `Notification$1` | WaitingResult | Positive | — | — | Down |
| 4 | `Notification$1` | Paused | Positive | — | Queued | Down |

Після стану 4 траса повертається до стану **4**.

Після початку спроби `attempts = Positive`. Без охоронної умови `Pause` допускається з `WaitingResult` і переводить повідомлення в `Paused`, зберігаючи позитивний лічильник. Порушено умову І8: у паузі до першого надсилання має бути нуль спроб. Це відповідає забороні паузи активного запиту в №5, с. 7.

Таким чином, перевірка безпеки реагує на конкретну втрату передумови. Якщо додати `Invariant` до фактів, цей експеримент утратив би сенс: помилкова траса була б заборонена самою перевірюваною властивістю.

## 8. Узгодженість із попередніми моделями

Нижче розрізняються справжні прогалини, свідомі абстракції та рішення, яких бракує від замовника. Позначення «свідоме спрощення» не означає помилку попередньої роботи.

| № | Моделі й розбіжність | Тип | Підтвердження | Рішення |
|---|---|---|---|---|
| У1 | Графічна множинність `Copy–Reservation` у №2 охоплює всю історію; сама вона не виражає унікальності активного резерву. Текст №2 цю унікальність уже містить. | Дефект неповноти початкової діагностичної проєкції | `NoDoubleActiveReservation`: два `ACTIVE` для одного `Copy`. | Правило перенесено у `lab08_model_static_fixed.als`. Додати відповідну примітку/OCL до спільної діаграми класів. |
| У2 | `Reader` і `Librarian` в Alloy через `extends` неперетинні; ролі однієї фізичної людини можуть суміщатися. UML-успадкування саме по собі цього не вирішує. | Питання до замовника | `StaffAlsoReader` не має екземпляра; є попередження аналізатора про порожній перетин. | Погодити сумісність ролей. Якщо вона потрібна, перейти до ролей користувача та уточнити всі проєкції. |
| У3 | Початкова №2 має для `Notification` лише `send()` і `scheduleRetry()`; №5–7 використовують також підготовку, паузу, відновлення, фіксацію результату й знімок. №6 прямо позначає ці доповнення. | Дефект узгодженості загальної моделі класів | №6, с. 8–10; таблиця відповідності операцій №8. | Внести вже описані в №5–7 контракти у спільну №2 та `glossary.md`; зберегти відмінність команди надсилання і факту успіху. |
| У4 | У №4 сигнал запускає фонову обробку, а №6 обмежує лише один запуск воркера. Цього недостатньо для безумовного завершення. | Питання до замовника та реалізації планувальника | Ласо `Queued` без справедливості; нескінченні відмови за справедливості лише воркера. | Зафіксувати політику пауз, повторних запусків і відмов; гарантію живучості формулювати умовно з явним контрактом оточення. |
| У5 | У №7 `attempts : nat`, а в Alloy — `Zero/Positive`. | Свідоме спрощення | Достатньо для І7–І8 та знайденої мутації. | Зберегти точний лічильник у VDM і майбутньому коді; не переносити двозначну абстракцію в реалізацію. |
| У6 | У №5–7 строк є абсолютним часом і задається через `now + 5`; у №8 — `NotDue/Due`. | Свідоме спрощення | Перевірено заборону повтору до `Due`, але не точні п'ять хвилин. | Зберегти часові контракти №7; перевірити граничні хвилини в окремих тестах реалізації. |
| У7 | Статична асоціація збережених `Reservation–Notification` має `1:1`; динамічні потенційні ідентифікатори до реєстрації не мають зв'язку. | Свідоме спрощення рівня життєвого циклу | Порожні карти спочатку; інваріант однозначності після `Register`. | У словнику розрізняти потенційний ідентифікатор і збережений запис; не послаблювати `1:1` для збережених пар. |
| У8 | №6 містить `DeliveryAttempt`, кореляцію `(id, a)` і шлюз; у №8 callback представлено категоріями поточного/застарілого результату. | Свідоме спрощення | `RecordStale` зберігає стан; точні числові номери callback не входять до області аналізу. | Зберегти числові перевірки й життєвий цикл адаптера з №6–7; не приписувати Alloy доведення ідемпотентності мережевої доставки. |

У3 вже відома з №6; у №8 вона простежена до операцій Alloy, а не видана за нову знахідку аналізатора. У1 виправлена в окремій структурній проєкції. Решта рішень задокументована для подальшого узгодження спільних моделей та генерації коду.

## 9. Протокол використання ШІ

ШІ використано для побудови моделей бібліотеки в Alloy, підготовки перевірок і пояснення результатів. Запропоновано явно задати правило, що один примірник не може мати два активні бронювання. Це уточнення застосовано, оскільки самі зв’язки між класами не забезпечують такого обмеження. Також визначено умови, за яких сповіщення зрештою буде надіслане: воркер продовжує обробку, а зовнішній сервіс відновлює роботу. Для перевірки чутливості моделі навмисно прибрано передумову паузи — аналізатор знайшов порушення інваріанта. Усі моделі та очікувані результати перевірено в Alloy Analyzer.

**Фактично збіглися 27 із 27 очікуваних результатів.** Це охоплює і позитивні перевірки, і навмисно хибні гіпотези з контрприкладами. Скрипт та журнали дають змогу перевірити твердження про виконання незалежно від тексту, створеного ШІ. Особистий захист і відповіді на запитання викладача виконуються студентом.

## 10. Висновки

1. Самих множинностей діаграми класів недостатньо для обмеження активних записів. Контрприклад виявив різницю між історією бронювань і поточною унікальністю; явне правило усунуло її, зберігши коректний історичний сценарій.
2. Автоматична перевірка охопила всі змодельовані операції та їхні чергування з оточенням у заданій області. У №7 вручну розглядалися окремі обов'язки доведення; тут відсутність порушень інваріанта перевірено інструментально для всіх допустимих трас у межах аналізу.
3. Безпека і живучість потребують різних аргументів. Коректний протокол допускає нескінченні відмови. Для завершення потрібні справедливість обробки та явно обмежена модель відмов оточення.
4. Мутація показала, що передумова паузи має зміст: її вилучення призводить до досяжного порушення інваріанта, яке аналізатор знаходить.
5. Межі висновків зафіксовані: не доведено властивості довільної кількості об'єктів, точні часові інтервали, точні номери callback, читання листа адресатом чи одноразову фізичну доставку.

## 11. Відповіді на питання для самоконтролю

1. **Верифікація і валідація.** Верифікація перевіряє властивості побудованої моделі; валідація — відповідність потрібному бізнесу. Перевірка інваріанта є верифікацією, питання про сумісність ролей бібліотекаря й читача — валідацією.
2. **Зворотна множинність композиції.** `Reader.card: lone LibraryCard` обмежує кількість квитків читача, але не кількість власників квитка. Другий кінець задає `all c: LibraryCard | one card.c`.
3. **Порожній крок.** Потрібний для нескінченних трас та періодів без подій. Без нього, наприклад, термінальний `Sent` міг би зробити продовження траси неможливим.
4. **Контрприклади.** Безпеку спростовує досяжний поганий стан; живучість — нескінченна траса-ласо, у циклі якої ціль не настає.
5. **Справедливість.** Це припущення про прогрес дозволених дій та оточення. Без нього можливий вічний порожній крок у черзі.
6. **Мутація.** Контрольована втрата передумови перевіряє, чи здатне твердження виявити відповідну помилку. Тут виявлено паузу після початку спроби.
7. **Зв'язок із №7.** Збереження інваріантів карт перевірено для скінченної абстракції всіх операцій. Точний час і арифметика спроб залишилися поза цією абстракцією.

## 12. Склад файлів і джерела

- [lab08_model_static.als](lab08_model_static.als) — початкова діагностична структура.
- [lab08_model_static_fixed.als](lab08_model_static_fixed.als) — уточнення з правилом унікальності активного резерву; імпортує попередній файл.
- [lab08_model_dynamic.als](lab08_model_dynamic.als) — динаміка, інваріант і темпоральні перевірки.
- [lab08_model_mutant.als](lab08_model_mutant.als) — одна навмисно вилучена передумова.
- [lab08_verify.py](lab08_verify.py) — відтворення всіх запусків.
- [lab08_results.md](lab08_results.md), [lab08_results.json](lab08_results.json) — таблиці й машинний протокол.
- [lab08_traces.md](lab08_traces.md), [lab08_trace_data.json](lab08_trace_data.json) — розшифрування екземплярів і трас із XML.
- [lab08_evidence](lab08_evidence/) — оригінальні журнали, квитанції й XML.

Використані матеріали:

1. Надані методичні вказівки «Лабораторна робота №8. Формальна специфікація та верифікація моделі в Alloy» та статичний/динамічний приклади викладача.
2. «Рекомендації до лабораторних МАПЗ».
3. AlloyTools. [Офіційний сайт та документація Alloy 6](https://alloytools.org/), [Alloy 6.2.0](https://github.com/AlloyTools/org.alloytools.alloy/releases/tag/v6.2.0).
