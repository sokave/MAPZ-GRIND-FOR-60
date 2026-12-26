package ua.ztu.mapz.library;

import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import javax.sql.DataSource;
import org.h2.jdbcx.JdbcDataSource;
import org.junit.jupiter.api.*;
import ua.ztu.mapz.library.infrastructure.*;
import ua.ztu.mapz.library.application.*;
import ua.ztu.mapz.library.domain.*;
import static org.junit.jupiter.api.Assertions.*;
class JdbcIntegrationTest {
    final MutableClock clock=new MutableClock(Instant.parse("2026-01-10T12:00:00Z"));
    DataSource source(){
        String live=System.getProperty("live.pg.url");
        if(live!=null){
            org.springframework.jdbc.datasource.DriverManagerDataSource base=new org.springframework.jdbc.datasource.DriverManagerDataSource(live,"library","");
            String schema="test_"+UUID.randomUUID().toString().replace("-","");
            new org.springframework.jdbc.core.JdbcTemplate(base).execute("CREATE SCHEMA "+schema);
            return new org.springframework.jdbc.datasource.DriverManagerDataSource(live+"?currentSchema="+schema,"library","");
        }
        JdbcDataSource ds=new JdbcDataSource();ds.setURL("jdbc:h2:mem:"+UUID.randomUUID()+";MODE=PostgreSQL;DB_CLOSE_DELAY=-1");return ds;
    }
    @Test @DisplayName("Аналітика: підсумок періоду не обмежено 14 точками графіка") void analyticsWholePeriod(){DataSource ds=source();JdbcLibraryStore core=new JdbcLibraryStore(ds,clock);core.initialize();PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();assertEquals(19,p.analytics(30).get("loanCount"));assertEquals(14,((java.util.List<?>)p.analytics(30).get("daily")).size());}
    @Test @DisplayName("Відновлення: збережене очікування завершується тайм-аутом після 30 секунд") void persistedTimeout(){JdbcLibraryStore s=new JdbcLibraryStore(source(),clock);s.initialize();String id=s.reserve(JdbcLibraryStore.DEMO_READER,"copy-1").notificationId();s.event(id,NotificationEvent.PREPARE,1,false,null);s.event(id,NotificationEvent.SEND,1,false,null);assertEquals(0,s.recoverWaiting());clock.set(clock.instant().plusSeconds(30));assertEquals(1,s.recoverWaiting());assertEquals(NotificationPhase.RetryWait,s.load(id).phase());assertEquals(clock.instant().plusSeconds(300),s.load(id).snapshot().retryAt());assertEquals(1,s.counts().get("active"));}
    @Test @DisplayName("JDBC: атомарна пара і строк 48 годин") void atomicPair(){JdbcLibraryStore s=new JdbcLibraryStore(source(),clock);s.initialize();assertEquals(BookingProcess.Code.SAVED,s.reserve(JdbcLibraryStore.DEMO_READER,"copy-1").code());assertEquals(Map.of("reservations",1,"notifications",1,"active",1),s.counts());}
    @Test @DisplayName("JDBC: помилка між Reservation і Notification відкидає всю транзакцію") void rollback(){
        DataSource ds=source();JdbcLibraryStore good=new JdbcLibraryStore(ds,clock);good.initialize();JdbcLibraryStore broken=new JdbcLibraryStore(ds,clock,()->{throw new IllegalStateException("контрольний збій");});
        assertEquals(BookingProcess.Code.ERROR,broken.reserve(JdbcLibraryStore.DEMO_READER,"copy-1").code());assertEquals(Map.of("reservations",0,"notifications",0,"active",0),good.counts());assertTrue(good.available("copy-1"));
    }
    @Test @DisplayName("JDBC: три резерви дозволено, четвертий відхиляється") void quota(){JdbcLibraryStore s=new JdbcLibraryStore(source(),clock);s.initialize();for(int i=1;i<=3;i++)assertEquals(BookingProcess.Code.SAVED,s.reserve(JdbcLibraryStore.DEMO_READER,"copy-"+i).code());assertEquals(BookingProcess.Code.DENIED,s.reserve(JdbcLibraryStore.DEMO_READER,"copy-4").code());assertEquals(3,s.counts().get("notifications"));}
    @Test @DisplayName("JDBC: конкурентний commit одного примірника") void concurrent()throws Exception{JdbcLibraryStore s=new JdbcLibraryStore(source(),clock);s.initialize();try(ExecutorService pool=Executors.newVirtualThreadPerTaskExecutor()){List<Future<BookingProcess.Commit>> f=pool.invokeAll(List.of(()->s.reserve(JdbcLibraryStore.DEMO_READER,"copy-1"),()->s.reserve(JdbcLibraryStore.DEMO_READER,"copy-1")));assertEquals(1,f.stream().filter(x->{try{return x.get().code()==BookingProcess.Code.SAVED;}catch(Exception e){throw new RuntimeException(e);}}).count());}assertEquals(1,s.counts().get("active"));}
    @Test @DisplayName("JDBC: воркер читає, обробляє та зберігає SENT") void persistentWorker(){JdbcLibraryStore s=new JdbcLibraryStore(source(),clock);s.initialize();BookingProcess.Commit c=s.reserve(JdbcLibraryStore.DEMO_READER,"copy-1");NotificationWorker w=new NotificationWorker(x->CompletableFuture.completedFuture(true),clock::until,DeliveryAttempt.REAL);assertEquals(NotificationWorker.Status.SENT,s.processNext(w).status());assertEquals(NotificationPhase.Sent,s.load(c.notificationId()).phase());assertEquals(1,s.counts().get("active"));}
    @Test @DisplayName("JDBC: історія паузи переживає повторне читання") void persistentHistory(){DataSource ds=source();JdbcLibraryStore s=new JdbcLibraryStore(ds,clock);s.initialize();String id=s.reserve(JdbcLibraryStore.DEMO_READER,"copy-1").notificationId();assertTrue(s.event(id,NotificationEvent.PAUSE,1,false,null));JdbcLibraryStore reloaded=new JdbcLibraryStore(ds,clock);assertEquals(NotificationPhase.Queued,reloaded.load(id).snapshot().resumeTo());assertTrue(reloaded.event(id,NotificationEvent.RESUME,1,false,null));assertEquals(NotificationPhase.Queued,reloaded.load(id).phase());}
    @Test @DisplayName("Прототип: дані заповнено один раз, статистика відповідає рядкам") void seedAndAnalytics(){DataSource ds=source();JdbcLibraryStore core=new JdbcLibraryStore(ds,clock);core.initialize();PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();p.initialize();assertEquals(18,p.editions().size());assertEquals(24,p.readers().size());assertEquals(54,p.copies().size());assertEquals(15,p.reservations().size());assertEquals(19,p.loans().size());assertEquals(72,p.logs().size());assertEquals(8,p.dashboard().get("activeReservations"));assertEquals(4,p.dashboard().get("overdueLoans"));assertNotNull(p.analytics(30).get("daily"));}
    @Test @DisplayName("Прототип: видача, одноразове продовження, повернення й аудит") void fullLoanFlow(){DataSource ds=source();JdbcLibraryStore core=new JdbcLibraryStore(ds,clock);core.initialize();PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();String id=p.issue(JdbcLibraryStore.DEMO_READER,"copy-50","Тест").get("id").toString();p.renew(id,JdbcLibraryStore.DEMO_READER,false,"Тест");assertThrows(TransitionRejectedException.class,()->p.renew(id,JdbcLibraryStore.DEMO_READER,false,"Тест"));p.returnLoan(id,"Тест");assertEquals(75,p.logs().size());}
    @Test @DisplayName("Прототип: скасування резерву звільняє примірник без видалення історії") void cancellation(){DataSource ds=source();JdbcLibraryStore core=new JdbcLibraryStore(ds,clock);core.initialize();PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();Map<String,Object> row=p.reservations().stream().filter(x->x.get("state").equals("ACTIVE")).findFirst().orElseThrow();p.cancel(row.get("id").toString(),JdbcLibraryStore.DEMO_READER,true,"Тест");assertEquals(15,p.reservations().size());assertEquals(7,p.dashboard().get("activeReservations"));assertTrue(core.available(row.get("copy_id").toString()));}
    @Test @DisplayName("Прототип: CRUD видання й читача, блокування, ролі") void editors(){DataSource ds=source();JdbcLibraryStore core=new JdbcLibraryStore(ds,clock);core.initialize();PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();String reader=p.saveReader(Map.of("name","Новий читач","email","new@demo.example","validUntil","2030-01-01"),"Тест");p.block(reader,true,"Тест");p.roles(reader,List.of("READER","LIBRARIAN"),"Тест");String book=p.saveEdition(null,Map.of("title","Нове видання","author","Автор","category","Дані","year",2025,"copies",2,"downloadAllowed",true),"Тест");assertEquals(19,p.editions().size());assertEquals(25,p.readers().size());assertEquals(56,p.copies().size());assertThrows(TransitionRejectedException.class,()->p.download(book,reader,"Тест"));}

    @Test @DisplayName("JDBC — через 48 годин усі активні тестові бронювання звільняють примірники")
    void releaseExpired(){
        DataSource ds=source();JdbcLibraryStore core=new JdbcLibraryStore(ds,clock);core.initialize();
        PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();
        assertEquals(0,p.expire());
        clock.set(clock.instant().plus(Duration.ofHours(48)));
        assertEquals(8,p.expire());assertEquals(0,p.expire());
        assertEquals(0,p.dashboard().get("activeReservations"));
        assertTrue(core.available("copy-19"));assertEquals(15,p.notices().size());
    }
    @Test @DisplayName("Аналітика — сім календарних днів включають сьогодні")
    void calendarWindow(){
        DataSource ds=source();JdbcLibraryStore core=new JdbcLibraryStore(ds,clock);core.initialize();
        PrototypeStore p=new PrototypeStore(ds,clock);p.initialize();
        var report=p.analytics(7);
        int daily=((List<?>)report.get("daily")).stream().mapToInt(row->((Number)((Map<?,?>)row).get("loans")).intValue()).sum();
        assertEquals(daily,report.get("loanCount"));
    }
}
