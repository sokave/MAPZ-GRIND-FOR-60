package ua.ztu.mapz.library;

import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.*;
import ua.ztu.mapz.library.domain.*;
import ua.ztu.mapz.library.application.*;
import static org.junit.jupiter.api.Assertions.*;
class BpmnScenarioTest {
    static Edition edition(){return new Edition(UUID.randomUUID(),"Моделювання","Автор",Set.of("UML"),null,false,null);}
    void run(String id){
        JsonNode c=ModelCases.find("bpmn_cases",id);MutableClock clock=new MutableClock(Instant.EPOCH);
        Reader reader=new Reader(UUID.randomUUID(),"Читач","reader@university.example",clock);reader.activateCard("card",LocalDate.of(2030,1,1));
        AtomicInteger commits=new AtomicInteger(),confirmations=new AtomicInteger(),signals=new AtomicInteger();AtomicReference<Notification> notice=new AtomicReference<>();
        BookingProcess.Port port=new BookingProcess.Port(){
            public boolean eligible(){return c.path("eligible").asBoolean(true);}public boolean available(){return c.path("available").asBoolean(true);}
            public boolean confirmed(){return c.path("confirmed").asBoolean(true);}
            public BookingProcess.Commit commit(){
                int attempt=commits.getAndIncrement();String code=c.has("commits")?c.path("commits").get(attempt).asText():"SAVED";
                if(code.equals("SAVED")){Reservation r=reader.reserve(new Copy("copy-"+attempt,"Абонемент",true,edition()));notice.set(r.notification());return new BookingProcess.Commit(BookingProcess.Code.SAVED,r.id().toString(),r.notification().id().toString());}
                return new BookingProcess.Commit(BookingProcess.Code.valueOf(code),null,null);
            }
            public boolean retryRequested(){return !c.has("retryRequests") || c.path("retryRequests").get(Math.min(commits.get()-1,c.path("retryRequests").size()-1)).asBoolean();}
            public void confirmToReader(BookingProcess.Commit x){confirmations.incrementAndGet();assertNotNull(notice.get());}
            public void signalWorker(BookingProcess.Commit x){signals.incrementAndGet();assertEquals(0,notice.get().snapshot().attempts(),"Локальна гілка не чекає провайдера");}
        };
        BookingProcess.Result result=new BookingProcess().execute(port);Map<String,Object> outcome=new HashMap<>();
        outcome.put("booking",result.code().name());outcome.put("mainAttempts",result.mainAttempts());outcome.put("reserved",reader.activeReservations()==1);outcome.put("worker",null);outcome.put("workerTries",0);
        if(result.code()==BookingProcess.Code.SAVED){
            assertEquals(1,confirmations.get());assertEquals(1,signals.get());Notification n=notice.get();
            if(!c.path("workerReady").asBoolean(true))n.pause();
            AtomicInteger response=new AtomicInteger();Set<CompletableFuture<Boolean>> timeouts=Collections.newSetFromMap(new IdentityHashMap<>());
            MessageGateway gateway=command->{
                int i=response.getAndIncrement();JsonNode value=c.has("responses")?c.path("responses").get(i):ModelCases.JSON.getNodeFactory().booleanNode(true);
                if(value.isTextual()) {CompletableFuture<Boolean> f=new CompletableFuture<>();timeouts.add(f);return f;}
                return CompletableFuture.completedFuture(value.asBoolean());
            };
            NotificationWorker worker=new NotificationWorker(gateway,clock::until,(f,t)->{if(timeouts.contains(f))throw new TimeoutException();return f.get();});
            NotificationWorker.Result w=worker.process(n);outcome.put("worker",w.status().name());outcome.put("workerTries",w.workerTries());
            assertEquals(1,reader.activeReservations());assertEquals(1,reader.reservations().size());n.validate();
        }else{assertEquals(0,confirmations.get());assertEquals(0,signals.get());assertTrue(reader.reservations().isEmpty());}
        ModelCases.expect(c.path("expected"),outcome,id);
    }
    @Test @DisplayName("ТК-19 / SC-01 Звичайне бронювання й приймання сервісом")
    void sc01(){run("SC-01");}
    @Test @DisplayName("ТК-20 / SC-02 Відмова в праві читача")
    void sc02(){run("SC-02");}
    @Test @DisplayName("ТК-21 / SC-03 Немає примірника")
    void sc03(){run("SC-03");}
    @Test @DisplayName("ТК-22 / SC-04 Читач не підтвердив умови")
    void sc04(){run("SC-04");}
    @Test @DisplayName("ТК-23 / SC-05 Конфлікт, повторний вибір і транспортний повтор")
    void sc05(){run("SC-05");}
    @Test @DisplayName("ТК-24 / SC-06 Відмова від повторного вибору")
    void sc06(){run("SC-06");}
    @Test @DisplayName("ТК-25 / SC-07 Право змінилося перед commit")
    void sc07(){run("SC-07");}
    @Test @DisplayName("ТК-26 / SC-08 Помилка збереження")
    void sc08(){run("SC-08");}
    @Test @DisplayName("ТК-27 / SC-09 Гарантований вихід із циклу вибору")
    void sc09(){run("SC-09");}
    @Test @DisplayName("ТК-28 / SC-10 Переривний тайм-аут відповіді")
    void sc10(){run("SC-10");}
    @Test @DisplayName("ТК-29 / SC-11 Три невдачі одного виклику воркера")
    void sc11(){run("SC-11");}
    @Test @DisplayName("ТК-30 / SC-12 Повідомлення призупинене перед захопленням")
    void sc12(){run("SC-12");}
}
