# Словник бібліотеки

Відновлено з класів №2; уточнення Notification з №5–10 наведено окремо.

| Клас | Атрибути | Операції |
|---|---|---|
| Person | #id: UUID; #fullName: String; #email: String; #roles: Set<Role> | contacts(): String; updateEmail(mail: String): Void |
| Reader | -joinedOn: Date; -blocked: Boolean; -reservationLimit: Integer = 3; -loanLimit: Integer = 5 | eligible(on: Date): Boolean; reserve(c: Copy): Reservation; download(e: Edition): Bytes |
| Librarian | -staffCode: String; -desk: String; -active: Boolean | issue(r: Reader, c: Copy): Loan; acceptReturn(l: Loan): Void |
| Administrator | -login: String; -accessLevel: Integer; -active: Boolean | updatePerson(p: Person): Void; setRoles(p: Person, rs: Set<Role>): Void; block(r: Reader, value: Boolean): Void |
| LibraryCard | -number: String; -validUntil: Date; -status: CardStatus | isValid(on: Date): Boolean; block(): Void |
| Catalogue | -id: UUID; -title: String; -updatedAt: DateTime | search(q: String): List<Edition>; add(e: Edition): Void; update(e: Edition): Void |
| Edition | -id: UUID; -title: String; -author: String; -keywords: Set<String>; -fileUrl: URI [0..1]; -downloadAllowed: Boolean | describe(): String; download(): Bytes |
| Copy | -inventoryNo: String; -state: CopyState; -location: String; -circulating: Boolean | isAvailable(): Boolean; setState(s: CopyState): Void |
| Reservation | -id: UUID; -createdAt: DateTime; -expiresAt: DateTime; -state: ReservationState | confirm(): Boolean; cancel(): Void; expire(now: DateTime): Void; fulfill(loan: Loan): Void |
| Loan | -id: UUID; -issuedOn: Date; -dueOn: Date; -returnedOn: Date [0..1]; -renewals: Integer = 0 | canRenew(on: Date): Boolean; renew(days: Integer): Boolean; close(on: Date): Void |
| Notification | -id: UUID; -recipient: String; -text: String; /state: MessageState; -phase: NotificationPhase; -resumeTo: NotificationPhase [0..1]; -prepared, -awaiting, -finished: Boolean; -clock: Clock; -attempts: long = 0; -retryAt: DateTime [0..1] | prepare(): Boolean; pause(): Void; resume(): Void; recordResult(attempt: long, ok: Boolean): Void; snapshot(): Snapshot; send(): Boolean; scheduleRetry(at: DateTime): Void |
| Renewable |  | canRenew(on: Date): Boolean; renew(days: Integer): Boolean |

Уточнення: `Notification.prepare/pause/resume/recordResult/snapshot`, `NotificationPhase`, `NotificationEvent`, Clock, диспетчер і StateObserver. Це операції та технічні адаптери уточненої моделі, а не нові бізнес-сутності. `NotificationWorker`, `DeliveryAttempt` та `MessageGateway` відповідають взаємодіям №6. Подробиці — docs/lab11_model_changes.md.

Стан /state обчислюється за phase. Кожен резерв має одне сповіщення. Зв’язок резерву з позичкою є необов’язковим з обох боків. Після видачі за резервом Reservation.loan() та Loan.reservation() вказують одне на одного.
