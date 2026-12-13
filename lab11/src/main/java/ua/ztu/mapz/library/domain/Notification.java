package ua.ztu.mapz.library.domain;

import java.time.*;
import java.util.*;
import java.util.function.Consumer;
/** Сповіщення: лабораторні №2, №5–8, уточнення T01/T06 з №10. */
public final class Notification {
    public record DeliveryCommand(UUID id,long attempt,String recipient,String text){}
    public record Snapshot(NotificationPhase phase,long attempts,Instant retryAt,NotificationPhase resumeTo,
                           boolean prepared,boolean awaiting,boolean finished,boolean payload){}
    public interface StateObserver {void entered(NotificationPhase p);void exited(NotificationPhase p);}
    private static final StateObserver SILENT=new StateObserver(){public void entered(NotificationPhase p){}public void exited(NotificationPhase p){}};
    private final UUID id;
    private final String recipient;
    private final String text;
    private final Clock clock;
    private NotificationPhase phase;
    private long attempts;
    private Instant retryAt;
    private NotificationPhase resumeTo;
    private boolean prepared,awaiting,finished;
    private StateObserver observer=SILENT;
    private Consumer<DeliveryCommand> dispatcher=c->{};
    private final List<String> trace=new ArrayList<>();
    /** T01 реєстрація; T06 H без історії → Queued. */
    public Notification(UUID id,String recipient,String text,Clock clock){
        this.id=Objects.requireNonNull(id);this.recipient=Objects.requireNonNull(recipient);
        this.text=Objects.requireNonNull(text);this.clock=Objects.requireNonNull(clock);
        phase=NotificationPhase.Queued;trace.addAll(List.of("T01","T06"));
    }
    public static Notification restore(UUID id,String recipient,String text,Clock clock,Snapshot s){
        Notification n=new Notification(id,recipient,text,clock);
        n.phase=s.phase();n.attempts=s.attempts();n.retryAt=s.retryAt();n.resumeTo=s.resumeTo();
        n.prepared=s.prepared();n.awaiting=s.awaiting();n.finished=s.finished();n.trace.clear();n.validate();return n;
    }
    public synchronized void bindDispatcher(Consumer<DeliveryCommand> sink){dispatcher=Objects.requireNonNull(sink);}
    public synchronized void observe(StateObserver listener){observer=Objects.requireNonNull(listener);}
    /** T02 prepare [validPayload]: Queued → Ready. */
    public synchronized boolean prepare(){
        if(phase!=NotificationPhase.Queued || !validPayload())return false;
        move(NotificationPhase.Ready);trace.add("T02");validate();return true;
    }
    /** T03 / T11 send [Ready або RetryWait і now >= retryAt] → WaitingResult. */
    public synchronized boolean send(){
        if(phase!=NotificationPhase.Ready && !(phase==NotificationPhase.RetryWait && !clock.instant().isBefore(retryAt)))return false;
        long next=Math.incrementExact(attempts);String t=phase==NotificationPhase.Ready?"T03":"T11";
        attempts=next;retryAt=null;move(NotificationPhase.WaitingResult);trace.add(t);validate();
        dispatcher.accept(new DeliveryCommand(id,attempts,recipient,text));return true;
    }
    /** T04 pause: Preparation → Paused; shallow history. */
    public synchronized void pause(){
        require(phase==NotificationPhase.Queued || phase==NotificationPhase.Ready,"Пауза дозволена до першої спроби");
        resumeTo=phase;move(NotificationPhase.Paused);trace.add("T04");validate();
    }
    /** T05 resume: Paused → H → попередній підстан. */
    public synchronized void resume(){
        require(phase==NotificationPhase.Paused,"Немає паузи");NotificationPhase target=resumeTo;
        resumeTo=null;move(target);trace.add("T05");validate();
    }
    /** T07 успіх, T08 невдача, T09 внутрішній застарілий результат. */
    public synchronized void recordResult(long attempt,boolean ok){
        require(phase==NotificationPhase.WaitingResult,"Немає активної спроби");
        if(attempt<=0)throw new IllegalArgumentException("Номер спроби має бути додатним");
        if(attempt!=attempts){trace.add("T09");return;}
        if(ok){move(NotificationPhase.Sent);trace.add("T07");finish();}
        else{Instant due=clock.instant().plus(Duration.ofMinutes(5));retryAt=due;move(NotificationPhase.RetryWait);trace.add("T08");}
        validate();
    }
    /** T10 scheduleRetry [at > now]: внутрішня зміна лише retryAt. */
    public synchronized void scheduleRetry(Instant at){
        require(phase==NotificationPhase.RetryWait && at!=null && at.isAfter(clock.instant()),"Некоректний строк повтору");
        retryAt=at;trace.add("T10");validate();
    }
    /** T12: завершення; об'єкт і запис SENT залишаються доступними. */
    private void finish(){finished=true;trace.add("T12");}
    private void move(NotificationPhase target){
        observer.exited(phase);phase=target;
        if(target==NotificationPhase.Queued)prepared=false;
        if(target==NotificationPhase.Ready)prepared=true;
        awaiting=target==NotificationPhase.WaitingResult;observer.entered(target);
    }
    private static void require(boolean value,String reason){if(!value)throw new TransitionRejectedException(reason);}
    public synchronized boolean fire(NotificationEvent event,long attempt,boolean ok,Instant at){
        try{
            switch(event){
                case PREPARE:return prepare();case SEND:return send();case PAUSE:pause();break;
                case RESUME:resume();break;case RECORD_RESULT:recordResult(attempt,ok);break;
                case SCHEDULE_RETRY:scheduleRetry(at);break;
            }
            return true;
        }catch(TransitionRejectedException e){return false;}
    }
    public synchronized Snapshot snapshot(){return new Snapshot(phase,attempts,retryAt,resumeTo,prepared,awaiting,finished,validPayload());}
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
    public boolean validPayload(){return recipient.contains("@") && !text.isBlank();}
    public UUID id(){return id;}public String recipient(){return recipient;}public String text(){return text;}
    public synchronized NotificationPhase phase(){return phase;}
    public synchronized MessageState state(){return phase==NotificationPhase.Sent?MessageState.SENT:phase==NotificationPhase.RetryWait?MessageState.RETRY:MessageState.PENDING;}
    public synchronized List<String> trace(){return List.copyOf(trace);}public synchronized void clearTrace(){trace.clear();}
}
