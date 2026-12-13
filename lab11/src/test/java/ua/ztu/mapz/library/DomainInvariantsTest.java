package ua.ztu.mapz.library;

import java.time.*;
import java.net.URI;
import java.util.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.*;
import ua.ztu.mapz.library.domain.*;
import ua.ztu.mapz.library.application.*;
import static org.junit.jupiter.api.Assertions.*;
class DomainInvariantsTest {
    final MutableClock clock=new MutableClock(Instant.parse("2026-01-01T10:00:00Z"));
    Reader reader(){Reader r=new Reader(UUID.randomUUID(),"Читач","reader@university.example",clock);r.activateCard("card",LocalDate.of(2030,1,1));return r;}
    Copy copy(String id){return new Copy(id,"Абонемент",true,BpmnScenarioTest.edition());}
    Librarian staff(){return new Librarian(UUID.randomUUID(),"Працівник","staff@university.example","S1","A1",clock);}
    @Test @DisplayName("Інваріант: максимум 3 активні резерви; історія не рахується") void reservationQuota(){
        Reader r=reader();for(int i=0;i<3;i++)r.reserve(copy("c"+i));assertThrows(TransitionRejectedException.class,()->r.reserve(copy("c4")));
        r.reservations().getFirst().cancel();r.reserve(copy("c5"));assertEquals(3,r.activeReservations());assertEquals(4,r.reservations().size());
    }
    @Test @DisplayName("Інваріант: конкурентні читачі не резервують один примірник двічі") void uniqueCopy()throws Exception{
        Copy c=copy("one");Reader a=reader(),b=reader();try(ExecutorService pool=Executors.newVirtualThreadPerTaskExecutor()){
            List<Future<Boolean>> f=pool.invokeAll(List.of(()->tryReserve(a,c),()->tryReserve(b,c)));
            assertEquals(1,f.stream().filter(x->{try{return x.get();}catch(Exception e){throw new RuntimeException(e);}}).count());
        }
    }
    boolean tryReserve(Reader r,Copy c){try{r.reserve(c);return true;}catch(TransitionRejectedException e){return false;}}
    @Test @DisplayName("Інваріант: Reservation–Notification має 1:1, помилка шлюзу не скасовує резерв") void durablePair(){
        Reader r=reader();Reservation reservation=r.reserve(copy("c"));Notification n=reservation.notification();n.prepare();n.send();n.recordResult(1,false);
        assertSame(n,reservation.notification());assertEquals(ReservationState.ACTIVE,reservation.state());assertEquals(MessageState.RETRY,n.state());
    }
    @Test @DisplayName("Інваріант: межа бронювання — рівно 48 годин") void expiryBoundary(){
        Reservation r=reader().reserve(copy("c"));assertEquals(Duration.ofHours(48),Duration.between(r.createdAt(),r.expiresAt()));
        r.expire(r.expiresAt().minusSeconds(1));assertEquals(ReservationState.ACTIVE,r.state());r.expire(r.expiresAt());assertEquals(ReservationState.EXPIRED,r.state());assertTrue(r.copy().isAvailable());
    }
    @Test @DisplayName("Позичка: 14 днів, одноразове продовження від поточного строку") void renewal(){
        Reader r=reader();Loan l=staff().issue(r,copy("c"));Renewable contract=l;LocalDate original=l.dueOn();assertEquals(l.issuedOn().plusDays(14),original);
        assertFalse(contract.renew(7));assertTrue(contract.renew(14));assertEquals(original.plusDays(14),l.dueOn());assertFalse(contract.renew(14));assertEquals(1,l.renewals());
    }
    @Test @DisplayName("Ліміт 5 відкритих позичок і повторне використання після повернення") void loanQuota(){
        Reader r=reader();Librarian s=staff();for(int i=0;i<5;i++)s.issue(r,copy("c"+i));assertThrows(TransitionRejectedException.class,()->s.issue(r,copy("six")));
        s.acceptReturn(r.loans().getFirst());s.issue(r,copy("seven"));assertEquals(5,r.loans().stream().filter(l->l.returnedOn()==null).count());
    }
    @Test @DisplayName("Прострочення та блокування виключають eligible і продовження") void eligibility(){
        Reader r=reader();Loan l=staff().issue(r,copy("c"));clock.set(clock.instant().plus(Duration.ofDays(15)));
        assertFalse(r.eligible(LocalDate.now(clock)));assertFalse(l.renew(14));assertThrows(TransitionRejectedException.class,()->r.reserve(copy("x")));
    }
    @Test @DisplayName("Композиція квитка: незмінний власник, другий квиток відхилено") void cardOwnership(){Reader r=reader();assertSame(r,r.card().owner());assertThrows(IllegalStateException.class,()->r.activateCard("second",LocalDate.now(clock)));r.card().block();assertFalse(r.eligible(LocalDate.now(clock)));}
    @Test @DisplayName("Видача чужого резерву заборонена; власний резерв погашається") void reservedOwner(){
        Copy c=copy("c");Reader owner=reader();Reservation reservation=owner.reserve(c);Librarian s=staff();assertThrows(TransitionRejectedException.class,()->s.issue(reader(),c));Loan issued=s.issue(owner,c);assertSame(issued,reservation.loan());assertSame(reservation,issued.reservation());assertEquals(ReservationState.FULFILLED,reservation.state());assertEquals(CopyState.LOANED,c.state());
    }
    @Test @DisplayName("Каталог: пошук, агрегація, оновлення без втрати фізичного фонду") void catalogue(){
        Catalogue c=new Catalogue(UUID.randomUUID(),"Каталог",clock);Edition e=BpmnScenarioTest.edition();Copy physical=new Copy("c","Фонд",true,e);c.add(e);assertEquals(1,c.search("моделювання").size());assertSame(e,physical.edition());
        Catalogue other=new Catalogue(UUID.randomUUID(),"Інший",clock);assertThrows(IllegalStateException.class,()->other.add(e));c.update(e);assertSame(c,e.catalogue());
    }
    @Test @DisplayName("Електронний файл: право, наявність, дозвіл і захист байтового масиву") void download(){
        byte[] source={1,2,3};Edition e=new Edition(UUID.randomUUID(),"Тест","Автор",Set.of(),URI.create("memory:book"),true,()->source);Reader r=reader();byte[] got=r.download(e);got[0]=9;assertEquals(1,source[0]);
        assertThrows(TransitionRejectedException.class,()->r.download(BpmnScenarioTest.edition()));r.block(true);assertThrows(TransitionRejectedException.class,()->r.download(e));
    }
    @Test @DisplayName("Адміністратор: профіль, ролі та блокування") void administrator(){
        Reader r=reader();Map<UUID,Person> directory=new HashMap<>();directory.put(r.id(),r);Administrator admin=new Administrator(UUID.randomUUID(),"Адміністратор","admin@university.example","admin",1,directory);
        Reader edited=new Reader(r.id(),"Оновлене ім'я","new@university.example",clock);admin.updatePerson(edited);assertEquals(edited.contacts(),r.contacts());admin.setRoles(r,Set.of(Role.READER,Role.LIBRARIAN));assertTrue(r.roles().contains(Role.LIBRARIAN));admin.block(r,true);assertFalse(r.eligible(LocalDate.now(clock)));
    }
    @Test @DisplayName("Інваріант retryAt: строк існує рівно в RetryWait") void dueDomain(){
        Notification n=ModelCases.newNotice(clock);n.prepare();n.send();n.recordResult(1,false);assertEquals(clock.instant().plusSeconds(300),n.snapshot().retryAt());
        Notification.Snapshot s=n.snapshot();assertThrows(IllegalStateException.class,()->Notification.restore(n.id(),n.recipient(),n.text(),clock,new Notification.Snapshot(s.phase(),s.attempts(),null,null,true,false,false,true)));
    }
    @Test @DisplayName("Інваріант history: позитивна спроба не може бути на паузі") void historyDomain(){
        assertThrows(IllegalStateException.class,()->Notification.restore(UUID.randomUUID(),"r@u.example","text",clock,new Notification.Snapshot(NotificationPhase.Paused,1,null,NotificationPhase.Ready,true,false,false,true)));
    }
    @Test @DisplayName("DeliveryAttempt завершується лише раз і відкидає пізній callback") void firstCallbackOnly(){
        Notification n=ModelCases.newNotice(clock);n.prepare();n.send();try(DeliveryAttempt a=new DeliveryAttempt(n,new CompletableFuture<>())){assertTrue(a.complete(true));assertFalse(a.complete(false));}assertEquals(NotificationPhase.Sent,n.phase());
    }
    @Test @DisplayName("Три локальні невдачі не блокують четверту загальну спробу") void nextWorkerInvocation(){
        Notification n=ModelCases.newNotice(clock);NotificationWorker bad=new NotificationWorker(c->CompletableFuture.completedFuture(false),clock::until,DeliveryAttempt.REAL);assertEquals(NotificationWorker.Status.DEFERRED,bad.process(n).status());assertEquals(3,n.snapshot().attempts());
        NotificationWorker good=new NotificationWorker(c->CompletableFuture.completedFuture(true),clock::until,DeliveryAttempt.REAL);assertEquals(NotificationWorker.Status.SENT,good.process(n).status());assertEquals(4,n.snapshot().attempts());
    }
}
