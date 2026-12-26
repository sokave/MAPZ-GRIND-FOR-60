package ua.ztu.mapz.library.infrastructure;

import java.time.*;
import java.sql.Timestamp;
import java.util.*;
import javax.sql.DataSource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import ua.ztu.mapz.library.domain.TransitionRejectedException;
/** Проєкції інтерфейсу, синтетичний набір і журнал. Предметні обмеження №2 збережені. */
public final class PrototypeStore {
    private final JdbcTemplate db;private final TransactionTemplate tx;private final Clock clock;
    public PrototypeStore(DataSource ds,Clock clock){db=new JdbcTemplate(ds);tx=new TransactionTemplate(new DataSourceTransactionManager(ds));this.clock=clock;}
    public void initialize(){
        for(String sql:List.of(
          "CREATE TABLE IF NOT EXISTS editions(id VARCHAR(36) PRIMARY KEY,title VARCHAR(240) NOT NULL,author VARCHAR(160) NOT NULL,category VARCHAR(100) NOT NULL,pub_year INT NOT NULL,isbn VARCHAR(30),description VARCHAR(2000),download_allowed BOOLEAN NOT NULL)",
          "ALTER TABLE copies ADD COLUMN IF NOT EXISTS edition_id VARCHAR(36)",
          "ALTER TABLE copies ADD COLUMN IF NOT EXISTS location VARCHAR(80) DEFAULT 'Абонемент'",
          "ALTER TABLE copies ADD COLUMN IF NOT EXISTS circulating BOOLEAN DEFAULT TRUE",
          "ALTER TABLE readers ADD COLUMN IF NOT EXISTS card_no VARCHAR(40)",
          "ALTER TABLE readers ADD COLUMN IF NOT EXISTS joined_on DATE",
          "ALTER TABLE readers ADD COLUMN IF NOT EXISTS roles VARCHAR(80) DEFAULT 'READER'",
          "CREATE TABLE IF NOT EXISTS loans(id VARCHAR(36) PRIMARY KEY,reader_id VARCHAR(36) NOT NULL REFERENCES readers(id),copy_id VARCHAR(60) NOT NULL REFERENCES copies(id),issued_on DATE NOT NULL,due_on DATE NOT NULL,returned_on DATE,renewals INT NOT NULL CHECK(renewals BETWEEN 0 AND 1),reservation_id VARCHAR(36) UNIQUE REFERENCES reservations(id))",
          "ALTER TABLE loans ADD COLUMN IF NOT EXISTS reservation_id VARCHAR(36) REFERENCES reservations(id)",
          "CREATE TABLE IF NOT EXISTS audit_events(id VARCHAR(36) PRIMARY KEY,created_at TIMESTAMP NOT NULL,actor_name VARCHAR(160) NOT NULL,action_code VARCHAR(80) NOT NULL,entity_name VARCHAR(40) NOT NULL,entity_id VARCHAR(80),result_code VARCHAR(30) NOT NULL,details VARCHAR(2000))"))db.execute(sql);
        if(number("SELECT COUNT(*) FROM editions")==0)seed();
    }
    private static String id(String source){return UUID.nameUUIDFromBytes(source.getBytes(java.nio.charset.StandardCharsets.UTF_8)).toString();}
    private void seed(){tx.executeWithoutResult(status->{
        db.update("DELETE FROM notifications");db.update("DELETE FROM active_reservations");db.update("DELETE FROM reservations");db.update("DELETE FROM loans");db.update("DELETE FROM copies");db.update("DELETE FROM readers");
        String[] titles={"Моделювання програмних систем","Чиста архітектура застосунків","Практична Java","Алгоритми: від ідеї до коду","Проєктування баз даних","Інженерія вимог","Тестування програмного забезпечення","Безпека вебзастосунків","Розподілені системи","Інтерфейси, зручні для людей","Аналітика даних на практиці","Командна розробка","Патерни об'єктного проєктування","Мережі та протоколи","Управління ІТ-проєктами","Дизайн цифрових продуктів","Хмарні технології","Математика для програмістів"};
        String[] authors={"Олена Мельник","Андрій Коваленко","Марія Бондар","Тарас Шевчук","Ірина Савчук","Дмитро Левченко"};
        String[] categories={"Моделювання","Архітектура","Програмування","Програмування","Дані","Моделювання","Програмування","Кібербезпека","Архітектура","Дизайн","Дані","Менеджмент","Архітектура","Кібербезпека","Менеджмент","Дизайн","Дані","Програмування"};
        String[] people={"Артур Некрасов","Анна Коваленко","Богдан Мельник","Вікторія Савчук","Данило Бондар","Єлизавета Ткачук","Іван Шевчук","Катерина Мороз","Максим Левченко","Назар Романюк","Олена Кравчук","Павло Петренко","Роман Дорошенко","Софія Іваненко","Тарас Лисенко","Юлія Поліщук","Аліна Марченко","Владислав Гончар","Дарина Козак","Захар Білик","Ілля Павленко","Марія Олійник","Олександр Сидоренко","Христина Мазур"};
        for(int i=0;i<people.length;i++)db.update("INSERT INTO readers(id,name,email,valid_until,blocked,overdue,card_no,joined_on,roles) VALUES(?,?,?,?,?,?,?,?,?)",
          readerId(i),people[i],"reader"+(i+1)+"@demo.university.example",java.sql.Date.valueOf(LocalDate.now(clock).plusDays(i==20 || i==22?-10:180+i)),i==18 || i==21,false,"ЧК-"+String.format("%04d",i+1),java.sql.Date.valueOf(LocalDate.now(clock).minusDays(20L+i*11)),i==0?"READER,LIBRARIAN,ADMINISTRATOR":"READER");
        for(int i=0;i<titles.length;i++){
            db.update("INSERT INTO editions VALUES(?,?,?,?,?,?,?,?)",id("edition-"+i),titles[i],authors[i%authors.length],categories[i],2020+i%6,"978-0-000-"+String.format("%04d",i+1),"Навчальне видання з практичними прикладами, контрольними запитаннями та вправами. Тестовий запис каталогу для перевірки пошуку й бібліотечних операцій.",i%3==0);
            for(int j=0;j<3;j++)db.update("INSERT INTO copies(id,title,state,edition_id,location,circulating) VALUES(?,?,?,?,?,?)","copy-"+(i*3+j+1),titles[i],"AVAILABLE",id("edition-"+i),j==2?"Читальна зала":"Абонемент · стелаж "+(i%5+1),true);
        }
        for(int i=0;i<18;i++){
            boolean returned=i>=12;LocalDate issued=LocalDate.now(clock).minusDays(i<4?18:3+i%7);
            db.update("INSERT INTO loans VALUES(?,?,?,?,?,?,?,?)",id("loan-"+i),readerId(i+1),"copy-"+(i+1),java.sql.Date.valueOf(issued),java.sql.Date.valueOf(issued.plusDays(14)),returned?java.sql.Date.valueOf(LocalDate.now(clock).minusDays(1)):null,0,null);
            if(!returned)db.update("UPDATE copies SET state='LOANED' WHERE id=?","copy-"+(i+1));
        }
        String[] phases={"Sent","Sent","Paused","RetryWait","Queued","Ready","Sent","Queued","Sent","Sent","WaitingResult","Sent","Sent","Sent","Paused"};
        for(int i=0;i<15;i++){
            String r=id("reservation-"+i),copy="copy-"+(19+i);String state=i<8?"ACTIVE":i<12?"CANCELLED":i<14?"EXPIRED":"FULFILLED";
            Instant created=clock.instant().minus(Duration.ofHours(i<8?i*3:72L+i));
            db.update("INSERT INTO reservations VALUES(?,?,?,?,?,?)",r,readerId(i),copy,Timestamp.from(created),Timestamp.from(created.plus(Duration.ofHours(48))),state);
            if(i==14)db.update("INSERT INTO loans VALUES(?,?,?,?,?,?,?,?)",id("fulfilled-loan"),readerId(i),copy,java.sql.Date.valueOf(LocalDate.now(clock).minusDays(3)),java.sql.Date.valueOf(LocalDate.now(clock).plusDays(11)),java.sql.Date.valueOf(LocalDate.now(clock).minusDays(1)),0,r);
            if(i<8){db.update("INSERT INTO active_reservations VALUES(?,?,?)",copy,r,readerId(i));db.update("UPDATE copies SET state='RESERVED' WHERE id=?",copy);}
            String phase=phases[i];boolean queued=phase.equals("Queued"),paused=phase.equals("Paused");boolean attempted=phase.equals("Sent")||phase.equals("RetryWait")||phase.equals("WaitingResult");
            db.update("INSERT INTO notifications VALUES(?,?,?,?,?,?,?,?,?,?,?)",id("notice-"+i),r,"reader"+(i+1)+"@demo.university.example","Підтвердження бронювання "+r,phase,attempted?1L:0L,phase.equals("RetryWait")?Timestamp.from(clock.instant().plusSeconds(300)):null,paused?"Ready":null,!queued,phase.equals("WaitingResult"),phase.equals("Sent"));
            if(phase.equals("WaitingResult"))db.update("INSERT INTO notification_timers VALUES(?,?)",id("notice-"+i),Timestamp.from(clock.instant()));
        }
        for(int i=0;i<72;i++)db.update("INSERT INTO audit_events VALUES(?,?,?,?,?,?,?,?)",id("audit-"+i),Timestamp.from(clock.instant().minus(Duration.ofHours(i*9L))),people[i%people.length],i%4==0?"RESERVATION_CREATED":i%4==1?"LOAN_ISSUED":i%4==2?"BOOK_RETURNED":"NOTIFICATION_SENT",i%2==0?"Reservation":"Loan","demo-"+(i+1),i%13==0?"REJECTED":"SUCCESS",i%13==0?"Перевірка права читача: операцію відхилено":"Синтетичний запис для оцінювання інтерфейсу");
    });}
    public static String readerId(int i){return i==0?JdbcLibraryStore.DEMO_READER:UUID.nameUUIDFromBytes(("reader-"+i).getBytes(java.nio.charset.StandardCharsets.UTF_8)).toString();}
    private int number(String sql,Object...args){return db.queryForObject(sql,Integer.class,args);}
    private List<Map<String,Object>> q(String sql,Object...args){
        return db.queryForList(sql,args).stream().map(row->{Map<String,Object> n=new LinkedHashMap<>();row.forEach((k,v)->n.put(k.toLowerCase(Locale.ROOT),v));return n;}).toList();
    }
    private static void ensure(boolean b,String message){if(!b)throw new TransitionRejectedException(message);}
    public void audit(String actor,String action,String entity,String entityId,String result,String details){db.update("INSERT INTO audit_events VALUES(?,?,?,?,?,?,?,?)",UUID.randomUUID().toString(),Timestamp.from(clock.instant()),actor,action,entity,entityId,result,details==null?"":details.substring(0,Math.min(1900,details.length())));}
    public List<Map<String,Object>> editions(){return q("SELECT e.*,COUNT(c.id) AS total_copies,SUM(CASE WHEN c.state='AVAILABLE' AND c.circulating=TRUE THEN 1 ELSE 0 END) AS available_copies FROM editions e LEFT JOIN copies c ON c.edition_id=e.id GROUP BY e.id ORDER BY e.title");}
    public List<Map<String,Object>> copies(){return q("SELECT c.*,e.author,e.category FROM copies c LEFT JOIN editions e ON e.id=c.edition_id ORDER BY c.id");}
    public List<Map<String,Object>> readers(){return q("SELECT r.*,(SELECT COUNT(*) FROM active_reservations a WHERE a.reader_id=r.id) AS active_reservations,(SELECT COUNT(*) FROM loans l WHERE l.reader_id=r.id AND l.returned_on IS NULL) AS active_loans,(SELECT COUNT(*) FROM loans l WHERE l.reader_id=r.id AND l.returned_on IS NULL AND l.due_on<?) AS overdue_loans FROM readers r ORDER BY r.name",java.sql.Date.valueOf(LocalDate.now(clock)));}
    public List<Map<String,Object>> reservations(){return q("SELECT r.*,p.name AS reader_name,p.email,c.title,c.location,n.id AS notification_id,n.phase AS notification_phase FROM reservations r JOIN readers p ON p.id=r.reader_id JOIN copies c ON c.id=r.copy_id JOIN notifications n ON n.reservation_id=r.id ORDER BY r.created_at DESC");}
    public List<Map<String,Object>> loans(){return q("SELECT l.*,r.name AS reader_name,c.title,c.location,CASE WHEN l.returned_on IS NOT NULL THEN 'RETURNED' WHEN l.due_on<? THEN 'OVERDUE' ELSE 'ACTIVE' END AS status FROM loans l JOIN readers r ON r.id=l.reader_id JOIN copies c ON c.id=l.copy_id ORDER BY l.issued_on DESC",java.sql.Date.valueOf(LocalDate.now(clock)));}
    public List<Map<String,Object>> notices(){return q("SELECT n.*,r.reader_id,r.created_at,p.name AS reader_name,c.title FROM notifications n JOIN reservations r ON r.id=n.reservation_id JOIN readers p ON p.id=r.reader_id JOIN copies c ON c.id=r.copy_id ORDER BY r.created_at DESC");}
    public List<Map<String,Object>> logs(){return q("SELECT * FROM audit_events ORDER BY created_at DESC LIMIT 1000");}
    public Map<String,Object> dashboard(){
        Map<String,Object> m=new LinkedHashMap<>();m.put("editions",number("SELECT COUNT(*) FROM editions"));m.put("copies",number("SELECT COUNT(*) FROM copies"));
        m.put("available",number("SELECT COUNT(*) FROM copies WHERE state='AVAILABLE'"));m.put("readers",number("SELECT COUNT(*) FROM readers"));
        m.put("activeReservations",number("SELECT COUNT(*) FROM active_reservations"));m.put("activeLoans",number("SELECT COUNT(*) FROM loans WHERE returned_on IS NULL"));
        m.put("overdueLoans",number("SELECT COUNT(*) FROM loans WHERE returned_on IS NULL AND due_on<?",java.sql.Date.valueOf(LocalDate.now(clock))));
        m.put("sent",number("SELECT COUNT(*) FROM notifications WHERE phase='Sent'"));m.put("noticeTotal",number("SELECT COUNT(*) FROM notifications"));
        m.put("pendingNotices",number("SELECT COUNT(*) FROM notifications WHERE phase<>'Sent'"));m.put("blockedReaders",number("SELECT COUNT(*) FROM readers WHERE blocked=TRUE"));
        m.put("recentActivity",logs().stream().limit(7).toList());m.put("generatedAt",clock.instant());return m;
    }
    public Map<String,Object> analytics(int days){
        ensure(days==7||days==30||days==90,"Невідомий період");LocalDate firstDay=LocalDate.now(clock).minusDays(days-1L);Timestamp from=Timestamp.from(firstDay.atStartOfDay(ZoneOffset.UTC).toInstant());
        List<Map<String,Object>> daily=new ArrayList<>();
        for(int i=Math.min(days,14)-1;i>=0;i--){LocalDate d=LocalDate.now(clock).minusDays(i);daily.add(Map.of("date",d.toString(),"reservations",number("SELECT COUNT(*) FROM reservations WHERE created_at>=? AND created_at<?",Timestamp.from(d.atStartOfDay(ZoneOffset.UTC).toInstant()),Timestamp.from(d.plusDays(1).atStartOfDay(ZoneOffset.UTC).toInstant())),"loans",number("SELECT COUNT(*) FROM loans WHERE issued_on=?",java.sql.Date.valueOf(d))));}
        return Map.of("days",days,"daily",daily,"loanCount",number("SELECT COUNT(*) FROM loans WHERE issued_on>=?",java.sql.Date.valueOf(firstDay)),"categories",q("SELECT e.category,COUNT(c.id) AS count FROM editions e JOIN copies c ON c.edition_id=e.id GROUP BY e.category ORDER BY count DESC"),
          "popular",q("SELECT e.title,e.author,(SELECT COUNT(*) FROM reservations r JOIN copies c2 ON c2.id=r.copy_id WHERE c2.edition_id=e.id AND r.created_at>=?)+(SELECT COUNT(*) FROM loans l JOIN copies c3 ON c3.id=l.copy_id WHERE c3.edition_id=e.id AND l.issued_on>=?) AS uses FROM editions e ORDER BY uses DESC,e.title LIMIT 6",from,java.sql.Date.valueOf(firstDay)),
          "noticeStates",q("SELECT phase,COUNT(*) AS count FROM notifications GROUP BY phase"),"copyStates",q("SELECT state,COUNT(*) AS count FROM copies GROUP BY state"),"overview",dashboard());
    }
    private boolean eligible(String reader){return number("SELECT COUNT(*) FROM readers WHERE id=? AND blocked=FALSE AND valid_until>=?",reader,java.sql.Date.valueOf(LocalDate.now(clock)))==1 && number("SELECT COUNT(*) FROM loans WHERE reader_id=? AND returned_on IS NULL AND due_on<?",reader,java.sql.Date.valueOf(LocalDate.now(clock)))==0;}
    public Map<String,Object> issue(String reader,String copy,String actor){return tx.execute(s->{
        ensure(!q("SELECT id FROM readers WHERE id=? FOR UPDATE",reader).isEmpty(),"Читача не знайдено");
        List<Map<String,Object>> c=q("SELECT * FROM copies WHERE id=? FOR UPDATE",copy);ensure(!c.isEmpty(),"Примірник не знайдено");
        ensure(eligible(reader),"Квиток нечинний, читач заблокований або є прострочення");ensure(number("SELECT COUNT(*) FROM loans WHERE reader_id=? AND returned_on IS NULL",reader)<5,"Досягнуто ліміту п'яти позичок");
        ensure(Boolean.TRUE.equals(c.getFirst().get("circulating")),"Примірник не видається");String state=c.getFirst().get("state").toString();String reservationId=null;
        if(state.equals("RESERVED")){
            List<Map<String,Object>> a=q("SELECT r.* FROM active_reservations a JOIN reservations r ON r.id=a.reservation_id WHERE a.copy_id=? AND a.reader_id=?",copy,reader);
            ensure(!a.isEmpty() && ((Timestamp)a.getFirst().get("expires_at")).toInstant().isAfter(clock.instant()),"Примірник зарезервовано іншим читачем або резерв прострочено");
            reservationId=a.getFirst().get("id").toString();db.update("UPDATE reservations SET state='FULFILLED' WHERE id=?",reservationId);db.update("DELETE FROM active_reservations WHERE copy_id=?",copy);
        }else ensure(state.equals("AVAILABLE"),"Примірник недоступний");
        String id=UUID.randomUUID().toString();LocalDate on=LocalDate.now(clock);
        db.update("INSERT INTO loans VALUES(?,?,?,?,?,?,?,?)",id,reader,copy,java.sql.Date.valueOf(on),java.sql.Date.valueOf(on.plusDays(14)),null,0,reservationId);db.update("UPDATE copies SET state='LOANED' WHERE id=?",copy);
        audit(actor,"LOAN_ISSUED","Loan",id,"SUCCESS","Видано на 14 днів; "+copy);return Map.of("id",id,"dueOn",on.plusDays(14).toString());
    });}
    public void returnLoan(String loan,String actor){tx.executeWithoutResult(s->{
        List<Map<String,Object>> rows=q("SELECT * FROM loans WHERE id=? FOR UPDATE",loan);ensure(!rows.isEmpty(),"Позичку не знайдено");Map<String,Object> l=rows.getFirst();ensure(l.get("returned_on")==null,"Книгу вже повернуто");
        db.update("UPDATE loans SET returned_on=? WHERE id=?",java.sql.Date.valueOf(LocalDate.now(clock)),loan);db.update("UPDATE copies SET state='AVAILABLE' WHERE id=?",l.get("copy_id"));audit(actor,"BOOK_RETURNED","Loan",loan,"SUCCESS","Примірник знову доступний");
    });}
    public Map<String,Object> renew(String loan,String reader,boolean staff,String actor){return tx.execute(s->{
        List<Map<String,Object>> rows=q("SELECT * FROM loans WHERE id=? FOR UPDATE",loan);ensure(!rows.isEmpty(),"Позичку не знайдено");Map<String,Object> l=rows.getFirst();
        ensure(staff||l.get("reader_id").equals(reader),"Позичка належить іншому читачеві");ensure(l.get("returned_on")==null,"Книгу вже повернуто");
        LocalDate due=((java.sql.Date)l.get("due_on")).toLocalDate();ensure(!LocalDate.now(clock).isAfter(due),"Прострочену позичку не можна продовжити");ensure(((Number)l.get("renewals")).intValue()==0,"Продовження вже використано");
        ensure(eligible(l.get("reader_id").toString()),"Читач не має права продовження");ensure(number("SELECT COUNT(*) FROM copies WHERE id=? AND circulating=TRUE",l.get("copy_id"))==1,"Примірник не видається");
        LocalDate next=due.plusDays(14);db.update("UPDATE loans SET due_on=?,renewals=1 WHERE id=?",java.sql.Date.valueOf(next),loan);audit(actor,"LOAN_RENEWED","Loan",loan,"SUCCESS","Новий строк: "+next);return Map.of("dueOn",next.toString());
    });}
    public void cancel(String reservation,String reader,boolean staff,String actor){tx.executeWithoutResult(s->{
        List<Map<String,Object>> rows=q("SELECT * FROM reservations WHERE id=? FOR UPDATE",reservation);ensure(!rows.isEmpty(),"Бронювання не знайдено");Map<String,Object> r=rows.getFirst();
        ensure(staff||r.get("reader_id").equals(reader),"Бронювання належить іншому читачеві");ensure(r.get("state").equals("ACTIVE"),"Бронювання вже завершено");
        db.update("UPDATE reservations SET state='CANCELLED' WHERE id=?",reservation);db.update("DELETE FROM active_reservations WHERE reservation_id=?",reservation);db.update("UPDATE copies SET state='AVAILABLE' WHERE id=?",r.get("copy_id"));audit(actor,"RESERVATION_CANCELLED","Reservation",reservation,"SUCCESS","Резерв скасовано; повідомлення збережено в історії");
    });}
    public int expire(){return tx.execute(s->{int count=0;for(Map<String,Object> r:q("SELECT * FROM reservations WHERE state='ACTIVE' AND expires_at<=? FOR UPDATE",Timestamp.from(clock.instant()))){
        db.update("UPDATE reservations SET state='EXPIRED' WHERE id=?",r.get("id"));db.update("DELETE FROM active_reservations WHERE reservation_id=?",r.get("id"));db.update("UPDATE copies SET state='AVAILABLE' WHERE id=?",r.get("copy_id"));audit("Система","RESERVATION_EXPIRED","Reservation",r.get("id").toString(),"SUCCESS","Минули 48 годин");count++;}return count;});}
    public String saveReader(Map<String,Object> data,String actor){
        String name=string(data,"name"),email=string(data,"email");ensure(!name.isBlank()&&email.contains("@"),"Вкажіть ім'я та коректну електронну адресу");
        String id=UUID.randomUUID().toString();LocalDate until=LocalDate.parse(string(data,"validUntil"));
        db.update("INSERT INTO readers(id,name,email,valid_until,blocked,overdue,card_no,joined_on,roles) VALUES(?,?,?,?,?,?,?,?,?)",id,name,email,java.sql.Date.valueOf(until),false,false,"ЧК-"+id.substring(0,8),java.sql.Date.valueOf(LocalDate.now(clock)),"READER");audit(actor,"READER_CREATED","Reader",id,"SUCCESS",name);return id;
    }
    public void updateReader(String id,Map<String,Object> data,String actor){
        String name=string(data,"name"),email=string(data,"email");ensure(!name.isBlank()&&email.contains("@"),"Заповніть ім'я та email");
        int changed=db.update("UPDATE readers SET name=?,email=?,valid_until=? WHERE id=?",name,email,java.sql.Date.valueOf(LocalDate.parse(string(data,"validUntil"))),id);ensure(changed==1,"Читача не знайдено");audit(actor,"READER_UPDATED","Reader",id,"SUCCESS",name);
    }
    public void block(String id,boolean blocked,String actor){ensure(db.update("UPDATE readers SET blocked=? WHERE id=?",blocked,id)==1,"Читача не знайдено");audit(actor,blocked?"READER_BLOCKED":"READER_UNBLOCKED","Reader",id,"SUCCESS",blocked?"Операції читача обмежено":"Доступ відновлено");}
    public void roles(String id,List<String> roles,String actor){ensure(!roles.isEmpty()&&Set.of("READER","LIBRARIAN","ADMINISTRATOR").containsAll(roles),"Некоректний набір ролей");ensure(db.update("UPDATE readers SET roles=? WHERE id=?",String.join(",",new TreeSet<>(roles)),id)==1,"Читача не знайдено");audit(actor,"ROLES_UPDATED","Reader",id,"SUCCESS",String.join(", ",roles));}
    public String saveEdition(String existing,Map<String,Object> data,String actor){return tx.execute(s->{
        String title=string(data,"title"),author=string(data,"author"),category=string(data,"category");ensure(!title.isBlank()&&!author.isBlank()&&!category.isBlank(),"Заповніть назву, автора та категорію");
        ensure(data.get("year") instanceof Number,"Вкажіть рік видання");int year=((Number)data.get("year")).intValue();ensure(year>=1450&&year<=LocalDate.now(clock).getYear()+1,"Перевірте рік видання");
        String id=existing==null?UUID.randomUUID().toString():existing;boolean allowed=Boolean.TRUE.equals(data.get("downloadAllowed"));
        if(existing==null){ensure(data.getOrDefault("copies",1) instanceof Number,"Вкажіть кількість примірників");int copies=((Number)data.getOrDefault("copies",1)).intValue();ensure(copies>=1&&copies<=20,"Кількість примірників: від 1 до 20");
            db.update("INSERT INTO editions VALUES(?,?,?,?,?,?,?,?)",id,title,author,category,year,string(data,"isbn"),string(data,"description"),allowed);
            for(int i=0;i<copies;i++)db.update("INSERT INTO copies(id,title,state,edition_id,location,circulating) VALUES(?,?,?,?,?,?)","inv-"+UUID.randomUUID().toString().substring(0,8),title,"AVAILABLE",id,"Абонемент",true);
        }else{ensure(db.update("UPDATE editions SET title=?,author=?,category=?,pub_year=?,isbn=?,description=?,download_allowed=? WHERE id=?",title,author,category,year,string(data,"isbn"),string(data,"description"),allowed,id)==1,"Видання не знайдено");db.update("UPDATE copies SET title=? WHERE edition_id=?",title,id);}
        audit(actor,existing==null?"EDITION_CREATED":"EDITION_UPDATED","Edition",id,"SUCCESS",title);return id;
    });}
    public void withdraw(String copy,String actor){tx.executeWithoutResult(s->{
        List<Map<String,Object>> rows=q("SELECT * FROM copies WHERE id=? FOR UPDATE",copy);ensure(!rows.isEmpty(),"Примірник не знайдено");ensure(rows.getFirst().get("state").equals("AVAILABLE"),"Можна списати лише доступний примірник");db.update("UPDATE copies SET state='WITHDRAWN',circulating=FALSE WHERE id=?",copy);audit(actor,"COPY_WITHDRAWN","Copy",copy,"SUCCESS","Примірник списано");
    });}
    public String download(String edition,String reader,String actor){ensure(eligible(reader),"Немає права завантаження");List<Map<String,Object>> rows=q("SELECT * FROM editions WHERE id=? AND download_allowed=TRUE",edition);ensure(!rows.isEmpty(),"Електронна версія недоступна");Map<String,Object> e=rows.getFirst();audit(actor,"EDITION_DOWNLOADED","Edition",edition,"SUCCESS",e.get("title").toString());return String.join(System.lineSeparator(),e.get("title").toString(),e.get("author").toString(),"","Демонстраційний електронний матеріал.","",e.get("description").toString());}
    public static String string(Map<String,Object> data,String key){Object value=data.get(key);return value==null?"":value.toString().strip();}
}
