# Університетська бібліотека

Артур Некрасов · ІПЗ-23-3 · Моделювання та аналіз програмного забезпечення

Система обліковує видання, примірники, читацькі квитки, бронювання, видачі та повернення. Під час бронювання вона створює повідомлення в тій самій транзакції. Збій зовнішнього сервісу після фіксації не скасовує резерв.

[Курсова робота](coursework/README.md) · [Записка в Markdown](coursework/coursework_report.md) · [PDF записки](coursework/build/coursework_report.pdf) · [Презентація в PDF](coursework/build/presentation.pdf) · [Презентація в PowerPoint](coursework/build/presentation.pptx) · [Словник](glossary.md) · [Перегляд діаграм](coursework/build/MAPZ_models.html)

## Як використати пакет

Це файли для кореня проєкту курсу. [Початкові лабораторні](https://github.com/sokave/MAPZ-GRIND-FOR-60) зберігаються окремо. Архів не містить каталогів зданих робіт чи їхньої історії. Спочатку розпакуйте його в окрему папку. Під час перенесення до існуючого репозиторію порівняйте однойменні кореневі файли, зокрема README.md, .gitlab-ci.yml та glossary.md, і збережіть наявні локальні зміни.

| Лабораторна | Матеріал у курсовій |
| --- | --- |
| 01 | [Актори та сценарії](coursework/docs/scenarios.md) |
| 02 | [Предметна модель](coursework/models/lab02_classes.puml) |
| 03 | [Об’єкти](coursework/models/lab03_objects.puml), [компоненти](coursework/models/lab03_components.puml), [розгортання](coursework/models/lab03_deployment.puml) |
| 04 | [Бронювання](coursework/models/lab04_activity.puml) |
| 05 | [Автомат сповіщення](coursework/models/lab05_notification_state.puml) |
| 06 | [Послідовності й операції](coursework/docs/interactions.md) |
| 07 | [Z і VDM-SL](coursework/docs/formal.md) |
| 08 | [Перевірки Alloy](coursework/docs/alloy.md) |
| 09 | [Архітектурне рішення](coursework/models/ADR-001_library.md), [метрики](coursework/docs/metrics.md) |
| 10 | [Процес](coursework/docs/bpmn.md), [матриці й тести](coursework/models/) |
| 11 | [Код](src/), [тести](src/test/), [простежуваність](coursework/docs/traceability.md) |

Команди запуску наведено в [інструкції проєкту](coursework/README.md). Для перегляду без мережі відкрийте HTML із теки build у браузері.
