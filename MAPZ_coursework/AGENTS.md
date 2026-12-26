# Правила курсового проєкту бібліотеки

Код Java 21 та тести в кореневому src використовують джерела з coursework/models/. Не змінювати здані каталоги лабораторних. Для кожної суттєвої зміни оновити coursework/docs/consistency.md, coursework/docs/traceability.md, словник і відповідний підрозділ coursework/coursework_report.md.

| Джерело у coursework/models/ | Визначає |
| --- | --- |
| lab01_usecase.puml, lab04_activity.puml, lab10_reservation_process.bpmn | UC03, D5, атомарну пару, локальне завершення і цикл обробника |
| lab02_classes.puml, lab02_enums.puml, lab02_contracts.puml | Імена, типи, кратності та операції |
| lab05_notification_state.puml | Переходи T01–T12. lab10_states_numbered.puml є тотожною копією |
| lab06_sequence_a.puml, lab06_sequence_b.puml, lab06_sequence_c.puml | Учасників, синхронність, час очікування і кореляцію спроби |
| lab07_spec_z.txt, lab07_spec.vdmsl, lab08_dynamic.als, lab08_static_fixed.als | Інваріанти та правила перевірок |
| ADR-001_library.md, lab09_containers.puml, lab09_modules.puml | Один JAR у двох ролях, PostgreSQL і Nginx |
| lab10_cases.json, lab10_state_event.csv, lab10_test_cases.csv | Незалежно задані очікування 30 випадків та заборонених пар |

У Java дотримуватися PascalCase для типів та camelCase для операцій і полів. Пакет ua.ztu.mapz.library. Предметні операції не повинні залежати від HTTP або Spring. Результати send і prepare булеві. Недоступні команди не змінюють спостережуваного стану. T09 і T10 внутрішні. Використовувати Clock та підмінний шлюз у тестах. Бюджет повторного вибору діє на execute, три спроби надсилання — на process.

Після редагування діаграм відтворити SVG, синхронізувати блоки записки, перерахувати метрики й повторити перевірки за coursework/README.md. Очікування змінювати лише разом із поясненими змінами вимог. Не перезаписувати архівні докази прогонами іншої версії. Зберігати локальні паролі, ключі та файли середовища поза Git. Статус виконання конвеєра зазначати за фактичним журналом.
