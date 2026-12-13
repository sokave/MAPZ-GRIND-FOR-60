# Лабораторна робота №11. Генерування коду з моделей та конвеєр CI/CD

**Державний університет «Житомирська політехніка»**  
Дисципліна «Моделювання та аналіз програмного забезпечення»  
**Виконав** Некрасов Артур Дмитрович, група ІПЗ-23-3
## 1. Мета

Перенести моделі бібліотеки в Java та перевірити, що програма дотримується обмежень книговидачі, зберігає бронювання разом зі сповіщенням і коректно обробляє повторні спроби. Для демонстрації реалізовано вебінтерфейс із тестовими даними.

## 2. Вихідні дані

За основу взято UC03 «Бронювання примірника». Читач обирає доступний примірник і підтверджує умови. Після успішного збереження він отримує номер резерву. Обробка сповіщення продовжується незалежно від HTTP-запиту.

| Робота | Артефакти в `models/` | Роль |
|---|---|---|
| №2 | [Відновлена модель](models/lab02_classes_baseline.puml), [робоча діаграма](models/lab02_classes.puml) | Класи, операції, асоціації та кратності |
| №5, №6 | [Стани](models/lab05_notification_state.puml), [нумеровані переходи](models/lab10_notification_state.puml) | Фази сповіщення, пауза, обробка результатів |
| №7 | [Z](models/lab07_delivery_z.txt), [VDM-SL](models/lab07_library_notice.vdmsl) | Інваріанти та умови викликів |
| №8 | [Статика](models/lab08_model_static.als), [динаміка](models/lab08_model_dynamic.als) | Обмеження станів і повторна обробка |
| №9 | [Контейнери](models/lab09_containers.puml), [компоненти](models/lab09_components.puml), [ADR-001](models/lab09_adr.md) | Спільний Java-артефакт, база та фоновий процес |
| №10 | [BPMN](models/lab10_reservation_process.bpmn), [тести CSV](models/lab10_test_cases.csv), [очікування JSON](models/lab10_cases.json) | Основний процес і контрольні сценарії |
| №10 | [Стани й події](models/lab10_state_event.csv), [переходи](models/lab10_transition_coverage.csv), [шлюзи](models/lab10_gateway_coverage.csv) | Покриття поведінкової моделі |

Початкову модель класів відновлено за діаграмами №2. У файлі станів №5 зібрано чинну редакцію з уточненням першого входу через H з №10. Обидві копії діаграми станів представляють одну машину. Вхідні файли №10 звірено побайтово.

## 3. Виконання

### 3.1. Структура проєкту

| Розташування | Вміст |
|---|---|
| [domain](src/main/java/ua/ztu/mapz/library/domain/) | 11 класів, інтерфейс Renewable, переліки та виняток переходу |
| [application](src/main/java/ua/ztu/mapz/library/application/) | BookingProcess, NotificationWorker, DeliveryAttempt і порт MessageGateway |
| [infrastructure](src/main/java/ua/ztu/mapz/library/infrastructure/) | JDBC, транзакції, початкові дані, статистика, аудит |
| [app](src/main/java/ua/ztu/mapz/library/app/) | Spring Boot, контролери HTTP та планувальник |
| [web](web/) | Інтерфейс українською мовою й конфігурація Nginx |
| [Тести](src/test/java/ua/ztu/mapz/library/) | П’ять наборів JUnit, керований годинник та читання кейсів |
| [scripts](scripts/), [evidence](evidence/) | Сценарії запуску, димові перевірки, текстові та машинні результати |
| [docs](docs/), [glossary.md](glossary.md) | Протокол, зв’язки між артефактами, уточнення моделей |
| [pom.xml](pom.xml), `dist/library-api.jar` | Збірка Maven та готовий застосунок для запуску з архіву |

### 3.2. Правила агента

[AGENTS.md](AGENTS.md)

```markdown
# Правила роботи над лабораторною №11 — університетська бібліотека

Моделі у `models/` визначають код. Попередні моделі не змінювати заради проходження тестів. Уточнення описувати в `docs/lab11_model_changes.md`, простежувати в `docs/lab11_traceability.md` та `glossary.md`.

| Джерело | Що визначає |
|---|---|
| lab02_classes.puml | Усі 11 класів, інтерфейс Renewable, атрибути, операції, асоціації. |
| lab05_notification_state.puml, lab10_notification_state.puml | Preparation, shallow history, шість фаз, T01–T12. |
| lab07_delivery_z.txt, lab08_model_dynamic.als | Інваріанти, умови реєстрації, паузи, результату й повтору. |
| lab09_containers.puml, lab09_adr.md | Один Java-артефакт у ролях API та worker, PostgreSQL, Nginx. |
| lab10_reservation_process.bpmn | UC03, атомарне збереження, локальний AND, обмежені цикли. |
| lab10_cases.json, lab10_test_cases.csv, lab10_state_event.csv | Незалежно задані очікування всіх 30 тестів і 28 прихованих пар. |

Java 21, Maven, пакет `ua.ztu.mapz.library`. Java-файли й ідентифікатори дотримуються PascalCase/camelCase; документи й моделі — латиницею, з номером лабораторної. Коментарі та пояснення українською.

`send()` і `prepare()` зберігають Boolean-контракт попередніх моделей. Для інших недопустимих команд — TransitionRejectedException; диспетчер fire нормалізує відмову до false. Відхилення не змінює даних або entry/exit. T09/T10 — внутрішні переходи. Один запуск воркера має максимум 3 спроби; довічного ліміту 3 немає. Час надходить через Clock; тестам заборонено чекати реальні п'ять хвилин.

Не додавати паролі, токени, дати виконання чи версії вихідного репозиторію до документів. Перед завершенням запустити Maven verify, звірити всі 30 ідентифікаторів тестів, перевірити простежуваність, модельні інваріанти та доступні smoke-перевірки. Не називати неперевірений GitLab-конвеєр зеленим. Не видавати Codex за Gemini.
```

### 3.3. Перетворення моделей у код

Від абстрактного `Person` успадковано `Reader`, `Librarian` та `Administrator`. Читач може мати один квиток, до трьох активних бронювань і до п’яти відкритих позичок. Історичні записи не займають ліміт. `Edition` представляє видання, `Copy` — його фізичний примірник. `Loan` реалізує `Renewable`. Перше продовження додає 14 днів до попереднього строку.

**Операція бронювання з №2.** Спочатку блокуються читач і примірник. Після перевірок створюється резерв на 48 годин. У його конструкторі створюється єдине сповіщення.

```java
    public synchronized Reservation reserve(Copy c){
        Objects.requireNonNull(c);
        synchronized(c){
            if(!eligible(LocalDate.now(clock)) || activeReservations()>=reservationLimit || !c.isAvailable())
                throw new TransitionRejectedException("Бронювання не дозволено");
            Reservation r=new Reservation(this,c,clock);
            reservations.add(r);c.setState(CopyState.RESERVED);return r;
        }
    }
```

**Переходи T03 та T11 з №5.** У стані Ready перша спроба дозволена одразу. Після відмови треба дочекатися `retryAt`. Рівність часу вже дозволяє надсилання. Відхилення залишає номер спроби незмінним.

```java
    public synchronized boolean send(){
        if(phase!=NotificationPhase.Ready && !(phase==NotificationPhase.RetryWait && !clock.instant().isBefore(retryAt)))return false;
        long next=Math.incrementExact(attempts);String t=phase==NotificationPhase.Ready?"T03":"T11";
        attempts=next;retryAt=null;move(NotificationPhase.WaitingResult);trace.add(t);validate();
        dispatcher.accept(new DeliveryCommand(id,attempts,recipient,text));return true;
    }
```

Під час T04 запам’ятовується підстан підготовки. T05 відновлює його без повторного T06. Вхід у WaitingResult встановлює `awaiting`, вихід скидає його. Внутрішні переходи T09 і T10 не викликають дій виходу чи входу. Успішний T07 веде до Sent, T12 завершує обробку зі збереженням запису.

**Інваріанти №7–8.** Строк повтору існує тільки в RetryWait, історія підготовки — тільки в Paused. До першого надсилання лічильник дорівнює нулю, у WaitingResult, RetryWait та Sent він додатний. Стан повідомлення обчислюється з фази. Суперечливий знімок відхиляється під час відновлення.

```java
    public synchronized void validate(){
        if(phase==null || attempts<0 || (phase==NotificationPhase.RetryWait)!=(retryAt!=null)
            || (phase==NotificationPhase.Paused)!=(resumeTo!=null) || awaiting!=(phase==NotificationPhase.WaitingResult)
            || (resumeTo!=null && resumeTo!=NotificationPhase.Queued && resumeTo!=NotificationPhase.Ready)
            || finished!=(phase==NotificationPhase.Sent))throw new IllegalStateException("Інваріант протоколу");
        boolean before=phase==NotificationPhase.Queued || phase==NotificationPhase.Ready || phase==NotificationPhase.Paused;
        if(before && attempts!=0 || !before && attempts==0)throw new IllegalStateException("Інваріант номера спроби");
        if((phase==NotificationPhase.Queued && prepared) || (phase!=NotificationPhase.Queued && phase!=NotificationPhase.Paused && !prepared))
            throw new IllegalStateException("Інваріант підготовки");
    }
```

**Транзакція за ADR-001 і BPMN №10.** У вебзастосунку збереження виконує JDBC-адаптер. Повторна перевірка права читача та доступності примірника під блокуванням захищає від конкуренції. Тестова точка `beforeNotification` дає змогу викликати контрольований збій. Відкат охоплює резерв, ознаку зайнятості й сповіщення.

```java
    public BookingProcess.Commit reserve(String reader,String copy){
        try{return tx.execute(status->{
            if(db.queryForList("SELECT id FROM readers WHERE id=? FOR UPDATE",reader).isEmpty())return new BookingProcess.Commit(DENIED,null,null);
            if(db.queryForList("SELECT id FROM copies WHERE id=? FOR UPDATE",copy).isEmpty() || !available(copy))return new BookingProcess.Commit(CONFLICT,null,null);
            if(!eligible(reader))return new BookingProcess.Commit(DENIED,null,null);
            String r=UUID.randomUUID().toString(),n=UUID.randomUUID().toString();Instant now=clock.instant();
            String email=db.queryForObject("SELECT email FROM readers WHERE id=?",String.class,reader);
            db.update("INSERT INTO reservations VALUES(?,?,?,?,?,?)",r,reader,copy,Timestamp.from(now),Timestamp.from(now.plus(Duration.ofHours(48))),"ACTIVE");
            db.update("INSERT INTO active_reservations VALUES(?,?,?)",copy,r,reader);
            db.update("UPDATE copies SET state='RESERVED' WHERE id=?",copy);
            beforeNotification.run();
            db.update("INSERT INTO notifications VALUES(?,?,?,?,?,?,?,?,?,?,?)",n,r,email,"Підтверджено резерв "+r,"Queued",0L,null,null,false,false,false);
            return new BookingProcess.Commit(SAVED,r,n);
        });}catch(DataIntegrityViolationException e){return new BookingProcess.Commit(CONFLICT,null,null);}
        catch(RuntimeException e){return new BookingProcess.Commit(ERROR,null,null);}
    }
```

У моделі процесу дозволено до двох повторних виборів після конфлікту. Порт HTTP повертає відповідь за один запит, а наступний вибір робить користувач. Окремі сценарії JUnit перевіряють повний цикл через керований порт. Після commit одна гілка повертає номер, друга робить повідомлення доступним для планувальника. Програма не очікує відправлення листа під час бронювання.

### 3.4. Інтерфейс та тестові дані

Для перегляду з архіву достатньо Java 21. Команду виконують у папці `lab11`.

```sh
java -jar dist/library-api.jar --spring.profiles.active=demo
```

Адреса [http://127.0.0.1:8080](http://127.0.0.1:8080). Файлова база H2 ініціалізується під час першого запуску. У цьому режимі надсилання запускають кнопкою у списку сповіщень. Для контейнерного розгортання передбачено PostgreSQL та окремий фоновий процес.

| Сторінка | Доступні дії |
|---|---|
| Огляд | Працівник бачить рух фонду, прострочення й останні події. Читач бачить власні ліміти та строки. |
| Каталог видань | Пошук за назвою, автором, ISBN і темою, фільтри, картки або таблиця, вибір примірника й завантаження демонстраційного матеріалу |
| Бронювання | Підтвердження, перегляд строку, скасування, видача власнику |
| Позички | Видача, продовження, повернення, фільтр прострочених записів |
| Читачі | Реєстрація, редагування квитка й контактів, блокування та ролі |
| Бібліотечний фонд | Редагування видання, наявність, місце зберігання, списання доступного примірника |
| Сповіщення | Шість фаз, пауза, відновлення, повтор, історія спроб |
| Аналітика | Підсумки за 7, 30 або 90 днів, популярні видання, категорії, стан фонду й повідомлень. Графік містить до 14 останніх дат. |
| Журнал подій | До 1000 останніх подій, пошук, результат, виконавець, ідентифікатор, деталі й експорт CSV |
| Довідка | Послідовність дій та умови користування бібліотекою |

| Дані на першому запуску | Кількість |
|---|---|
| Видання та фізичні примірники | 18 видань, 54 примірники, 34 доступні |
| Читачі | 24, серед них 2 заблокованих |
| Резерви | 15, серед них 8 активних |
| Позички | 19, серед них 12 відкритих, із них 4 прострочені |
| Сповіщення та журнал | 15 сповіщень у шести фазах, 72 початкові події |

Після запуску воркера або зміни даних показники перераховуються. Перемикач демонстраційних ролей використовує HTTP-заголовки. Для реальної експлуатації потрібні автентифікація, захищені з’єднання й поштовий провайдер. У прототипі Sent означає приймання демонстраційним шлюзом.

### 3.5. Результати перевірок

Збірка Maven з Java 21 і компілятором Eclipse у профілі `jre-compiler` завершилася успішно. Стандартне збирання з JDK 21 налаштоване командою `mvn verify`. Тести використовують JUnit 5.12.2.

| Набір | Пройдено | Що перевірено |
|---|---:|---|
| NotificationModelTest | 47 | 18 кейсів станів, 28 недопустимих пар та одна перевірка кількості пар |
| BpmnScenarioTest | 12 | SC-01–SC-12, включно з конфліктом, тайм-аутом і збоєм запису |
| DomainInvariantsTest | 16 | Кратності, обмеження, права та граничні умови |
| JdbcIntegrationTest | 14 | Конкуренція, відкат, збереження історії, статистика й звільнення примірників |
| HttpApiTest | 5 | Справжні HTTP-запити до тестового сервера, права ролей, зміни стану та перевірка полів |
| **Разом** | **94** | **0 невдалих, 0 помилок, 0 пропущених** |

Усі 30 кейсів №10 мають окремі `@DisplayName` від ТК-01 до ТК-30. У матриці 6 × 6 можливі 36 пар. Для 8 передбачені переходи, решта 28 перевіряються параметризовано. Порівнюються знімки, слід переходів і виклики входу та виходу. Для контрольних строків використано підмінний годинник.

```java
    @ParameterizedTest(name="Прихований шлях: {0} × {1}") @MethodSource("hidden")
    void everyHiddenPathPreservesState(NotificationPhase state,NotificationEvent event){
        MutableClock clock=new MutableClock(Instant.EPOCH);Notification n=ModelCases.drive(state,clock);Observer observer=new Observer();n.observe(observer);
        Notification.Snapshot before=n.snapshot();assertFalse(n.fire(event,1,true,clock.instant().plusSeconds(600)));
        assertEquals(before,n.snapshot());assertEquals(0,observer.entered);assertEquals(0,observer.exited);assertTrue(n.trace().isEmpty());
    }
```

За загальним лічильником JaCoCo покрито **502 із 546 рядків (91,94%)** і **426 із 567 гілок (75,13%)**. Результат стосується Java-коду під час `verify`. Повторний запуск 14 JDBC-тестів на PostgreSQL 16.4 пройшов успішно й не збільшує загальної кількості унікальних тестів.

[JUnit XML](evidence/lab11_junit.xml) · [Повтор на PostgreSQL](evidence/lab11_pg_junit.xml) · [JaCoCo XML](evidence/lab11_jacoco.xml) · [JaCoCo CSV](evidence/lab11_jacoco.csv) · [Підсумок](evidence/lab11_validation.json)

У текстових копіях XML вилучено службові властивості середовища та ідентифікатор сеансу. Для покриття взято загальний лічильник звіту XML. Сума рядків за класами в CSV може двічі врахувати один рядок із вкладеним класом.

### 3.6. Розгортання та димові перевірки

Для тестового розгортання передбачено Nginx, API, воркер і PostgreSQL. У демосередовищі використовуються HTTP та JDBC у локальній мережі. Цільові захищені з’єднання з №9 залишаються вимогою до робочого середовища.

[Діаграма розгортання](lab11_deployment.puml)

```plantuml
@startuml
title Університетська бібліотека · тестове розгортання
top to bottom direction
skinparam shadowing false
skinparam defaultFontName DejaVu Sans
skinparam componentStyle rectangle
node "Клієнт" as user {
  artifact "Браузер" as client
}
node "GitLab Runner\nзаплановане виконання" as ci {
  component "Maven · JUnit · JaCoCo" as mvn
  component "Docker Compose · smoke" as check
  mvn --> check : verify
}
node "Docker Engine · мережа Compose" as host {
  node "web · Nginx" as web {
    artifact "HTML / CSS / JS" as spa
  }
  node "app · Java 21" as api {
    artifact "library-api.jar\nWORKER_ENABLED=false" as rest
  }
  node "worker · Java 21" as worker {
    artifact "library-api.jar\nWORKER_ENABLED=true" as poll
    component "Демоадаптер MessageGateway" as gateway
    poll --> gateway : submit
  }
  database "db · PostgreSQL 16" as db
  storage "library-data" as volume
}
client --> spa : HTTP 8088 → 80
spa --> rest : /api та /health · 8080
check ..> rest : HTTP 8080
rest --> db : JDBC 5432
poll --> db : черга та таймери · 5432
db --> volume : дані
note right of poll
  Спільний образ з app.
  Порт worker не опубліковано.
end note
@enduml
```

[Dockerfile](Dockerfile)

```dockerfile
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -B -ntp dependency:go-offline
COPY models ./models
COPY src ./src
COPY web ./web
RUN mvn -B -ntp verify

FROM eclipse-temurin:21-jre-alpine
WORKDIR /app
RUN addgroup -S library && adduser -S library -G library
COPY --from=build /src/target/library-api.jar /app/library-api.jar
USER library
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=45s --retries=8 CMD wget -qO- http://127.0.0.1:8080/health || exit 1
ENTRYPOINT ["java","-jar","/app/library-api.jar"]
```

[Compose](docker-compose.yml)

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: library
      POSTGRES_USER: library
      POSTGRES_PASSWORD: ${DB_PASSWORD:?Set DB_PASSWORD in the environment or .env}
    volumes:
      - library-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U library -d library"]
      interval: 3s
      timeout: 3s
      retries: 20
  app:
    image: mapz-library:local
    build: .
    environment: &app-environment
      DB_URL: jdbc:postgresql://db:5432/library
      DB_USER: library
      DB_PASSWORD: ${DB_PASSWORD:?Set DB_PASSWORD}
      WORKER_ENABLED: "false"
      GATEWAY_MODE: demo-success
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "${BIND_ADDRESS:-127.0.0.1}:${API_PORT:-8080}:8080"
  worker:
    image: mapz-library:local
    pull_policy: never
    environment:
      <<: *app-environment
      WORKER_ENABLED: "true"
    depends_on:
      app:
        condition: service_healthy
      db:
        condition: service_healthy
  web:
    image: nginx:1.28-alpine
    volumes:
      - ./web:/usr/share/nginx/html:ro
      - ./web/nginx.conf:/etc/nginx/conf.d/default.conf:ro
    ports:
      - "${BIND_ADDRESS:-127.0.0.1}:${WEB_PORT:-8088}:80"
    depends_on:
      app:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://127.0.0.1/health || exit 1"]
      interval: 5s
      timeout: 3s
      retries: 12
volumes:
  library-data:
```

| Локальна перевірка | Підтверджений результат |
|---|---|
| [Java і PostgreSQL](evidence/lab11_http_smoke.json) | Пройдено 11 груп HTTP-перевірок. Створено читача й видання, зарезервовано примірник, оброблено повідомлення, перевірено видачу, продовження, повернення й заборони. Після перезапуску дані збереглися. |
| [Два Java-процеси](evidence/lab11_worker.json) | Окремий воркер підібрав нове повідомлення без ручного HTTP-виклику обробки. Після першої спроби зафіксовано SENT і запис аудиту. |
| [Автономний запуск](evidence/lab11_demo.json) | Пройдено 11 груп перевірок на H2 та повторне читання записів після зупинки й запуску JAR. |
| [Chromium](evidence/lab11_browser_checks.json) | Відкрито 10 сторінок. Перевірено пошук, скидання фільтрів, картку, реєстрацію, CSV, роль читача, бронювання, роль відвідувача та ширину 390 px у каталозі. Необроблених помилок JavaScript не зафіксовано. |

### 3.7. Конвеєр GitLab

`build` компілює джерела. `test` запускає Maven verify та публікує JUnit XML і покриття JaCoCo. `deploy_review` готує тимчасове середовище, перевіряє портал і API, перезапускає застосунок та вимагає нуль бронювань без сповіщення. [Конфігурація CI](.gitlab-ci.yml) розрахована на корінь проєкту.

```yaml
stages: [build, test, deploy]

default:
  image: maven:3.9-eclipse-temurin-21
  cache:
    key: maven-library
    paths: [.m2/repository]

variables:
  MAVEN_OPTS: "-Dmaven.repo.local=$CI_PROJECT_DIR/.m2/repository"

build:
  stage: build
  script:
    - mvn -B -ntp -DskipTests compile

test:
  stage: test
  script:
    - mvn -B -ntp verify
    - |
      LC_ALL=C awk -v RS='<' -F'"' '$1=="counter type=" && $2=="LINE" {missed=$4; covered=$6} END {if(missed+covered==0) exit 1; printf "Line coverage %.2f%%\n",100*covered/(missed+covered)}' target/site/jacoco/jacoco.xml
  coverage: '/Line coverage (\d+\.\d+)%/'
  artifacts:
    when: always
    reports:
      junit: target/surefire-reports/TEST-*.xml
    paths:
      - target/site/jacoco/
      - target/library-api.jar
    expire_in: 1 week

deploy_review:
  stage: deploy
  image: docker:27
  services:
    - name: docker:27-dind
      alias: docker
  variables:
    DOCKER_HOST: tcp://docker:2376
    DOCKER_TLS_CERTDIR: /certs
    DOCKER_TLS_VERIFY: "1"
    DOCKER_CERT_PATH: /certs/client
    BIND_ADDRESS: 0.0.0.0
  before_script:
    - apk add --no-cache python3
    - python3 scripts/lab11_prepare_env.py
  script:
    - docker info
    - docker compose up -d --build --wait --wait-timeout 180
    - wget -qO- http://docker:8088/health | grep -q UP
    - wget -qO- http://docker:8088/ | grep -q 'app.js'
    - python3 scripts/lab11_smoke.py --base http://docker:8080
    - docker compose restart app
    - python3 scripts/lab11_smoke.py --base http://docker:8080 --check-persistence
    - |
      orphan_count="$(docker compose exec -T db psql -U library -d library -v ON_ERROR_STOP=1 -tAc 'SELECT COUNT(*) FROM reservations r LEFT JOIN notifications n ON n.reservation_id=r.id WHERE n.id IS NULL')"
      test "$orphan_count" -eq 0
  after_script:
    - docker compose logs --no-color > compose.log
    - docker compose down -v
  artifacts:
    when: always
    paths: [compose.log, evidence/lab11_http_smoke.json]
    expire_in: 1 week
```

**Статус розгортання.** Файли YAML прочитано парсером, синтаксис команд перевірено оболонкою, обчислення покриття виконано на локальному XML. Docker Engine та GitLab Runner у середовищі перевірки недоступні. Контейнерне складання та віддалений конвеєр потребують окремого запуску. Зеленого статусу останнього коміту поки немає.

## 4. Узгодженість з попередніми лабораторними

### 4.1. Простежуваність

У таблиці наведено назви методів із локального JUnit-звіту. Позначення TC відповідають тестам станів, SC — сценаріям BPMN. [Окрема таблиця](docs/lab11_traceability.md).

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

### 4.2. Зміни моделей

| № | Виявлена розбіжність | Запропонована зміна моделі | Стан і перевірка |
|---|---|---|---|
| M1 | У №2 сповіщення мало тільки три значення стану й дві операції. Для паузи потрібно розрізняти Queued та Ready, хоча обидві фази дають PENDING. | Зробити `/state` похідним за `statusOf` з №7, додати фазу, історію, ознаки входу й операції обробки результату. | Унесено до робочої діаграми й словника. Перевірено TC-03, TC-04, TC-05. |
| M2 | На діаграмі №5 видно очікування, але після перезапуску для тайм-ауту потрібен момент початку очікування. | Для збереженої фази WaitingResult показати таймер з `startedAt` та правилом `now ≥ startedAt + 30 с`. Після виходу його слід прибрати. | Реалізовано в `notification_timers` та `recoverWaiting`. Уточнення для компонентної діаграми. Тест `persistedTimeout`. |
| M3 | У `Edition` відсутні рік видання, ISBN, категорія й опис, потрібні формі та фільтрам. | Додати до моделі представлення каталогу поля `pubYear`, `isbn`, `category`, `description` і два обчислювані лічильники примірників. | Дані зберігає `PrototypeStore`. Зміна моделі представлення запропонована окремо від доменного класу. Тести `editors`, `analyticsPeriod`. |
| M4 | Операція `updatePerson(p)` не пояснює, як знайти наявну особу та які дані змінювати. | У контракті задати пошук за UUID та оновлення імені й адреси. Ролі змінюються окремо. | Контракт реалізований через `Administrator.directory`. Тест `administrator`. |
| M5 | У BPMN воркер отримує сигнал після збереження, а в реалізації періодично читає збережену чергу. | Уточнити гілку сигналу як публікацію доступного після commit запису. Вказати окремий таймер опитування та відсутність очікування зовнішньої відповіді в HTTP-запиті. | Запропоновано для наступної редакції BPMN. Перевірено через `sc01`, `persistentWorker` і два окремі процеси. |

Відновлену початкову модель класів збережено у `lab02_classes_baseline.puml`. Робочий файл `lab02_classes.puml` додатково показує `Reservation.fulfill`. Файли №10 та очікування сценаріїв залишилися незмінними.

## 5. Використання ШІ

ШІ допоміг перенести моделі бібліотеки в Java, підготувати тести та зробити інтерфейс. Під час перевірки виявили помилки в записі сповіщень і підрахунку видач. Їх виправили та повторно запустили тести. Загальний журнал залишили доступним працівникам, а для читача зробили сторінку з його книгами.

Робочі завдання виконував Codex. Таблиця узагальнює виконану роботу. Використання Gemini або Google Antigravity не підтверджено.

| № | Завдання | Результат |
|---|---|---|
| 1 | Зібрати моделі бібліотеки та звірити назви. | Відновлено вихідний текст діаграми класів, підготовлено словник і правила для агента. |
| 2 | Перенести класи й зв’язки в Java. | Створено 11 класів, Renewable та обмеження для резервів і позичок. |
| 3 | Реалізувати переходи сповіщення. | Побудовано машину з шести фаз. Годинник можна підмінити в тестах. |
| 4 | Автоматизувати сценарії №10. | Створено 30 іменованих тестів і перевірку всіх 28 недопустимих пар. |
| 5 | Перевірити збереження даних за помилок. | Додано тести відкату транзакції, паралельного бронювання й повторного читання. |
| 6 | Зробити зручний прототип для демонстрації. | Створено 10 сторінок, заповнено базу, додано аналітику й журнал, перевірено роботу в браузері. |
| 7 | Підготувати розгортання та перевірки. | Описано чотири сервіси й три етапи CI. Локально перевірено Java та PostgreSQL. |

### Знайдені й виправлені дефекти

| № | Що було неправильно | Як виявлено | Виправлення та перевірка |
|---|---|---|---|
| D1 | Переноси рядків розривали Java-літерал у `download`. | Компілятор вказав на незакритий рядок. | Застосовано `String.join`. Застосунок збирається, завантаження тексту перевірено HTTP-запитом. |
| D2 | Запит додавання сповіщення мав 12 параметрів для 11 полів. | Перший запуск JDBC дав 4 невдалі перевірки та 5 помилок. Зіставлено SQL зі схемою. | Виправлено кількість параметрів. `atomicPair` та `rollback` проходять на H2 і PostgreSQL. |
| D3 | Після видачі губився зв’язок з резервом. | Зіставлено код з асоціацією 0..1 з №2. | Додано двобічний зв’язок, унікальний необов’язковий ключ і перевірки `reservedOwner`. |
| D4 | Під час продовження та перевірки права читача об’єкти блокувалися у різному порядку. | Вручну зіставлено вкладені блокування в `Loan` та `Reader`. | Першим блокується читач. Повторно перевірено продовження й повернення. |
| D5 | Кількість видач за місяць обмежувалася 14 точками графіка. | Зіставлено формулу інтерфейсу з кількістю рядків у БД. | Підсумок обчислено окремо за всі дні. `analyticsWholePeriod` перевіряє 19 видач і 14 точок. |
| D6 | Семиденний період охоплював зайву календарну дату. | Порівняно нижню межу SQL із першою датою графіка. | Початок періоду обчислюється від сьогодні мінус шість днів. `calendarWindow` звіряє суму. |
| D7 | Відхилену подію з `accepted=false` інтерфейс міг показати як успішну. | Перевірено контракт подій та обробники кнопок. | Інтерфейс перевіряє прапорець. `noticeCommands` підтверджує відмову на повторну паузу. |
| D8 | Загальний огляд показував читачеві службові події. | Переглянуто вибір даних для різних ролей. | Розділено огляд працівника й кабінет читача. `readerScope` та браузерна перевірка підтвердили розмежування. |

У конфігурації CI додатково виправлено прив’язку портів для Docker-in-Docker і передавання локального пароля між етапами скрипту. Ці зміни перевірено статично. Віддалений запуск ще потрібний.

## 6. Висновки

Моделі дали змогу перевірити, що один примірник не можна забронювати двічі, а помилка збереження сповіщення скасовує всю транзакцію. Якщо проблема виникає вже під час надсилання, чинне бронювання зберігається. Обмеження у три спроби діє в межах одного запуску воркера. Четверта загальна спроба можлива під час наступного запуску.

Найбільше користі від ШІ дали перенесення повторюваних сценаріїв і підготовка форм. Зіставлення з діаграмою класів виявило пропущений зв’язок резерву з позичкою, а перевірка на БД виявила помилку SQL. Для масштабування варто скоротити час утримання блокування рядка повідомлення під час очікування повтору. Для завершення вимог курсу залишаються окрема робота з інструментом Google і підтверджений запуск конвеєра на сервері університету.
