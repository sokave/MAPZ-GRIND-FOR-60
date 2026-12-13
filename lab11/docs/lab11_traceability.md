# Простежуваність моделей, коду й тестів

| Елемент моделі | Елемент коду | Тест JUnit |
| --- | --- | --- |
| №2 · Person, Administrator | `Administrator.updatePerson, setRoles, block` | `DomainInvariantsTest.administrator` |
| №2 · композиція квитка | `Reader.activateCard, LibraryCard.owner` | `DomainInvariantsTest.cardOwnership` |
| №2 · дозвіл на операції | `Reader.eligible, LibraryCard.isValid` | `DomainInvariantsTest.eligibility` |
| №2 · до трьох резервів | `Reader.reserve, activeReservations` | `DomainInvariantsTest.reservationQuota` |
| №2 · зайнятість примірника | `Copy.isAvailable, Reader.reserve` | `DomainInvariantsTest.uniqueCopy` |
| №2 · зв’язок з каталогом | `Catalogue.search, add, update, Edition.catalogue` | `DomainInvariantsTest.catalogue` |
| №2 · електронний файл | `Reader.download, Edition.download` | `DomainInvariantsTest.download` |
| №2 · 48 годин | `Reservation.expire` | `DomainInvariantsTest.expiryBoundary` |
| №2 · резерв і позичка 0..1 | `Librarian.issue, Reservation.fulfill, Loan.reservation` | `DomainInvariantsTest.reservedOwner` |
| №2 · Renewable | `Loan.canRenew, renew` | `DomainInvariantsTest.renewal` |
| №2 · ліміт п’яти позичок | `Librarian.issue, acceptReturn, Loan.close` | `DomainInvariantsTest.loanQuota` |
| №7 · noticeOf, пара 1 до 1 | `Reservation.notification` | `DomainInvariantsTest.durablePair` |
| №7 · область retryAt | `Notification.validate` | `DomainInvariantsTest.dueDomain` |
| №7 · resumeTo та attempts | `Notification.restore, validate` | `DomainInvariantsTest.historyDomain` |
| №6 · перша відповідь завершує спробу | `DeliveryAttempt` | `DomainInvariantsTest.firstCallbackOnly` |
| №8 · повторні запуски | `NotificationWorker.process` | `DomainInvariantsTest.nextWorkerInvocation` |
| №9 · атомарність даних | `JdbcLibraryStore.reserve` | `JdbcIntegrationTest.atomicPair` |
| №9 · збій посеред запису | `JdbcLibraryStore.reserve, beforeNotification` | `JdbcIntegrationTest.rollback` |
| №9 · паралельний запит | `JdbcLibraryStore.reserve, active_reservations` | `JdbcIntegrationTest.concurrent` |
| №9 · читання черги | `JdbcLibraryStore.processNext` | `JdbcIntegrationTest.persistentWorker` |
| №5 · відновлення історії | `JdbcLibraryStore.event, load` | `JdbcIntegrationTest.persistentHistory` |
| №10 · 30 секунд | `JdbcLibraryStore.recoverWaiting` | `JdbcIntegrationTest.persistedTimeout` |
| №10 · порожні клітинки таблиці | `Notification.fire, snapshot, StateObserver` | `NotificationModelTest.everyHiddenPathPreservesState` |
| №11 · початкові дані | `PrototypeStore.initialize, dashboard` | `JdbcIntegrationTest.seedAndAnalytics` |
| №11 · межа періоду | `PrototypeStore.analytics` | `JdbcIntegrationTest.calendarWindow` |
| №11 · місячний підсумок | `PrototypeStore.analytics` | `JdbcIntegrationTest.analyticsWholePeriod` |
| №11 · кабінет читача | `PrototypeController.reservations, loans, notices` | `HttpApiTest.readerScope` |
| №11 · каталог відвідувача | `PrototypeController.editions` | `HttpApiTest.visitor` |
| №11 · журнал позичок | `PrototypeStore.issue, renew, returnLoan, audit` | `HttpApiTest.loanLifecycle` |
| №11 · зміна стану через API | `LibraryController.event` | `HttpApiTest.noticeCommands` |
| №11 · звільнення примірників | `PrototypeStore.expire` | `JdbcIntegrationTest.releaseExpired` |
| TC-01 · Успіх першої спроби | `T01, T06, T02, T03, T07, T12 · Notification.send, recordResult` | `NotificationModelTest.tc01` (ТК-01) |
| TC-02 · Повтор після відмови | `T08, T11 · Notification.recordResult, send` | `NotificationModelTest.tc02` (ТК-02) |
| TC-03 · Пауза в Queued і відновлення | `T04, T05 · Notification.pause, resume` | `NotificationModelTest.tc03` (ТК-03) |
| TC-04 · Пауза в Ready і відновлення | `T04, T05 · Notification.pause, resume` | `NotificationModelTest.tc04` (ТК-04) |
| TC-05 · Застаріла відповідь не завершує поточну спробу | `T09 · Notification.recordResult` | `NotificationModelTest.tc05` (ТК-05) |
| TC-06 · Внутрішнє перепланування повтору | `T10 · Notification.scheduleRetry` | `NotificationModelTest.tc06` (ТК-06) |
| TC-07 · На хвилину раніше retryAt | `T11 · Notification.send` | `NotificationModelTest.tc07` (ТК-07) |
| TC-08 · Точно в retryAt | `T11 · Notification.send` | `NotificationModelTest.tc08` (ТК-08) |
| TC-09 · На хвилину пізніше retryAt | `T11 · Notification.send` | `NotificationModelTest.tc09` (ТК-09) |
| TC-10 · Пауза активної спроби | `Notification.pause` | `NotificationModelTest.tc10` (ТК-10) |
| TC-11 · Подвійне надсилання під час очікування | `Notification.send` | `NotificationModelTest.tc11` (ТК-11) |
| TC-12 · Підготовка під час паузи | `Notification.prepare` | `NotificationModelTest.tc12` (ТК-12) |
| TC-13 · Відновлення без паузи | `Notification.resume` | `NotificationModelTest.tc13` (ТК-13) |
| TC-14 · Повторний callback після SENT | `Notification.recordResult` | `NotificationModelTest.tc14` (ТК-14) |
| TC-15 · Некоректний вміст у черзі | `Notification.validPayload` | `NotificationModelTest.tc15` (ТК-15) |
| TC-16 · Перепланування до початку спроби | `Notification.scheduleRetry` | `NotificationModelTest.tc16` (ТК-16) |
| TC-17 · Новий строк не пізніше now | `T10 · Notification.scheduleRetry` | `NotificationModelTest.tc17` (ТК-17) |
| TC-18 · Четверта загальна спроба в новому запуску воркера | `T11 · Notification.send` | `NotificationModelTest.tc18` (ТК-18) |
| SC-01 · Звичайне бронювання й приймання сервісом | `BookingProcess.execute, NotificationWorker.process` | `BpmnScenarioTest.sc01` (ТК-19) |
| SC-02 · Відмова в праві читача | `BookingProcess.execute` | `BpmnScenarioTest.sc02` (ТК-20) |
| SC-03 · Немає примірника | `BookingProcess.execute` | `BpmnScenarioTest.sc03` (ТК-21) |
| SC-04 · Читач не підтвердив умови | `BookingProcess.execute` | `BpmnScenarioTest.sc04` (ТК-22) |
| SC-05 · Конфлікт, повторний вибір і транспортний повтор | `BookingProcess.execute, NotificationWorker.process` | `BpmnScenarioTest.sc05` (ТК-23) |
| SC-06 · Відмова від повторного вибору | `BookingProcess.execute` | `BpmnScenarioTest.sc06` (ТК-24) |
| SC-07 · Право змінилося перед commit | `BookingProcess.execute` | `BpmnScenarioTest.sc07` (ТК-25) |
| SC-08 · Помилка збереження | `BookingProcess.execute` | `BpmnScenarioTest.sc08` (ТК-26) |
| SC-09 · Гарантований вихід із циклу вибору | `BookingProcess.execute` | `BpmnScenarioTest.sc09` (ТК-27) |
| SC-10 · Переривний тайм-аут відповіді | `BookingProcess.execute, NotificationWorker.process` | `BpmnScenarioTest.sc10` (ТК-28) |
| SC-11 · Три невдачі одного виклику воркера | `BookingProcess.execute, NotificationWorker.process` | `BpmnScenarioTest.sc11` (ТК-29) |
| SC-12 · Повідомлення призупинене перед захопленням | `BookingProcess.execute, NotificationWorker.process` | `BpmnScenarioTest.sc12` (ТК-30) |
