# Словник університетської бібліотеки

[Предметні типи](coursework/models/lab02_classes.puml) та [серверні контракти](coursework/models/lab02_contracts.puml) наведені у порядку оголошення. Для технічних типів показано операції, потрібні у взаємодіях.

| Тип | Значення | Атрибути | Операції |
| --- | --- | --- | --- |
| Person | Загальні дані особи | `#id: UUID` `#fullName: String` `#email: String` `#roles: Set<Role>` | `contacts(): String` `updateEmail(mail: String): void` |
| Reader | Права й ліміти читача | `-joinedOn: Date` `-blocked: Boolean` `-reservationLimit: Integer = 3` `-loanLimit: Integer = 5` | `eligible(on: Date): Boolean` `reserve(c: Copy): Reservation` `download(e: Edition): Bytes` |
| Librarian | Видача та повернення | `-staffCode: String` `-desk: String` `-active: Boolean` | `issue(r: Reader, c: Copy): Loan` `acceptReturn(l: Loan): void` |
| Administrator | Керування особами за UUID | `-login: String` `-accessLevel: Integer` `-active: Boolean` `-directory: Map<UUID, Person>` | `updatePerson(p: Person): void` `setRoles(p: Person, rs: Set<Role>): void` `block(r: Reader, value: Boolean): void` |
| LibraryCard | Квиток одного читача | `-number: String` `-validUntil: Date` `-status: CardStatus` | `isValid(on: Date): Boolean` `block(): void` |
| Catalogue | Пошук серед видань | `-id: UUID` `-title: String` `-updatedAt: DateTime` | `search(q: String): List<Edition>` `add(e: Edition): void` `update(e: Edition): void` |
| Edition | Бібліографічний опис | `-id: UUID` `-title: String` `-author: String` `-keywords: Set<String>` `-fileUrl: URI [0..1]` `-downloadAllowed: Boolean` | `describe(): String` `download(): Bytes` |
| Copy | Інвентарна одиниця | `-inventoryNo: String` `-state: CopyState` `-location: String` `-circulating: Boolean` | `isAvailable(): Boolean` `setState(s: CopyState): void` |
| Reservation | Резерв на 48 годин | `-id: UUID` `-createdAt: DateTime` `-expiresAt: DateTime` `-state: ReservationState` | `confirm(): Boolean` `cancel(): void` `expire(now: DateTime): void` `fulfill(loan: Loan): void` |
| Loan | Видача до визначеної дати | `-id: UUID` `-issuedOn: Date` `-dueOn: Date` `-returnedOn: Date [0..1]` `-renewals: Integer = 0` | `canRenew(on: Date): Boolean` `renew(days: Integer): Boolean` `close(on: Date): void` |
| Notification | Стан доставки підтвердження | `-id: UUID` `-recipient: String` `-text: String` `+/state: MessageState` `-phase: NotificationPhase` `-resumeTo: NotificationPhase [0..1]` `-prepared: Boolean` `-awaiting: Boolean` `-finished: Boolean` `-clock: Clock` `-attempts: long = 0` `-retryAt: DateTime [0..1]` `-dispatcher: Consumer<DeliveryCommand>` | `prepare(): Boolean` `pause(): void` `resume(): void` `recordResult(attempt: long, ok: Boolean): void` `snapshot(): Snapshot` `validPayload(): Boolean` `finish(): void` `bindDispatcher(sink: Consumer<DeliveryCommand>): void` `phase(): NotificationPhase` `send(): Boolean` `scheduleRetry(at: DateTime): void` |
| Renewable | Контракт продовження | — | `canRenew(on: Date): Boolean` `renew(days: Integer): Boolean` |
| PrototypeController | HTTP-команди прототипу | `-p: PrototypeStore` `-core: JdbcLibraryStore` `-worker: NotificationWorker` | `cancel(id: String, r: HttpServletRequest): Object` `process(id: String, r: HttpServletRequest): Object` `require(condition: Boolean): void` |
| PrototypeStore | Транзакції вебоперацій | `-db: JdbcTemplate` `-tx: TransactionTemplate` `-clock: Clock` | `cancel(reservation: String, reader: String, staff: Boolean, actor: String): void` `ensure(b: Boolean, message: String): void` `q(sql: String, args: Object...): List<Map<String,Object>>` `audit(actor: String, action: String, entity: String, entityId: String, result: String, details: String): void` |
| JdbcLibraryStore | Транзакції резерву й черги | `-db: JdbcTemplate` `-tx: TransactionTemplate` `-clock: Clock` | `processNotice(id: String, worker: NotificationWorker): Result` `processNext(worker: NotificationWorker): Result` `recoverWaiting(): Integer` `reserve(reader: String, copy: String): Commit` `save(n: Notification): void` |
| NotificationWorker | Цикл спроб одного запуску | `-gateway: MessageGateway` `-waiter: Waiter` `-awaiter: Awaiter` | `process(n: Notification): Result` `process(n: Notification, checkpoint: Consumer<Notification>): Result` |
| DeliveryAttempt | Очікування однієї відповіді | `-notice: Notification` `-number: long` `-future: CompletableFuture<Boolean>` `-complete: AtomicBoolean` | `await(awaiter: Awaiter): void` `complete(ok: Boolean): Boolean` `close(): void` |
| MessageGateway | Порт подання команди | — | `submit(command: DeliveryCommand): CompletableFuture<Boolean>` |
| Waiter | Очікування строку | — | `until(due: Instant): void` |
| Awaiter | Очікування результату | — | `await(f: CompletableFuture<Boolean>, timeout: Duration): Boolean` |

## Переліки

| Тип | Значення |
| --- | --- |
| CardStatus | `ACTIVE` `BLOCKED` `EXPIRED` |
| CopyState | `AVAILABLE` `RESERVED` `LOANED` `WITHDRAWN` |
| ReservationState | `ACTIVE` `CANCELLED` `EXPIRED` `FULFILLED` |
| Role | `READER` `LIBRARIAN` `ADMINISTRATOR` |
| MessageState | `PENDING` `SENT` `RETRY` |
| NotificationPhase | `Queued` `Ready` `Paused` `WaitingResult` `RetryWait` `Sent` |
| NotificationEvent | `PREPARE` `SEND` `PAUSE` `RESUME` `RECORD_RESULT` `SCHEDULE_RETRY` |

Date відповідає LocalDate, DateTime для контрольних моментів — Instant, Bytes — byte[], Boolean та Integer включають примітиви Java. Позначка `/` означає похідне значення, `~` — пакетний доступ. Дані пробної доставки описані вкладеними записами Snapshot та DeliveryCommand. Consumer і CompletableFuture належать бібліотеці Java.

Reader володіє щонайбільше одним LibraryCard. Catalogue групує видання, які можуть існувати без каталогу. Після видачі за резервом Reservation.loan і Loan.reservation вказують одне на одного. Один активний резерв має один запис сповіщення. Скасування залишає запис для історії. RetryWait дає статус RETRY, Sent — SENT, усі інші фази — PENDING.

Поля pubYear, isbn, category і description описують представлення каталогу у PrototypeStore. Лічильники total_copies і available_copies підраховує запит. Вони не входять до атрибутів класу Edition у Java.
