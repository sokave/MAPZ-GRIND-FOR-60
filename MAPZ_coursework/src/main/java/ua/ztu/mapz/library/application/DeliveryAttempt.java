package ua.ztu.mapz.library.application;

import java.time.Duration;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
import ua.ztu.mapz.library.domain.Notification;
/** Тимчасовий адаптер №6: перший callback або тайм-аут, потім dispose. */
public final class DeliveryAttempt implements AutoCloseable {
    @FunctionalInterface public interface Awaiter {boolean await(CompletableFuture<Boolean> f,Duration timeout) throws TimeoutException,InterruptedException,ExecutionException;}
    public static final Awaiter REAL=(f,t)->Boolean.TRUE.equals(f.get(t.toMillis(),TimeUnit.MILLISECONDS));
    private final Notification notice;
    private final long number;
    private final CompletableFuture<Boolean> future;
    private final AtomicBoolean complete=new AtomicBoolean();
    public DeliveryAttempt(Notification notice,CompletableFuture<Boolean> future){this.notice=notice;this.number=notice.snapshot().attempts();this.future=future;}
    public void await(Awaiter awaiter){
        boolean ok;
        try{ok=awaiter.await(future,Duration.ofSeconds(30));}
        catch(TimeoutException|ExecutionException e){ok=false;}
        catch(InterruptedException e){Thread.currentThread().interrupt();ok=false;}
        complete(ok);
    }
    public boolean complete(boolean ok){
        if(!complete.compareAndSet(false,true))return false;
        notice.recordResult(number,ok);return true;
    }
    public void close(){complete.set(true);future.cancel(true);}
}
