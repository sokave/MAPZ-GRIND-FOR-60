# Від вимоги до перевірки

Таблиці містять 18 сценаріїв станів, 12 сценаріїв процесу та 3 вимоги до транзакцій. Кожен ідентифікатор ТК має відповідний `@DisplayName` у коді. У колонці CI зазначено завдання з [конфігурації конвеєра](../../.gitlab-ci.yml). Статус виконання цього завдання у GitLab не підтверджено.

[Специфікація Z](../models/lab07_spec_z.txt), [модуль VDM-SL](../models/lab07_spec.vdmsl), [динамічна модель Alloy](../models/lab08_dynamic.als) і [очікування сценаріїв](../models/lab10_cases.json) пов’язані через ідентифікатори переходів. [Збережений звіт JUnit](../evidence/lab11/lab11_junit.xml) належить до лабораторної №11. [Поточна перевірка ядра](../evidence/core.txt) охоплює Java без Spring і БД.

## 1. UC12 · обробка сповіщення

У таблиці методи належать класу [Notification](../../src/main/java/ua/ztu/mapz/library/domain/Notification.java), тести — [NotificationModelTest](../../src/test/java/ua/ztu/mapz/library/NotificationModelTest.java). Ідентифікатори переходів відповідають [діаграмі №10](../models/lab10_states_numbered.puml). За відхиленої команди перевіряється незмінність стану й відсутність входу або виходу з нього.

| Вимога | Модель | Специфікація та межі перевірки | Реалізація Java | Сценарій і метод JUnit | CI |
| --- | --- | --- | --- | --- | --- |
| Перше надсилання завершується успішно | T01, T06, T02, T03, T07, T12 | Z `Register`, `Prepare`, `Send`, `RecordOk` | конструктор, `prepare`, `send`, `recordResult`, `finish` | ТК-01 · TC-01 · `tc01` | `test` |
| Після відмови можна повторити спробу | T08, T11 | Z `RecordFail`, `Send`. VDM-SL `RetryDeadline` | `recordResult`, `send` | ТК-02 · TC-02 · `tc02` | `test` |
| Після паузи в черзі повернутися в Queued | T04, T05 через H | Z `Pause`, `Resume`. Alloy `RestoreQueued` | `pause`, `resume` | ТК-03 · TC-03 · `tc03` | `test` |
| Після паузи в готовому стані відновити Ready | T04, T05 через H | Z `Pause`, `Resume`. Alloy `RestoreReady` | `pause`, `resume` | ТК-04 · TC-04 · `tc04` | `test` |
| Запізніла відповідь не закриває іншу спробу | T09, внутрішній | Z `StaleResult`. Alloy `RecordStale` | `recordResult` | ТК-05 · TC-05 · `tc05` | `test` |
| Перенесення повтору змінює тільки строк | T10, внутрішній | Z і VDM-SL `Reschedule` | `scheduleRetry` | ТК-06 · TC-06 · `tc06` | `test` |
| На хвилині 104 повтор передчасний | Умова T11 хибна, переходу немає | Z `TooEarlyError`. VDM-SL `SendTotal` | `send` повертає `false` | ТК-07 · TC-07 · `tc07` | `test` |
| На хвилині 105 повтор дозволений | T11 за умови рівності | Z і VDM-SL `SendEnabled`, `Send` | `send` повертає `true` | ТК-08 · TC-08 · `tc08` | `test` |
| На хвилині 106 повтор дозволений | T11 після настання строку | VDM-SL `SendEnabled`. Alloy `RetryRespectsDeadline` для ознаки Due | `send` | ТК-09 · TC-09 · `tc09` | `test` |
| Не можна призупиняти активну спробу | WaitingResult × pause | Передумова `Pause`. Зміна цієї передумови дає контрприклад у [мутанті](../models/lab08_mutant.als) | `fire`, `pause` | ТК-10 · TC-10 · `tc10` | `test` |
| Не можна почати ще одну спробу під час очікування | WaitingResult × send | Z `NotReadyError`, VDM-SL `SendTotal` | `send` | ТК-11 · TC-11 · `tc11` | `test` |
| Під час паузи підготовка недоступна | Paused × prepare | Z і VDM-SL `Prepare` потребує Queued | `prepare` | ТК-12 · TC-12 · `tc12` | `test` |
| Відновлення з Ready без паузи відхиляється | Ready × resume | VDM-SL `Resume` вимагає наявної історії | `fire`, `resume` | ТК-13 · TC-13 · `tc13` | `test` |
| Завершене сповіщення відхиляє нову відповідь | Sent × recordResult | VDM-SL `RecordResult`. Alloy `SentIsTerminal` | `fire`, `recordResult` | ТК-14 · TC-14 · `tc14` | `test` |
| Порожнє повідомлення не переходить у Ready | Умова T02 хибна | Z і VDM-SL `Prepare`, Alloy `Prepare` | `prepare`, `validPayload` | ТК-15 · TC-15 · `tc15` | `test` |
| До першої спроби перепланування неможливе | Ready × scheduleRetry | VDM-SL `Reschedule` вимагає наявного строку | `fire`, `scheduleRetry` | ТК-16 · TC-16 · `tc16` | `test` |
| Новий строк має бути пізніше поточного часу | Умова T10 хибна за `at = now` | Z і VDM-SL `Reschedule` з умовою `at > now` | `fire`, `scheduleRetry` | ТК-17 · TC-17 · `tc17` | `test` |
| Допускається четверта спроба за весь час | T08, T11 у кількох циклах | VDM-SL `Send` нарощує `attempts`. Локальний бюджет окремо перевіряє `nextWorkerInvocation` | `send`, `recordResult` | ТК-18 · TC-18 · `tc18` | `test` |

Різні рівні опису зберігають різну деталізацію. VDM-SL повертає причину відмови, а Java-метод `send()` повертає булеве значення. У реалізації `fire()` перетворює відхилення низки команд на `false`. У формальній специфікації передумова обмежує область допустимих викликів. Поведінку застосунку поза цією областю перевіряють негативні тести.

## 2. UC03 · бронювання та робота обробника

Ідентифікатори належать [BPMN-моделі](../models/lab10_reservation_process.bpmn). Для кожного сценарію вказано ключову гілку. Усі пройдені виходи шлюзів наведено в [матриці покриття](../models/lab10_gateway_coverage.csv). Методи належать [BookingProcess](../../src/main/java/ua/ztu/mapz/library/application/BookingProcess.java) та [NotificationWorker](../../src/main/java/ua/ztu/mapz/library/application/NotificationWorker.java). Тести з [BpmnScenarioTest](../../src/test/java/ua/ztu/mapz/library/BpmnScenarioTest.java) передають керовані результати через порт. Транзакції БД з окремими перевірками наведено нижче.

| Вимога | Модель | Специфікація та межі перевірки | Реалізація Java | Сценарій і метод JUnit | CI |
| --- | --- | --- | --- | --- | --- |
| Підтвердження доступне до відповіді шлюзу | `g_commit`, `and_fork`, `and_join`, `end_sent` | Z `Register`, `RecordOk`. Порядок локальних гілок визначає BPMN | `BookingProcess.execute`, `NotificationWorker.process` | ТК-19 · SC-01 · `sc01` | `test` |
| Відмовити читачеві без права на бронювання | `g_eligible`, `f_eligible_no` | Alloy `ReaderReservationLimit` стосується ліміту. У тесті результат перевірки задає порт | `BookingProcess.execute` | ТК-20 · SC-02 · `sc02` | `test` |
| Завершити без бронювання за відсутності примірника | `g_available`, `f_available_no` | Доступність визначає порт до Z `Register` | `BookingProcess.execute` | ТК-21 · SC-03 · `sc03` | `test` |
| Читач відмовився до збереження | `g_confirm`, `f_confirm_no` | Рішення користувача поза моделлю Z. `Register` не викликається | `BookingProcess.execute` | ТК-22 · SC-04 · `sc04` | `test` |
| Повторити вибір і надсилання після різних збоїв | `g_retry`, `g_budget`, `g_result` | Z `RecordFail`, `Send` для транспортного повтору. Вибір обмежує BPMN | `BookingProcess.execute`, `NotificationWorker.process` | ТК-23 · SC-05 · `sc05` | `test` |
| Відмова від повторного вибору завершує процес | `g_retry`, `f_retry_no` | Поза моделлю сповіщень. За конфлікту немає нового `Register` | `BookingProcess.execute` | ТК-24 · SC-06 · `sc06` | `test` |
| Право читача змінилося перед записом | `g_commit`, `f_commit_denied` | Повторна перевірка перед `Register` є умовою процесу | `BookingProcess.execute` | ТК-25 · SC-07 · `sc07` | `test` |
| Збій збереження не залишає часткового результату | `g_commit`, `f_commit_error` | VDM-SL `Register` описує успішну атомарну зміну. Відкат БД окремо перевіряє `rollback` | `BookingProcess.execute` | ТК-26 · SC-08 · `sc08` | `test` |
| Третій конфлікт припиняє вибір без четвертої спроби | `g_retry`, `increment`, `end_cancelled` | Умова BPMN `repeatCount < 2`. Модель Alloy №8 охоплює інший цикл | `BookingProcess.execute` | ТК-27 · SC-09 · `sc09` | `test` |
| Після тайм-ауту можлива успішна повторна спроба | `timeout`, `failure_merge`, `retry_timer` | Z `RecordFail`, `Send`. Тайм-аут у 30 секунд задано в BPMN | `NotificationWorker.process`, `Notification.recordResult` | ТК-28 · SC-10 · `sc10` | `test` |
| Три відмови в межах запуску дають DEFERRED | `g_budget`, `end_deferred` | Alloy `ReservationPersists`. Ліміт запуску встановлено в BPMN | `NotificationWorker.process` | ТК-29 · SC-11 · `sc11` | `test` |
| Пауза перед обробкою не дозволяє старт | `g_ready`, `end_not_ready` | VDM-SL `Pause`, `SendEnabled` | `Notification.pause`, `NotificationWorker.process` | ТК-30 · SC-12 · `sc12` | `test` |

## 3. UC03 · перевірка запису в базу даних

У цих рядках використано [обмеження початкової статичної моделі](../models/lab08_static.als), [її виправлення](../models/lab08_static_fixed.als), [реалізацію сховища](../../src/main/java/ua/ztu/mapz/library/infrastructure/JdbcLibraryStore.java) та [інтеграційні тести](../../src/test/java/ua/ztu/mapz/library/JdbcIntegrationTest.java).

| Вимога | Модель | Специфікація та межі перевірки | Реалізація Java | Метод JUnit | CI |
| --- | --- | --- | --- | --- | --- |
| На один примірник припадає не більше одного активного резерву | Copy і Reservation, A09 | Alloy `NoDoubleActiveReservation`, виправлення `ExclusiveActiveReservation` | `JdbcLibraryStore.reserve`, первинний ключ `active_reservations.copy_id` | `concurrent` | `test` |
| Читач може мати до трьох активних резервів | Reader, A04 і A09 | Alloy `ReaderReservationLimit` | `JdbcLibraryStore.reserve` | `quota` | `test` |
| Підтверджений резерв та його сповіщення зберігаються разом | Reservation і Notification 1 до 1, A09 | Z і VDM-SL `Register`, Alloy `ReservationNotificationMultiplicity` | `JdbcLibraryStore.reserve` | `atomicPair`, `rollback` | `test` |

Тест `concurrent` створює два одночасні запити для одного читача й одного примірника. Додатковий тест з двома різними читачами перевірив би конфлікт між двома обліковими записами.
