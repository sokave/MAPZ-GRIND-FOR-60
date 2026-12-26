# Метрики остаточних моделей

Повні вхідні ребра, склад типів і результати доступні у [metrics.json](../evidence/metrics.json). Для порівняння з №9 спочатку збережено ту саму множину з 12 типів. Другий зріз додає 8 типів технічної діаграми.

## Предметна модель

Вага кожної власної операції дорівнює одиниці, включно з приватними. Перевантаження рахуються окремо. WMC не охоплює приховані методи Java. DIT — глибина успадкування від явно зображеного класу. NOC враховує безпосередніх нащадків, для інтерфейсу — реалізації. CBO рахує різних сусідів у зв’язках і сигнатурах операцій у межах зрізу. Успадкування, реалізація та переліки виключені зі зчеплення.

| Тип | WMC | DIT | NOC | CBO | Пов’язані типи |
| --- | --- | --- | --- | --- | --- |
| Person | 2 | 0 | 3 | 1 | Administrator |
| Reader | 3 | 1 | 0 | 7 | Administrator, Copy, Edition, Librarian, LibraryCard, Loan, Reservation |
| Librarian | 2 | 1 | 0 | 3 | Copy, Loan, Reader |
| Administrator | 3 | 1 | 0 | 2 | Person, Reader |
| LibraryCard | 2 | 0 | 0 | 1 | Reader |
| Catalogue | 3 | 0 | 0 | 1 | Edition |
| Edition | 2 | 0 | 0 | 3 | Catalogue, Copy, Reader |
| Copy | 2 | 0 | 0 | 5 | Edition, Librarian, Loan, Reader, Reservation |
| Reservation | 4 | 0 | 0 | 4 | Copy, Loan, Notification, Reader |
| Loan | 3 | 0 | 0 | 4 | Copy, Librarian, Reader, Reservation |
| Notification | 11 | 0 | 0 | 1 | Reservation |
| Renewable | 2 | 0 | 1 | 0 | — |

Вихідна сума WMC становила 29, у №11 вона дорівнювала 35, у поточному файлі — **39**. У №9 сподівалися отримати 36. До моделі №11 додано чотири наявні операції Notification — validPayload, finish, bindDispatcher та phase. Клас Reservation зберігає fulfill. Скасування у вебадаптері читає рядок через SQL.

## Розширена модель

| Тип | WMC | DIT | NOC | CBO | Пов’язані типи |
| --- | --- | --- | --- | --- | --- |
| Person | 2 | 0 | 3 | 1 | Administrator |
| Reader | 3 | 1 | 0 | 7 | Administrator, Copy, Edition, Librarian, LibraryCard, Loan, Reservation |
| Librarian | 2 | 1 | 0 | 3 | Copy, Loan, Reader |
| Administrator | 3 | 1 | 0 | 2 | Person, Reader |
| LibraryCard | 2 | 0 | 0 | 1 | Reader |
| Catalogue | 3 | 0 | 0 | 1 | Edition |
| Edition | 2 | 0 | 0 | 3 | Catalogue, Copy, Reader |
| Copy | 2 | 0 | 0 | 5 | Edition, Librarian, Loan, Reader, Reservation |
| Reservation | 4 | 0 | 0 | 4 | Copy, Loan, Notification, Reader |
| Loan | 3 | 0 | 0 | 4 | Copy, Librarian, Reader, Reservation |
| Notification | 11 | 0 | 0 | 3 | JdbcLibraryStore, NotificationWorker, Reservation |
| Renewable | 2 | 0 | 1 | 0 | — |
| PrototypeController | 3 | 0 | 0 | 3 | JdbcLibraryStore, NotificationWorker, PrototypeStore |
| PrototypeStore | 4 | 0 | 0 | 1 | PrototypeController |
| JdbcLibraryStore | 5 | 0 | 0 | 3 | Notification, NotificationWorker, PrototypeController |
| NotificationWorker | 2 | 0 | 0 | 7 | Awaiter, DeliveryAttempt, JdbcLibraryStore, MessageGateway, Notification, PrototypeController, Waiter |
| DeliveryAttempt | 3 | 0 | 0 | 2 | Awaiter, NotificationWorker |
| MessageGateway | 1 | 0 | 0 | 1 | NotificationWorker |
| Waiter | 1 | 0 | 0 | 1 | NotificationWorker |
| Awaiter | 1 | 0 | 0 | 2 | DeliveryAttempt, NotificationWorker |

Сума WMC за обома діаграмами — **59**. Зміна CBO в ширшому зрізі показує зв’язки серверної реалізації з предметними об’єктами.

## Набір відповідей за послідовностями

RFC тут дорівнює кількості оголошених операцій плюс кількість різних прямих викликів інших отримувачів на діаграмах. Ураховано виклики, які ініціює об’єкт. Повернення, самовиклики та транзитивні залежності повторно не додаються. N означає Notification, Sink — Consumer, Wait — Awaiter. T на діаграмі C означає DeliveryAttempt.

| Клас | Власні | Прямі зовнішні повідомлення | RFC |
| --- | --- | --- | --- |
| Notification | 11 | Sink.accept | 12 |
| DeliveryAttempt | 3 | N.recordResult, N.snapshot, Wait.await | 6 |

Для Notification це верхня межа за оголошеним інтерфейсом у змодельованих взаємодіях, а не перелік усіх методів JVM.

## Цикломатична складність

| Граф | N | E | E − N + 2 | 1 + Σ(d⁺ − 1) | Лише вибори |
| --- | --- | --- | --- | --- | --- |
| UC03 | 31 | 38 | 9 | 9 | 8 |
| A03–A04 | 9 | 11 | 4 | 4 | 4 |
| A09 | 14 | 18 | 6 | 6 | 6 |
| Notification | 9 | 13 | 6 | 6 | 6 |

P = 1. У другій формулі сума охоплює вершини з вихідними ребрами. F1 додає одиницю до зв’язності, хоча запускає обидві гілки без вибору. У UC03 всі кінці зведені до End, два зображення A05 — до спільної дії після злиття, D4 — до чотирьох виходів. Об’єктні потоки не враховано. Уточнення R1–R3 і C1–C4 рахуються окремо. Однакові результати транзакції зведені до одного виходу. Помилка виконання показана в C4 незалежно від місця винятку. У станах початкові T01 і T06 становлять одне ребро. Пауза має два варіанти пам’яті, T09 і T10 — петлі.

## Залежності модулів

Ураховано внутрішні стрілки Rel з C4. Ca означає кількість вхідних залежностей, Ce — вихідних. I = Ce / (Ca + Ce). Базу даних винесено за межі JAR.

| Модуль | Ca | Ce | I |
| --- | --- | --- | --- |
| PortalFacade | 0 | 4 | 1.0 |
| Loans | 2 | 0 | 0.0 |
| DataAccess | 1 | 3 | 0.75 |
| Notifications | 2 | 1 | 0.333 |
| DomainModel | 3 | 0 | 0.0 |

ADP виконується. Порядок від залежностей до клієнтів — DomainModel, Loans, Notifications, DataAccess, PortalFacade. Усі залежності прямують до модулів із меншим або рівним I.

## Перевірка трьох пропозицій №9

| Пропозиція | Вихідна оцінка | За фактичною моделлю | Як тлумачити |
| --- | --- | --- | --- |
| П1. Звузити доступ до сховища | 7 модулів, 14 ребер, Ca(DataAccess) = 4 | 5 модулів, 8 ребер, Ca(DataAccess) = 1 | Виділено контракт BookingProcess.Port із сімома операціями, одна з них commit. Замість чотирьох запропонованих інтерфейсів зберігання залишаються два JDBC-класи. Межі модулів змінилися, тому зменшення Ca саме по собі не доводить покращення. |
| П2. Відобразити фактичні операції | Notification 2, Reservation 3, сума 29 | Notification 11, Reservation 4, сума 39 | Зросла повнота опису для тих самих 12 типів. |
| П3. Винести деталі бронювання | N = 29, E = 36, V = 9, дочірніх графів немає | N = 31, E = 38, V = 9. Дочірні графи мають V = 4 та V = 6 | Ініціалізація та інкремент не утворюють нових розгалужень. Дочірні графи деталізують перевірки й транзакцію без подвійного підрахунку. |
