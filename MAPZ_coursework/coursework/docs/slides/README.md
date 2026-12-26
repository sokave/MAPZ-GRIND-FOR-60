# Діаграми презентації

[Презентація у PDF](../../build/presentation.pdf) · [Редагований файл PowerPoint](../../build/presentation.pptx)

Для презентації підготовлено чотири скорочені зображення моделей. Вони зберігають назви типів і ролей, напрямки взаємодії та правила курсової. Повний опис класів, умов і дій містять основні моделі та записка.

| Слайд | Діаграма | Вихідна модель | Матеріали для слайда |
| --- | --- | --- | --- |
| 2 | Контекст C4. Дії підписано під назвами ролей | [Контекст](../../models/lab09_context.puml) | [PlantUML](context.puml) · [SVG](../../build/slides/context.svg) |
| 4 | 12 типів і 14 зв’язків. Блакитним виділено Reservation та Notification | [Діаграма класів](../../models/lab02_classes.puml) | [PlantUML](classes.puml) · [SVG](../../build/slides/classes.svg) |
| 5 | Шість фаз сповіщення, історія підготовки, переходи T01–T12 | [Автомат сповіщення](../../models/lab05_notification_state.puml) | [PlantUML](states.puml) · [SVG](../../build/slides/states.svg) |
| 7 | Контейнери C4. Ролі користувачів уже показано на слайді 2 | [Контейнери](../../models/lab09_containers.puml) | [PlantUML](containers.puml) · [SVG](../../build/slides/containers.svg) |

## Як оновити рисунки

У разі зміни основних моделей спочатку звірте з ними файли цієї теки. З кореня проєкту запустіть PlantUML із бібліотекою C4. Для перевіреного варіанта використано PlantUML 1.2026.10 і шрифт Montserrat.

```sh
java -Djava.awt.headless=true -jar /path/to/plantuml.jar -charset UTF-8 -tsvg -o "$PWD/coursework/build/slides" coursework/docs/slides/*.puml
```

Щоб отримати растрове зображення з такою самою роздільністю, як у презентації, відкрийте SVG в Inkscape та експортуйте його в PNG завширшки 2260 пікселів. У PowerPoint замініть відповідний рисунок, збережіть файл і повторно експортуйте всі 12 слайдів у PDF.

## Оформлення та фото

Використано візуальний зразок [Blue and Beige Bold Creative Brief Presentation від Aarohii Std](https://www.canva.com/templates/EAG7BLK8qqo/). Для українського тексту підібрано шрифти Oswald та Montserrat. Ілюстрації взято зі сторінки [бібліотеки Університету Кіла](https://www.keele.ac.uk/library/) для слайда 3 та з [El Periódico](https://www.elperiodico.com/es/barcelona/20250210/10-trabajos-demandados-barcelona-linkedin-dv-113879112) для слайда 11.
