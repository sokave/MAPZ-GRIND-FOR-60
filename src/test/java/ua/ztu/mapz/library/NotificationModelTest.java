package ua.ztu.mapz.library;

import java.time.*;
import java.util.*;
import java.util.stream.*;
import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;
import ua.ztu.mapz.library.domain.*;
import static org.junit.jupiter.api.Assertions.*;
class NotificationModelTest {
    static final Map<NotificationPhase,Set<NotificationEvent>> ALLOWED=Map.of(
        NotificationPhase.Queued,Set.of(NotificationEvent.PREPARE,NotificationEvent.PAUSE),
        NotificationPhase.Ready,Set.of(NotificationEvent.SEND,NotificationEvent.PAUSE),
        NotificationPhase.Paused,Set.of(NotificationEvent.RESUME),
        NotificationPhase.WaitingResult,Set.of(NotificationEvent.RECORD_RESULT),
        NotificationPhase.RetryWait,Set.of(NotificationEvent.SEND,NotificationEvent.SCHEDULE_RETRY),
        NotificationPhase.Sent,Set.of());
    static final class Observer implements Notification.StateObserver {
        int entered,exited;public void entered(NotificationPhase p){entered++;}public void exited(NotificationPhase p){exited++;}
    }
    private void run(String id){
        JsonNode c=ModelCases.find("state_cases",id);MutableClock clock=new MutableClock(Instant.EPOCH);
        Notification n=null;
        for(JsonNode a:c.path("setup"))n=step(n,a,clock,id);
        if(n!=null)n.clearTrace();boolean accepted=true;
        for(JsonNode a:c.path("actions")){
            n=step(n,a,clock,id);accepted=lastAccepted;
            Map<String,Object> fields=ModelCases.fields(n);fields.put("accepted",accepted);ModelCases.expect(a.path("expect"),fields,id);
        }
        Map<String,Object> fields=ModelCases.fields(n);fields.put("accepted",accepted);ModelCases.expect(c.path("expected"),fields,id);
        List<String> expected=new ArrayList<>();c.path("transitions").forEach(t->expected.add(t.asText()));assertEquals(expected,n.trace(),id);
    }
    private boolean lastAccepted;
    private Notification step(Notification n,JsonNode a,MutableClock clock,String id){
        if(a.has("now"))clock.minute(a.path("now").asLong());
        if(a.path("event").asText().equals("register")){
            lastAccepted=true;return new Notification(UUID.randomUUID(),"reader@university.example",a.path("payload").asBoolean(true)?"Підтвердження":"",clock);
        }
        Notification.Snapshot before=n.snapshot();Observer observer=new Observer();n.observe(observer);int traceBefore=n.trace().size();
        NotificationEvent event=switch(a.path("event").asText()){
            case "prepare"->NotificationEvent.PREPARE;case "send"->NotificationEvent.SEND;
            case "pause"->NotificationEvent.PAUSE;case "resume"->NotificationEvent.RESUME;
            case "recordResult"->NotificationEvent.RECORD_RESULT;case "scheduleRetry"->NotificationEvent.SCHEDULE_RETRY;default->throw new IllegalArgumentException();};
        lastAccepted=n.fire(event,a.path("a").asLong(1),a.path("ok").asBoolean(),a.has("at")?Instant.EPOCH.plusSeconds(a.path("at").asLong()*60):clock.instant().plusSeconds(600));
        List<String> executed=n.trace().subList(traceBefore,n.trace().size());
        if(!lastAccepted||executed.equals(List.of("T09")))assertEquals(before,n.snapshot(),id+" відхилення/T09");
        if(!lastAccepted||executed.equals(List.of("T09"))||executed.equals(List.of("T10"))){assertEquals(0,observer.entered);assertEquals(0,observer.exited);}
        n.validate();return n;
    }
    @Test @DisplayName("ТК-01 / TC-01 Успіх першої спроби")
    void tc01(){run("TC-01");}
    @Test @DisplayName("ТК-02 / TC-02 Повтор після відмови")
    void tc02(){run("TC-02");}
    @Test @DisplayName("ТК-03 / TC-03 Пауза в Queued і відновлення")
    void tc03(){run("TC-03");}
    @Test @DisplayName("ТК-04 / TC-04 Пауза в Ready і відновлення")
    void tc04(){run("TC-04");}
    @Test @DisplayName("ТК-05 / TC-05 Застаріла відповідь не завершує поточну спробу")
    void tc05(){run("TC-05");}
    @Test @DisplayName("ТК-06 / TC-06 Внутрішнє перепланування повтору")
    void tc06(){run("TC-06");}
    @Test @DisplayName("ТК-07 / TC-07 На хвилину раніше retryAt")
    void tc07(){run("TC-07");}
    @Test @DisplayName("ТК-08 / TC-08 Точно в retryAt")
    void tc08(){run("TC-08");}
    @Test @DisplayName("ТК-09 / TC-09 На хвилину пізніше retryAt")
    void tc09(){run("TC-09");}
    @Test @DisplayName("ТК-10 / TC-10 Пауза активної спроби")
    void tc10(){run("TC-10");}
    @Test @DisplayName("ТК-11 / TC-11 Подвійне надсилання під час очікування")
    void tc11(){run("TC-11");}
    @Test @DisplayName("ТК-12 / TC-12 Підготовка під час паузи")
    void tc12(){run("TC-12");}
    @Test @DisplayName("ТК-13 / TC-13 Відновлення без паузи")
    void tc13(){run("TC-13");}
    @Test @DisplayName("ТК-14 / TC-14 Повторний callback після SENT")
    void tc14(){run("TC-14");}
    @Test @DisplayName("ТК-15 / TC-15 Некоректний вміст у черзі")
    void tc15(){run("TC-15");}
    @Test @DisplayName("ТК-16 / TC-16 Перепланування до початку спроби")
    void tc16(){run("TC-16");}
    @Test @DisplayName("ТК-17 / TC-17 Новий строк не пізніше now")
    void tc17(){run("TC-17");}
    @Test @DisplayName("ТК-18 / TC-18 Четверта загальна спроба в новому запуску воркера")
    void tc18(){run("TC-18");}
    static Stream<Arguments> hidden(){return Arrays.stream(NotificationPhase.values()).flatMap(s->Arrays.stream(NotificationEvent.values()).filter(e->!ALLOWED.get(s).contains(e)).map(e->Arguments.of(s,e)));}
    @ParameterizedTest(name="Прихований шлях: {0} × {1}") @MethodSource("hidden")
    void everyHiddenPathPreservesState(NotificationPhase state,NotificationEvent event){
        MutableClock clock=new MutableClock(Instant.EPOCH);Notification n=ModelCases.drive(state,clock);Observer observer=new Observer();n.observe(observer);
        Notification.Snapshot before=n.snapshot();assertFalse(n.fire(event,1,true,clock.instant().plusSeconds(600)));
        assertEquals(before,n.snapshot());assertEquals(0,observer.entered);assertEquals(0,observer.exited);assertTrue(n.trace().isEmpty());
    }
    @Test @DisplayName("У таблиці №10 рівно 28 прихованих пар") void hiddenCount(){assertEquals(28,hidden().count());}
}
