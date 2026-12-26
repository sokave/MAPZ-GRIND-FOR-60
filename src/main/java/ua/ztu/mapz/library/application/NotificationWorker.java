package ua.ztu.mapz.library.application;

import java.time.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Consumer;
import ua.ztu.mapz.library.domain.*;
public final class NotificationWorker {
    public enum Status { SENT, DEFERRED, NOT_READY }
    public record Result(Status status,int workerTries){}
    @FunctionalInterface public interface Waiter {void until(Instant due);}
    private final MessageGateway gateway;
    private final Waiter waiter;
    private final DeliveryAttempt.Awaiter awaiter;
    public NotificationWorker(MessageGateway gateway,Waiter waiter,DeliveryAttempt.Awaiter awaiter){
        this.gateway=gateway;this.waiter=waiter;this.awaiter=awaiter;
    }
    public Result process(Notification n){return process(n,x->{});}
    /** Виклик має одного власника; локальний бюджет відновлюється для кожного process. */
    public Result process(Notification n,Consumer<Notification> checkpoint){
        synchronized(n){
            if(n.phase()==NotificationPhase.Queued)n.prepare();
            if(n.phase()!=NotificationPhase.Ready && n.phase()!=NotificationPhase.RetryWait)return new Result(Status.NOT_READY,0);
            AtomicReference<CompletableFuture<Boolean>> submitted=new AtomicReference<>();
            n.bindDispatcher(command->{
                try{submitted.set(gateway.submit(command));}
                catch(RuntimeException e){submitted.set(CompletableFuture.failedFuture(e));}
            });
            int localTries=0;
            while(localTries<3){
                if(n.phase()==NotificationPhase.RetryWait)waiter.until(n.snapshot().retryAt());
                if(!n.send())return new Result(Status.NOT_READY,localTries);
                localTries++;checkpoint.accept(n);
                try(DeliveryAttempt attempt=new DeliveryAttempt(n,submitted.get())){attempt.await(awaiter);}
                checkpoint.accept(n);
                if(n.phase()==NotificationPhase.Sent)return new Result(Status.SENT,localTries);
            }
            return new Result(Status.DEFERRED,localTries);
        }
    }
}
