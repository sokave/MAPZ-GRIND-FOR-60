# Повідомлення та їхні отримувачі

Код A, B або C належить відповідній діаграмі послідовності. A01 на послідовності має власний простір ідентифікаторів і відрізняється від A01 на діаграмі діяльності. Пунктирні відповіді повертають результат попередньої операції. Для подій даних окремого Java-методу отримувача немає.

| ID | Отримувач і операція | Значення |
| --- | --- | --- |
| A01 | PrototypeController.process | Команда працівника для конкретного запису |
| A02 | JdbcLibraryStore.processNotice | Блокування запису й відкриття транзакції |
| A03 | NotificationWorker.process | Обробка з функцією збереження |
| A04 | Notification.phase | Початкова перевірка |
| A05 | Notification.prepare | T02 лише для Queued |
| A06 | Notification.phase | Рішення після підготовки |
| A07 | Notification.bindDispatcher | Підключення отримувача команди |
| A08 | Notification.snapshot | Читання retryAt |
| A09 | Waiter.until | Очікування дозволеного моменту |
| A10 | Notification.phase | Перевірка завершення циклу |
| B01 | PrototypeController.cancel | Запит читача |
| B02 | PrototypeController.require | Відхилення гостьової ролі |
| B03 | PrototypeStore.cancel | Контекст власника і транзакції |
| B04 | PrototypeStore.q | Читання з блокуванням |
| B05 | PrototypeStore.ensure | Існування запису |
| B06 | PrototypeStore.ensure | Власник або працівник |
| B07 | PrototypeStore.ensure | Стан ACTIVE |
| B08 | PrototypeStore.audit | Подія скасування |
| C01 | Notification.send | T03 або T11 |
| C02 | Consumer.accept | Передавання DeliveryCommand у функцію, встановлену на A07 |
| C03 | MessageGateway.submit | Негайне повернення CompletableFuture |
| C04 | JdbcLibraryStore.save | Перша контрольна точка через checkpoint.accept |
| C05 | DeliveryAttempt | Конструктор тимчасового об’єкта |
| C06 | Notification.snapshot | Номер конкретної спроби |
| C07 | CompletableFuture → Awaiter | Подія доступності результату, який читає future.get |
| C08 | DeliveryAttempt.await | Результат або обробка винятку |
| C09 | Awaiter.await | Межа 30 секунд |
| C10 | DeliveryAttempt.complete | Перевірка першого результату |
| C11 | Notification.recordResult | Порівняння номера, T07–T09 |
| C12 | Notification.finish | T12 після T07 |
| C13 | DeliveryAttempt.close | Завершення області try-with-resources |
| C14 | JdbcLibraryStore.save | Друга контрольна точка через checkpoint.accept |

На A03 виклик може надходити також із processNext за розкладом. Схема C деталізує успішний старт send. Якщо send відмовляє через передчасний час, обробник повертає NOT_READY без створення адаптера. На діаграмі показано логічний час життя DeliveryAttempt. close звільняє ресурс, момент прибирання пам’яті JVM не визначається.

У послідовності B зміни в SQL реалізують постумову Reservation.cancel. Операція з об’єктом у пам’яті й транзакція PrototypeStore.cancel є двома реалізаціями одного правила. Аудит і перевірку власника виконує вебсценарій.

Перша негативна відповідь дає T02 → T03 → T08, а своєчасний успішний повтор — T11 → T07 → T12. Застарілий номер обробляється T09 лише під час WaitingResult. Після T12 повторна відповідь відхиляється. Для збереженого очікування recoverWaiting перевіряє started_at ≤ now − 30 с і обробляє прострочення як поточну невдачу.
